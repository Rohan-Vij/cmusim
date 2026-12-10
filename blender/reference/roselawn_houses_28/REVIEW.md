# Roselawn Houses (28 Roselawn Terrace): independent fidelity review

Reviewer pass 3, 2026-12-09. I did not build this model. I only reviewed it and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification. Adapted
  from the 11 Roselawn review (grid angle 28.55 deg). Output in `audit.txt` and `lidar_only.json`.
- `contact_probe.py`: door thresholds against the porch deck and back pads, porch-detail feet, stair and walk treads
  against the bilinear DEM. Output in `contact_probe.txt`.
- `walk_probe.py`: ray-cast tops of the front walks and the bank flight against the DEM. Output in `walk_probe.txt`.
- `lattice_probe.py`: the lattice skirt plane against the recessed panels and piers (z-fight check).
- `multi.py`: WORKBENCH review renders (top, 8 obliques, 17 eye-level / raised views), plus `obl_sheet.png` and
  `eye_sheet.png`. The facade pass's `views.py` renders (`sv245`, `sv242`, `sv236`, `sv272`, `sv212`, `front`, `se`,
  `w_back`, `ne`, `roof_e`) were also checked.

All renders and the one Chrome session held a `render-lock.mjs` slot (owner `roselawn_houses_28`).

Frame: X = east, Y = north, Z = NAVD88 - 272 m. Plan numbers (u, v) are grid G from NOTES.md (+28.55 deg): larger u =
ENE (the street front, E), larger v = NNW (10 Roselawn, the N end). Model: `ROSELAWN_HOUSES_28` in
`blender/roselawn_houses_28.blend`, built by `src/massing.py` and `src/facades.py`. It has 22 mesh objects, 8,154 tris,
8 materials and 0 signs.

Evidence used:
- `hero.mjs verify --accept-iou "<NOTES waiver>"` and `hero.mjs stats`, re-run 2026-12-09, identical to the facade pass.
- The four probe scripts above.
- Google Maps, Dec 2026, viewed only; nothing was saved or traced.
  - Street View pano "12 Roselawn Terrace" (40.4419085, -79.93811), 2019 imagery labelled Jul 2007:
    - heading 230, fov 80, plus a zoom on the N porch: doors, white panels, ground twins, upper framed pair, raised eave,
      split porch flight with pipe rails, lattice skirt;
    - heading 280, fov 75: the N porch at an angle, the walk and the second flight down the bank to the street.
  - Satellite top-down at 60 m: the white deck, four dark vents in a row along the middle, the dark skirt, the porch
    roofs on the Roselawn Terrace side, Margaret Morrison Apartments behind.
  - The tilted 3D view would not frame Roselawn (it jumped to Forbes Ave / Normlee Pl), as in the 10 Roselawn review.
    The W back, the S end and the N end are not visible in any imagery, and the S porch is behind a big front tree.
- Sign check: no lettering or house number was legible, so no `SIGN_` panel is expected.

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.041 m, p95 0.145 m, bias -0.041, over 159 cells. The worst cells (+0.3..0.6 m) are DSM smear round the flues and the N chimney. 0 model-only cells. The lidar-only cells are all off-building (see Lidar metrics). Model max 33.27 (flue pots); the DSM max in the footprint, 36.96, is the tree crown over the S end. |
| Massing | 5 | A 9.35 x 24.58 m two-storey bar, a hipped shingle skirt round a gently crowned white deck, two shed-roofed porches on the street front, two end chimneys, two party-wall flues and the N chimney breast, all from lidar with wall returns on three sides. The satellite top-down matches the deck, the four vents and the skirt. The three skirt features (front gable, back gable, raised eave) come from skirt residuals and match the pano. Massing is closed: 10 volumes, 0 non-manifold edges, positive volumes. |
| E front (street) | 4 | Against the 2019 pano the N porch matches bay for bay: twin, white panel, door, centre post, door, white panel, twin on the ground floor; narrow twin, the cream framed pair under the raised eave, twin on the upper floor; three posts, short newels, the wide 4-riser flight split by a pair of pipe rails, X rails and the cream diagonal lattice between brick piers. One point off for the door leaves, which are dark green in the model but light (cream / white) with glazing in the pano (defect 1). The S porch is hidden by the tree and is a fair mirror of the N one. |
| N end | 3 | The breast (`M_Breast_N`) and the N chimney stand where the lidar puts them. The windows are assumed (no imagery reaches the 1.6 m gap). The skin is buried 0.65-0.76 m into the gap grade. |
| W back | 3 | Assumed (as NOTES says), following 10 Roselawn's back: back doors with lanterns, kitchen singles, twins, stoops and downspouts. The back gable sits where the lidar puts it (v -609). Every stoop tread is 0.18-0.73 m over the DEM; no stoop runs into the slope. |
| S end | 3 | Not visible (bank and trees). One small upper window and a blank, partly sunk ground floor is a fair guess for a wall with grade 0.9-1.6 m above FF. |
| Roofs | 5 | Skirt with fascia and gutters, white deck with four vents, the SW-skirt vent pipe, chimney and flue caps with pots, the front gable (boarded face, verge boards, louvre) over the S pair, the back gable, and the raised eave block with hipped ends over the N pair's framed panel, which matches the pano's stepped eave line. |
| Ground contact | 4 | BURIED is empty: no glass is below grade. Door thresholds stand 2 cm proud of the porch decks (24.87 over 24.85) and 4 cm over the back pads (24.83), so nothing is coplanar. Every tread and walk is 0.02-0.28 m over the DEM (`contact_probe.txt`, `walk_probe.txt`), none under it. One point off: the lattice skirt stops at 23.99 over the N end of the N porch while the grade falls to 23.5, leaving up to 0.5 m of dark panel under it (defect 3), and the bank flight is smeared over the DEM (defect 2). |
| Model quality (web) | 5 | 8,154 / 60k tris. 8 materials (the pack cap), glass naming ok (`MAT_Glass`, the only double-sided one). SHADOW 130 / 3,000 from the 10 massing volumes; COLLIDER 4,984 / 16,000. Every detail object has `cm_collide = 0`. No degenerate faces. The audit's 8 COPLANAR hits were checked one by one and are all false positives of its bounding-box test on rotated strips, or faces inside the roof volume (see Model quality notes). |

## Lidar metrics

`hero.mjs verify roselawn_houses_28 --accept-iou "<NOTES reason>"`, re-run 2026-12-09, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.041 m | <= 0.15 ok |
| roof_residual_p95_abs | 0.145 m | <= 1.0 ok |
| roof_bias_median | -0.041 m | |
| iou_lidar (raw) | 0.5527 | |
| iou_lidar_tolerant | **0.6677** | >= 0.95 gate missed (waiver), >= 0.97 target missed |
| iou_osm | 0.7379 | |
| cells lidar-only > 1 m | 205 | see below |
| cells model-only > 1 m | 0 | ok |
| model_max_z / dsm_max_in_footprint | 33.27 (flue pots) / 36.96 (tree crown over the S end) | |

My own classification of the 205 lidar-only cells (`audit.py`, verify's masks), all in the 6 m ring, none inside the
footprint:

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 126 | tree crowns: the big trees over the S end and the SW corner, the front-lawn trees E of the porches |
| neighbour outline: Roselawn Houses (10 Roselawn Terrace) | 50 | 10 Roselawn's roof, N of this row's N eave |
| solid > 4 m | 15 | 9 at v -586..-593 (u 365-380): 10 Roselawn's porch roof and eave, outside its OSM outline. 4 at the SW corner (u 360-363.5, v -616, z 30.4-35.7) and 2 in front of the S porch (u 381.4-381.6, v -615/-610.6, z 30-31, spread ~1.1): crown edges with nothing between them and the walls |
| low (< 4 m) | 9 | 10 Roselawn's porch deck and steps (u 364.8-378.8, v -587..-591), a low landing / shrub behind the back (u 363.7, v -610), shrubs in front of the porches |
| high crown (> 14 m) | 3 | the canopy beyond the S eave |
| DSM only | 2 | interpolation under crowns |

None of these is structure of this row. My split differs from NOTES' (`iou_cells.py`: 85 ROW10, 108 TREE ...) only in
where 10 Roselawn ends and the trees begin, and the totals agree. **The NOTES waiver reason is fair and can be kept as
is.**

## Prioritized defects

There are no HIGH defects. Nothing is mis-scaled, floating or buried, the roof fits the lidar, and every budget passes.

### MEDIUM

**1. The front door leaves are dark green; in the 2019 pano they are light (cream / white) glazed doors.**
- **Where:** `F_E_detail` (`ROSELAWN_HOUSES_28_TRIM_DETAIL`) and the door openings in `F_E_skin`, the four front doors
  at vc +/- 1.00 of each porch centre: v -613.72..-612.72, -611.73..-610.72, -601.95..-600.95, -599.95..-598.95, at
  u 375.8-376.0, z 24.87-26.92. Renders `e_spor.png`, `e_npor.png`, `sv242.png`.
- **Evidence:** pano "12 Roselawn Terrace", heading 230, fov 80, zoomed on the N porch. Both doors either side of the
  centre post read as light leaves with a large glazed upper part and light casings, the same tone as the white
  panels beside them. The model's leaves, rails and casings are `MAT_WindowFrameGreen`, the darkest thing on the
  porch, so the entrances read the wrong way round from the street.
- **Fix:** in `facades.py`'s door builder, for side E only, give the leaf stiles, rails and bottom panel
  `MAT_Stucco` (the cream already used for the posts and white panels) and keep the lites in `MAT_Glass`. Make the
  E door casings `MAT_Stucco` too, or keep them green if a closer view shows dark casings. Leave the W back doors as
  they are (no imagery). No new material, so the count stays at 8. Re-render `e_npor`, `e_spor` and `sv242`.

### LOW

**2. The N porch's second flight is spread over the whole bank; the pano shows a short, steep flight at the street.**
- **Where:** `F_Porches` (`ROSELAWN_HOUSES_28_PORCHES`), the bank flight on vc -600.45, u 381.55-385.2, 6 risers of
  0.165 with 0.73 m treads (tops 23.96 -> 23.30), and its handrail in `F_Porch_detail` (u 381.4-385.2, v -599.8).
  Renders `e_nstep.png`, `e_street.png`.
- **Evidence:** pano heading 280: below the level walk, a compact flight of about 5-6 risers with treads near 0.3 m
  and a pipe handrail on its N side runs down to the street edge. `walk_probe.txt` shows the modelled treads 0.07-0.28 m
  over the 1 m DEM, which smooths the bank. NOTES already flags this.
- **Fix (optional):** keep it as is unless better ground data turns up. A compact flight would need a retaining
  edge or a sloped walk that the DEM cannot place, and the current flight is on grade everywhere. If changed, keep
  every tread >= 0.02 m over the DEM and re-run `walk_probe.py`.

**3. The lattice skirt stops above grade at the N end of the N porch.**
- **Where:** `F_Porch_detail`, the lattice panels on the porch front, u 378.948, bottom at z 23.99. Over v -598.3..-595.7
  the DEM falls to 23.94..23.48 (`contact_probe.txt` PDLOW rows), so up to 0.5 m of the dark recessed `MAT_Soffit`
  panel shows under the lattice. Over the S porch and the S half of the N porch the lattice is buried (DEM 24.0-24.5).
- **Fix:** in `facades.py`, end each lattice panel at `min(23.99, dem_at_panel_foot - 0.10)` (bilinear DEM at the
  panel's lowest end), the way the piers and panels already reach 22.65. The lattice is `cm_collide = 0`, so the
  collider does not change.

**4. Trim colour is uncertain.**
- **Where:** all `MAT_WindowFrameGreen` casings and sashes on `F_E_*`.
- **Evidence:** in the 2019 pano the upper sashes read dark, but the door and lower window casings under the porch read
  light. It is backlit and low resolution, so the green carried over from 10 / 11 Roselawn is defensible.
- **Fix:** none now beyond defect 1. Revisit only with a newer, front-lit photo.

**5. The W back, N-end windows, S end and the S porch's upper floor are assumed.**
- **Where:** `F_W_*`, `F_N_*`, `F_S_*`, the S-pair upper windows on `F_E_*` (v -617..-607).
- **Fix:** none; say so in the manifest `note`. No imagery shows these faces, and the S porch is behind the tree in the
  only pano.

**6. Site items (landscape and integration, not this hero):**
- The big trees over the S end and the SW corner (DSM to 47 m, 36.96 inside the footprint): run
  `tree_hero_clash.py --hero roselawn_houses_28` at integration and remove or shrink any tree whose trunk is under the
  roof or whose crown runs into the S wall.
- The front lawn trees and shrubs E of the porches, the S bank, the landing / shrubs behind the back (u 363.7, v -610).
- The sparse returns at z 32.1-32.6 over the E skirt (NOTES: wires or branches) are rightly not modelled.

## Model quality notes

- `audit.txt` COPLANAR hits, each checked:
  - `F_E_skin` green belt top vs `F_W_skin` green belt top, `M_Porch_S` vs `M_Porch_N` top and soffit, and `F_N_skin`
    belt underside vs the breast corbel underside: false positives of the audit's axis-aligned bounding-box test on
    strips rotated 28.55 deg. The N-skin pair, for example, is at v -594.03..-593.98 against -593.86..-593.78, so the
    faces do not overlap.
  - `M_Body_Ground` / `M_Breast_N` bottoms at 21.93 and `M_Body_Upper` / `M_Breast_N` tops at 30.4: buried, or inside
    the closed roof volume. Not visible.
  - `F_Porch_detail` lattice vs `F_Porches` soffit: `lattice_probe.py` puts the lattice at u 378.948, the recessed
    panel at 378.90 and the pier faces at 379.00, so they are 5 cm apart.
  - `F_E_skin` green vs stucco at (375.96, -601.35), z 28.63: a 6 x 3 cm sliver at the framed panel's side board.
    Negligible.
- Every opaque material is back-face culled; only `MAT_Glass` is double-sided.
- Massing: 10 closed volumes, positive volumes, 0 non-manifold edges.

## Notes for the export lane

- **Verify gate:** run `hero.mjs verify roselawn_houses_28 --accept-iou "<reason>"` with the reason already in
  `hero/verify.json` (`iou_waiver`). My classification above agrees with it.
- **Fix order:** defect 1, then defect 3 (both in `facades.py`). Defect 2 is optional.
  - Re-run `facades.py` (it re-execs the massing).
  - Then `verify --accept-iou ...`, `stats`, `export` and `pack`.
  - Re-run `renders/review/audit.py`: BURIED must stay empty.
  - Re-run `renders/review/contact_probe.py`: no TREAD row may have `rel` < 0, and no PDLOW row on the lattice may sit
    more than 0.05 m over its `dem`.
  - Re-render `e_npor e_spor e_street` with `multi.py` and `sv242` with `views.py`, inside the render lock.
- **Budgets:** plenty of room (8.2k / 60k tris, collider 5.0k / 16k). Do not add a 9th material.
- **Manifest:** the name is `Roselawn Houses (28 Roselawn Terrace)`. `sources` are the three published links in
  NOTES.md. The `note` should say that the W back, the N-end windows, the S end and the S porch's upper floor are
  assumed, and that the front colours come from the 2019 pano.
- **Integrate:** run `tree_hero_clash.py --hero roselawn_houses_28` (the S-end trees), then `build_landscape.py`, and
  re-check to 0 unresolved.

## Fixes after review (export pass)

All fixes are in `src/facades.py` (backup `src/facades_preexport.py.bak`); re-run headless, it re-execs `massing.py`,
re-applies box UVs (1 unit = 1 m) and saves.

- **Defect 1 (medium), fixed.** `door()` and `casing()` take a material; the four E front doors are built with
  `leaf=PAINT` (`MAT_Stucco`): stiles, rails, muntins, lower panel and casing are cream, the lites stay `MAT_Glass`,
  the knob and threshold stay `MAT_Concrete`. The W back doors keep `MAT_WindowFrameGreen`. Still 8 materials.
  Re-rendered `e_npor`, `e_spor`, `e_street` and `sv242` into `renders/review/export_fix/` (render lock held, released).
- **Defect 3 (low), fixed.** Each lattice panel now starts at `max(z_f0 + 0.05, min(FF - 0.85, g - 0.10))`, with `g` the
  lowest bilinear DEM at the panel's two ends and middle. Over the N end of the N porch (v -598.3..-595.7) the lattice
  bottom is now 23.37 against DEM 23.48..23.94 (was 23.99, up to 0.5 m over grade);
  `renders/review/contact_probe_after_fix.txt`. Elsewhere it is unchanged (buried).
- **Defect 2 (low, optional), not changed.** The 1 m DEM can't place a compact street flight; the current one stays
  above grade everywhere.
- **Defects 4-6, nothing to model.** Assumed faces are stated in the manifest note; trees are for integration.
- **Checks.** `audit_after_fix.txt`: no BURIED rows; the COPLANAR list is the same set the review cleared.
  `contact_probe_after_fix.txt`: no TREAD row with `rel` < 0.
  `hero.mjs verify --accept-iou` (same waiver): roof median 0.041, p95 0.145, IoU tolerant 0.6677, model-only 0, ok.
  `hero.mjs stats`: 8,186 tris, 8 materials, shadow 130 / 3k, collider 5,023 / 16k, all ok.
