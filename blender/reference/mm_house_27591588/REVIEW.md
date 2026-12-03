# Roselawn Houses (10 Roselawn Terrace): independent fidelity review

Reviewer pass 3, 2026-12-03. I did not build this model. I reviewed it only and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification. Adapted
  from the Boss House review (grid angle 28.55°); output in `audit.txt` and `lidar_only.json`.
- `multi.py`: WORKBENCH renders (top, 8 obliques, 15 eye-level / raised views).
- `gable_probe.py`: faces and normals of the front gable prism against the `M_Roof` skirt.
- `contact_probe.py`: door sills against the porch deck, porch-detail feet, stair and stoop treads against the DEM;
  output in `contact_probe.txt`.

All renders and the one Chrome session held a `render-lock.mjs` slot (owner `mm_house_27591588`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (+28.55°): larger u =
ENE (the street front), larger v = NNW (Margaret Morrison St). Model: `MM_HOUSE_27591588` in
`blender/mm_house_27591588.blend`, built by `src/massing.py` and `src/facades.py`. It has 24 mesh objects, 6,975 tris,
8 materials and 0 signs.

Evidence used:
- `hero.mjs verify` (re-run with the NOTES waiver) and `hero.mjs stats`, both identical to the facade pass.
- `audit.py` and `contact_probe.py` (above).
- WORKBENCH renders in `renders/review/`: `top`, `obl000`–`obl315`, `e_street`, `e_spor`, `e_npor`, `e_gap`,
  `e_nstep`, `ne`, `n_end`, `nw`, `w_back`, `w_stoop`, `sw`, `s_gap`, `se`, `roof_e`, `gable_ne`, plus one EEVEE
  `gable_ne_eevee`. The facade pass's EEVEE `front`, `ne`, `se`, `back` were also checked.
- Google Maps, Dec 2026. Viewed only; nothing was saved or traced.
  - Street View Jul 2007, pano "6 Roselawn Terrace", headings 241 (fov 100) and 262 (fov 55): the whole E front.
  - Street View Jul 2007, pano "5 Roselawn Terrace", heading 215: the N end and the N porch from the NE.
  - Satellite / 3D mesh top-down at ~48 m: the white deck, four dark roof vents, the red NW chimney, the porch roofs.
  - The tilted 3D view again would not frame Roselawn (it jumped to Margaret Morrison / Malvern), so there are no 3D
    obliques of the faces, as in the facade pass. The W back and S end are not visible in any imagery.
- Sign check: no lettering or house numbers were legible in any pano, so no `SIGN_` panel is expected.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.09 m, p95 0.41 m, bias −0.07, over 142 cells; the worst cells (29.5–29.96) are DSM smear round the flues. 0 model-only cells. Model max 32.4 is the TV mast; the DSM max in the footprint is 32.18. The lidar-only cells are all off-building (see Lidar metrics). |
| Massing | 4 | A two-storey bar of 10.40 × 25.45 m with a hipped shingle skirt round a white membrane deck, two shed-roofed front porches, three chimneys and four flues. The top-down matches it: white deck, four dark vents, a red stack near the NW corner, and porch roofs E of the skirt. The front gable over the S porch matches the 2007 pano. The tilted 3D could not be checked. |
| E front (street) | 3 | The porch rhythm, paired doors at each porch centre with a lamp beside each, X-lattice rails, the steps, the gable and the trim colour all match the 2007 pano. But the wall under the porches is cream (stucco or painted panelling) round the doors, not brick (defect 1), and two upper window groups differ from the pano (defect 3). |
| N end | 4 | The 2007 pano (heading 215) confirms the brick chimney breast running full height to the eave on the stucco upper floor. The window placement is assumed. The DEM's 1 m drop N of the wall is handled; the skin is buried to 20.73. |
| W back | 3 | Assumed, as NOTES says. The layout (back doors, kitchen windows, stoops, downspouts) is plausible. The rear stoops of houses 1–2 step down into ground that rises (defect 2). |
| S end | 3 | Not visible in any imagery (the next row 0.6–1 m away). One small upper window is a fair guess. |
| Roofs | 5 | Shingle skirt with fascia and gutter, white deck, chimney and flue caps with pots, the front gable with verge boards and louvre, and the TV mast with crossbars at the S chimney (in the 2007 pano). The gable prism meets the skirt cleanly; its slopes face outward (`gable_probe.py`). |
| Ground contact | 4 | BURIED is empty: no glass below grade. Every skin and porch base is buried 0.2–1.45 m. The front stairs land on grade (bottom treads 0.16 / 0.22 m above the DEM). Defect 2 (rear stoop steps buried 0.2–0.5 m) costs one point. |
| Model quality (web) | 4 | 6,975 / 60k tris. Glass naming is ok (`MAT_Glass`, double-sided); opaque materials are back-face culled. SHADOW 150 / 3,000, COLLIDER 4,084 / 16,000. The massing is closed (12 volumes, 0 non-manifold edges, positive volumes). Every detail object has `cm_collide = 0`. The 8 materials are exactly the pack's 8-mesh cap. Minor 5 mm sill-over-deck overlaps (defect 5). |

## Lidar metrics

`hero.mjs verify mm_house_27591588 --accept-iou "<NOTES reason>"`, re-run 2026-12-03, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.09 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.41 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.07 m | |
| iou_lidar (raw) | 0.6742 | |
| iou_lidar_tolerant | **0.7772** | ≥ 0.95 gate ✘ (waiver), ≥ 0.97 target ✘ |
| iou_osm | 0.7093 | |
| cells lidar-only > 1 m | 119 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 32.40 (mast) / 32.18 | |

My own classification of the 119 lidar-only cells (`audit.py`, verify's masks), all in the 6 m ring:

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 53 | tree and shrub crowns: the S gap, the front lawn E of the porches, the N end |
| solid > 4 m | 31 | 26 are the **next Roselawn row** S (v −594.8…−597.4, flat roof 31.9–32.4, 8–9 m above grade). 3 are at u ≈ 361 W (Disability Resources' edge and crowns). 2 are N-end crowns. |
| low (< 4 m) | 13 | 9 on the N-end terrace (shrubs the DEM smooths away), 2 at the S row's porch, 2 on the front lawn (the notice-board kiosk, which is in the pano in front of the S porch) |
| DSM only | 13 | interpolation under crowns and the steep NW slope |
| neighbour (Disability Resources outline) | 9 | Disability Resources |

None of these is structure of this row. **The NOTES waiver reason is fair and can be kept as is.**

## Prioritized defects

There are no HIGH defects. Nothing is mis-scaled, floating or buried, the roof fits the lidar, and the budgets pass.

### MEDIUM

**1. The ground-floor wall under both porches is brick; in the 2007 pano it is cream round the entrances.**
- **Where:** `F_E_skin` (`MM_HOUSE_27591588_FACADE_E`), the `MAT_BrickRed` band from grade to the belt at 25.65, on
  u 375.85–376.23 over the porch spans: v −590.85…−580.20 (S) and −578.50…−568.25 (N). Renders `e_spor.png`, `e_npor.png`.
- **Evidence:** pano "6 Roselawn Terrace", heading 262, fov 55. Under the N porch, the wall round the two doors and
  their lamps is light cream from the porch floor to the porch ceiling. Under the S porch, the wall either side of the
  door/window group reads light too. Red brick shows only on the outer ends of each porch, in the 1.7 m gap between
  the porches (with the downspout), and below the porch floor. The heading-241 view shows the same pattern.
- **Fix:** in `facades.py`, for side E between the porch floor (23.0) and the belt (25.65), give the wall
  `MAT_Stucco` over at least the entry bay of each porch, vc ± 2.9 (S vc −585.53, N vc −573.38). Use the whole porch
  span instead if a newer photo shows the window bays cream too. Keep the brick below 23.0, in the inter-porch gap
  (v −580.20…−578.50) and on the N and S ends. `MAT_Stucco` already exists, so the material count stays at 8.
  Re-check `e_spor` / `e_npor`.

**2. The rear stoops of houses 1–2 step down into ground that rises: the bottom 1–2 treads are buried 0.2–0.5 m.**
- **Where:** `F_Porches` (`MM_HOUSE_27591588_PORCHES`), the W stoops at v −587.1 and −584.9 (u 362.9–365.45, top
  22.98). Renders `w_stoop.png`, `w_back.png`, `back.png` (right-hand pair).
- **Evidence:** `contact_probe.txt` TREAD rows:
  - v −587.1: treads 22.79 / 22.60 / 22.41 against DEM 22.44 / 22.59 / 22.76, so the last tread is 0.35 m under grade.
  - v −584.9: treads 22.80 / 22.63 / 22.45 / 22.28 against DEM 22.34 / 22.48 / 22.64 / 22.79, so the last two are
    0.19 and 0.51 m under.
  - The DEM 1 m W of these doors is 22.6–22.8, only 0.2–0.4 m under the 23.0 floor.
  - The N stoops (v −574.3, −572.1) are fine: their bottom treads are 0.14 / 0.28 m over the DEM.
- **Fix:** in `facades.py`'s stoop builder, stop adding steps once a tread would be within 0.10 m of the DEM at its
  outer edge: `n = max(0, ceil((FF - dem_at_foot - 0.10) / riser))`. That leaves a landing with 0–1 step for houses
  1–2. The unresolved 24.0–24.4 lidar band behind houses 1–2 (NOTES) may be a raised rear terrace or retaining wall.
  Without imagery leave it out, but do not add steps that run into the slope.

### LOW

**3. Two upper-floor window groups differ from the 2007 pano.**
- **Where:** `F_E_skin` / `F_E_detail`, upper row 26.15–27.55.
  - The S-most twin of the S pair is at v ≈ −589.43 (vc − 3.90).
  - The S-most twin of the N pair is at v ≈ −577.28 (vc − 3.90).
- **Evidence:** pano "6 Roselawn Terrace", headings 241 and 262:
  - Over the S porch, from S to N: two separate singles, then the close pair with a shelf under the gable, then a
    pair with a shelf.
  - Over the N porch, from S to N: a wider group of three lights with a shelf, then two singles, then a pair.
  - The model has a twin at the S end of each porch, and its gable pair is two singles 2.1 m apart.
- **Fix (optional):**
  - Split the S-pair twin at vc − 3.90 into two singles about 1.2 m apart.
  - Make the N-pair twin at vc − 3.90 a triple, about 2.2 m wide.
  - Pull the two gable singles closer together (vc ± 0.65), keeping the shelf.
  - The 2007 pano is low-resolution and tree-shaded, so only do this if it reads the same in a closer view.

**4. The porch base is closed brick; the 5 Roselawn pano shows brick piers under the posts.**
- **Where:** the `F_Porches` brick foundation blocks, u 375.85–379.0, z grade…23.0.
- **Evidence:** pano "5 Roselawn Terrace", heading 215: red brick piers under the N porch posts, and the panels
  between them in shadow. NOTES mentions lattice skirts on the S row (2019).
- **Fix (optional):** recess the panels between the piers by 0.10 m, in `MAT_Soffit` or a dark brick, keeping
  0.45 m piers under each post. If the material budget is a concern, leave it as is. Do not add a lattice material:
  that would be a 9th.

**5. Door sills sit 5 mm over the porch deck and the rear stoops (possible far-distance flicker).**
- **Where:** `F_E_skin` `MAT_Concrete` sills at z 23.005 over u 375.85–375.99. Four doors: v −586.78…−585.77,
  −585.27…−584.28, −574.62…−573.63, −573.13…−572.12. They overlap the `F_Porches` deck top at 23.000. The W sills
  (`F_W_skin`, u 365.31–365.45) at 23.005 overlap the stoop tops at 22.98.
- **Fix:** end the E sills at the wall face (u ≤ 375.95), or lift them to 23.02 so they read as a threshold. The
  same material on both sides makes any flicker hard to see.

**6. Chimney and flue bottoms are coplanar with the main soffit (27.90).**
- **Where:** `M_Chimney_N` (v −567.75…−566.95) runs past the N wall (−567.00) into the eave. Its bottom face at
  27.90 coincides with the `M_Roof` soffit over a 5 cm strip, u 372.55–374.25.
- **Fix (optional):** start the stack at 27.92, or end it at v −567.00. The other stacks' bottom faces are inside
  the roof volume and are not visible.

**7. The W back, S end and N-end windows are assumed.**
- **Where:** `F_W_*`, `F_S_*`, `F_N_*`.
- **Fix:** none; say so in the manifest `note`. No imagery shows these faces.

**8. No sign, and the materials are at the pack cap.**
- No lettering or house number was legible, so no `SIGN_` is needed.
- Any addition must reuse one of the 8 existing materials, since 8 materials make 8 meshes, the `model-pack.mjs`
  limit.

**9. Site items (landscape, not this hero):**
- The notice-board kiosk on the front lawn in front of the S porch (lidar-only low cells at u 379–382).
- The front-lawn shrubs.
- The N-end terrace with shrubs or a low wall (DEM 20.0–20.5, returns at 22.4–23.5).
- Roselawn Terrace's front walks and the steps down to them from the street.
- `tree_hero_clash.py --hero mm_house_27591588 --fix` at integration (from the task notes).

## Notes for the export lane

- **Verify gate:** run `hero.mjs verify mm_house_27591588 --accept-iou "<reason>"` with the reason already in
  `hero/verify.json` (`iou_waiver`). My classification above agrees with it.
- **Fix order:** defect 1 and defect 2 (both in `facades.py`), then optionally 3, 5 and 6.
  - Re-run `facades.py` (it re-execs the massing).
  - Then run `verify --accept-iou …`, `stats`, `export` and `pack`.
  - Re-run `renders/review/audit.py`: BURIED must stay empty.
  - Re-run `renders/review/contact_probe.py`: no TREAD row may have `rel` < 0.
  - Re-render `e_spor e_npor w_stoop` with `multi.py` inside the render lock.
- **Budgets:** plenty of room (7.0k / 60k tris, collider 4.1k / 16k). Do not add a 9th material.
- **Manifest:** the name is `Roselawn Houses (10 Roselawn Terrace)`. `sources` are the three published links in
  NOTES.md. The `note` should say that the W back, S end and N-end windows are assumed, and that the colours come
  from the 2007 imagery.
- **Integrate (task notes):** after integration, run
  `uv run --project pipeline python pipeline/tree_hero_clash.py --hero mm_house_27591588 --fix`. Then run
  `uv run python build_landscape.py` in `pipeline/`, re-check to 0 unresolved, and commit the tree fix.

## Fixes after review (export lane, 2026-12-03)

All the fixes are scripted in `src/facades.py` and `src/massing.py`. Re-running `facades.py` rebuilds everything and
saves the file. The pre-fix copies are `renders/review/facades_pre_fix.py.bak` and `massing_pre_fix.py.bak`.

| # | Severity | Status | What changed |
|---|---|---|---|
| 1 | medium | fixed | `walls_up(..., stucco_bays=...)`: on the E front, the ground floor between the porch floor (23.0) and the belt (25.65) is `MAT_Stucco` over each porch's entry bay, vc ± 2.9 (vc −585.53 and −573.38). A green corner board covers each brick/stucco seam. The brick stays below 23.0, on the porch ends and in the gap between the porches. |
| 2 | medium | fixed | Rear stoops: the step count now comes from the bilinear DEM. Behind houses 1-2 the grade climbs back to floor level by u ≈ 363.1, so no flight fits. The pad runs out W until the grade is one riser below it: to u 363.6 (v −587.1, riser 0.197) and to u 363.5 (v −584.9, riser 0.18), with no treads. Houses 3-4 keep a flight, now 7 risers of 0.174 and 0.199 to the foot grade. `contact_probe_after_fix.txt` has no TREAD row with rel < 0. |
| 3 | low | not done | Upper window grouping. The 2007 pano is too low-resolution to justify changing it, as the review said. |
| 4 | low | fixed | Porch base: brick piers 0.45 m wide under every post. The panels between them are recessed 0.10 m in `MAT_Soffit`. The material count stays at 8. |
| 5 | low | fixed | Door thresholds now top out at FF + 0.02 (23.02 on the E, and 2 cm proud of the 22.98 pads on the W), so they no longer sit coplanar with the deck or pads. The audit's Concrete-on-Concrete COPLANAR pair is gone. |
| 6 | low | fixed | `M_Chimney_N` now ends at the N wall, v −567.00 (it was −566.95), so no stack bottom shows under the eave. |
| 7 | low | n/a | The assumed faces are listed in the manifest `note`. |
| 8 | low | n/a | Still no sign. Still 8 materials and 8 meshes. |
| 9 | low | for integration | Run `tree_hero_clash.py --hero mm_house_27591588 --fix`, then `build_landscape.py` (in the manifest note). |

**Re-checks**
- `hero.mjs verify --accept-iou <existing waiver>`: ok, and unchanged. Roof median 0.09, p95 0.41, iou_lidar_tolerant
  0.7772, 119 lidar-only cells, 0 model-only cells.
- `hero.mjs stats`: 6,985 triangles, 8 materials, glass naming ok. Shadow 150 / 3k, collider 4,077 / 16k (not collapsed).
- `audit.py` gives `audit_after_fix.txt`: BURIED is empty and no mesh is degenerate.
- Renders in `renders/review/after_fix/`, made under the render lock: `e_spor`, `e_npor`, `w_stoop`, `e_street`, `w_back`.
- `hero.mjs export` and `pack --glass-id`: `public/models/mm_house_27591588.glb` is 235.4 kB with 8 meshes,
  8 primitives and 6,985 tris, and `hero/pack.json` has ok = true.
- Manifest: `data/heroes/mm_house_27591588.json`, name "Roselawn Houses (10 Roselawn Terrace)", hideProcedural [],
  3 viewpoints and 3 sources.
