# Margaret Morrison Apartments: independent fidelity review

Reviewer pass 3, 2026-12-03. I did not build this model. I reviewed it only and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification, plus a
  stoop section (concrete treads against the DEM) and a neighbour-clash test. Adapted from the Boss House review;
  output in `audit.txt` and `lidar_only.json`.
- `multi.py`: WORKBENCH renders (top, 8 obliques, 11 eye-level views).
- `stoop_lidar.py`: raw lidar returns beside each long wall in the stoop-landing and rail height bands.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `margaret_morrison_apts`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (+28.5°):
`u = x cos + y sin` runs across the row (larger u = ENE, the E lane), `v = −x sin + y cos` runs along it (larger
v = NNW, the N alley). `d` below is the distance from a unit's N end (v1 − v). Model: `MARGARET_MORRISON_APTS` in
`blender/margaret_morrison_apts.blend`, built by `src/massing.py` and `src/facades.py`. It has 50 mesh objects,
6,902 tris, 8 materials and 0 signs.

Evidence used:
- `hero.mjs verify margaret_morrison_apts --accept-iou "<NOTES waiver>"` and `hero.mjs stats`, re-run. Both match the
  facade pass exactly.
- `audit.py` (see above). `BURIED` is empty, all 16 massing volumes are closed (0 non-manifold edges, positive volume),
  no model vertex is inside a neighbour outline.
- Raw lidar (`src/_pts.npy`, class-1 returns > 1.5 m over bare earth) with `stoop_lidar.py`.
- WORKBENCH renders in `renders/review/` (REF hidden except the terrain): `top`; `obl000`…`obl315` (60 m out, 75 m up,
  named by the world heading the camera looks toward); eye level `w_far`, `w_gap_n`, `w_gap_s`, `w_b_door`, `e_far`,
  `e_lane_n`, `e_lane_s`, `e_c_door`, `n_alley`, `s_hill`, `step_w`.
- Google Maps, Dec 2026, viewed only (nothing saved or traced): satellite top-down, and 3D obliques from the ENE at
  heading 250. Street View has no coverage in this block interior (agrees with NOTES.md); the 3D mesh is too coarse
  for window sizes.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.05 m, p95 0.41 m, bias −0.03; the p95 cells all straddle a 0.4 m step or a coping (max-of-cell DSM). Walls sit on the 0.1 m wall-return histogram peaks for A–D; E (under crowns) follows the A/C pattern. 0 model-only cells; `model_max_z` 32.05. The stagger (0.95 m) and the 0.4 m roof steps match the lidar profiles and Google top-down. |
| Massing | 5 | Five flat-roofed brick boxes, alternately staggered, stepping up to the S, with coping rims and a duct run on each roof. Google top-down and the heading-250 3D view show the same five white roofs, the same stagger and steps, and the rooftop runs at mid-depth. |
| W face (court) | 3 | Two window rows under the coping plus a door + stoop per unit match the obliques; the half-sunk lower row is an inference. The **door / stoop column is about 1.4 m too far N** on every unit (defect 1). |
| E face (lane) | 3 | Same layout mirrored; downspout per unit agrees with the lidar's light returns just outside the E walls at roof height. Same door offset (defect 1). |
| End faces (N of A, S of E) | 3 | Not visible in any imagery (4 m alley N, hillside S). Two windows per row is a fair guess; E's S face correctly keeps only the upper row (grade 27–28). |
| Roofs | 4 | White membrane, light coping, duct runs with cross arms, hatches and vent stacks. Google top-down shows the duct as a light pipe loop that crosses the unit boundaries (B→C→D) rather than separate per-roof bars (defect 5). |
| Ground contact | 4 | `BURIED` empty; every skin is buried 0.2–3.9 m; no floating doors. Lidar landings sit ~0.2 m above the modelled entry floor (defect 2), and two E stoops' lowest treads sink 3–6 cm into the DEM (defect 3). |
| Model quality (web) | 4 | 6,902 / 60k tris. Glass naming ok (`MAT_GlassDark`, double-sided); opaque materials back-face culled. SHADOW 292 / 3,000 (massing), COLLIDER 4,700 / 16,000. All detail objects carry `cm_collide = 0`. 8 materials = the pack cap. Only same-material or hidden coplanar overlaps. Duplicate `.001` object names (defect 4). No `SIGN_` (none visible anywhere). |

## Lidar metrics

`hero.mjs verify` re-run 2026-12-03, identical to the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.05 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.41 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.03 m | |
| iou_lidar (raw) | 0.6087 | |
| iou_lidar_tolerant | **0.730** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.8944 | |
| cells lidar-only > 1 m | 267 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max_in_footprint | 32.05 / 48.52 (crown over E) | |

My own classification of the 267 lidar-only cells (`audit.py`, all in the 6 m ring, none inside OSM):

| class | cells | what it is |
|---|---|---|
| multi-return (spread > 1.5 m) | 178 | tree crowns over E, S of the S wall and on the hillside |
| solid > 4 m | 31 | 16 are the **Disability Resources S wall** at v −576.3…−577.2 (z 31.3–31.5, just outside its OSM ring); 9 are the W-side small tree / SW crown fringe (u 336.6–340.3, v −603…−616); 4 are SE crown fringe (u 361–364, v −615…−616); 2–3 are thin returns 1 m off the E walls (u 358.9–359.6) |
| low < 4 m | 24 | W-side shrub mass (u 337.5–340.4, v −597…−607.5, spread up to 1.5 m) and DSM interpolation across the N alley (v −578.4…−579.4) |
| neighbour (Disability Resources outline) | 14 | Disability Resources |
| DSM only | 11 | interpolation under crowns |
| crown > 14 m | 9 | crown tops over E |

None of these cells is Margaret Morrison Apartments structure. **The waiver reason in NOTES.md / verify.json is
fair** and can stay as it is.

## Prioritized defects

There are no HIGH defects. Nothing is mis-scaled, floating or buried, the massing matches the lidar and Google 3D,
and the budgets pass.

### MEDIUM

**1. Every door + stoop sits ~1.4 m too far N (column d = 1.45; the lidar landings are at d ≈ 2.5–3.5).**
- **Where:** `long_face()` in `src/facades.py` puts the door in column 1 at `d = 1.45` from the unit's N end on both
  long faces: objects `F_{A..E}_W_skin` / `F_{A..E}_E_skin` (door leaf, transom, stoop) and `F_{A..E}_{W,E}_detail`
  (frame, rails). World stoop centres e.g. A W at (u 341.7, v −583.9), C E at (u 358.8, v −598.6).
- **Evidence:** `stoop_lidar.py`. Each unit shows a flat landing-height cluster against the wall, at off 0.2–2.0 m,
  plus rail-height returns ~0.9 m above it:

  | unit/side | landing d p5–p50–p95 | landing z (median) | model entry FFL |
  |---|---|---|---|
  | A W | 2.44 – 3.45 – 5.34 | 24.24 | 24.07 |
  | A E | 2.42 – 2.96 – 5.52 | 24.30 | 24.07 |
  | B W | 2.07 – 2.49 – 3.03 | 24.74 | 24.48 |
  | B E | 2.16 – 3.14 – 5.24 | 24.63 | 24.48 |
  | C W | 0.78 – 2.76 – 4.10 | 25.04 | 24.89 |
  | C E | 2.02 – 4.25 – 6.71 | 25.10 | 24.89 |
  | D E | 2.14 – 2.51 – 3.04 | 25.50 | 25.28 |

  D W and E W/E are under shrubs / crowns (too few returns). NOTES.md itself reads the obliques as "a light shape a
  little N of the unit's centre", which is d ≈ 2.5–3.5, not 1.45. The Google top-down also shows the dark stoop
  shapes on the E side about a third of the way down each unit. The model's stoop (1.4 m wide, at d 0.75–2.15) misses
  the lidar landing for every unit where one is visible.
- **Fix:** in `long_face()`, put the door column at `d = 2.9` (a constant for all units/sides keeps the rhythm), and
  re-space the entry and lower windows into the S part of the unit, e.g. `d = 4.75` and `d = 6.15` (keep the
  existing grade checks). The upper row can keep 1.45 / L/2 / L−1.45 or shift its first column to sit over the door
  (`d = 2.9`); either is unconfirmed. Make sure the moved stoop (±0.70 m) still clears the inner corner at the N end
  of B and D (W) and A, C (E), where the neighbour's return skin is. Re-run `audit.py`: BURIED empty, STOOP lines with
  the treads near d 2.2–3.6.

### LOW

**2. Entry floor about 0.2 m below the lidar landings.**
- **Where:** `D_ENTRY = 5.60` in `facades.py` (door threshold / landing top at zr − 5.60).
- **Evidence:** table above: landing medians are zs + 0.15…+0.26 (mean ≈ +0.19).
- **Fix:** `D_ENTRY = 5.40` (door + stoop only; the window rows can stay). One more riser where the grade allows.

**3. Two E stoops have their lowest tread 3–6 cm under the DEM.**
- **Where:** `F_B_E_skin` (tread top 23.24 at u 360.24, v −591.25, DEM 23.27) and `F_D_E_skin` (24.07 at u 360.34,
  v −605.9, DEM 24.13). The lane grade rises 0.2–0.3 m outward there, but `door()` takes `g` from only two samples
  (OFF + 1.2 and OFF + 2.5) and then lays 8 risers out to ~3.1 m.
- **Fix:** in `door()`, sample the grade at the actual foot (`OFF + land + (n−1)·tread`) and iterate once, or clamp
  each tread top to `≥ gz(foot) + 0.05`. Re-check the STOOP lines in `audit.py` (`lowest_rise_over_grade` > 0).

**4. Duplicate object names from the stagger returns.**
- **Where:** `F_B_W_return_skin` / `F_B_W_return_skin.001` (B projects W at both of its ends) and
  `F_D_W_return_skin` / `.001`; same pattern for C on the E side (`F_C_E_return_skin.001`).
- **Fix:** name them by step, e.g. `f"{proj['n']}_{side}_return_{'N' if proj is S else 'S'}"`. Cosmetic, but the
  `.001` suffix leaks into the glb node names.

**5. Rooftop duct reads as separate per-roof bars; Google shows a continuous light pipe loop crossing the units.**
- **Where:** `M_RoofRun_*` (massing, lidar-measured) and the cross arms in `F_Roof_detail`.
- **Evidence:** Google top-down: thin light pipe loops with rectangular kinks that run B→C→D across the coping
  lines, plus 2–3 small dark boxes per roof (the model has them).
- **Fix:** optional. Keep the lidar-measured runs as the volume; if wanted, add thin `MAT_MetalGrey` pipe segments
  (0.12 m) bridging the runs over the copings at u ≈ 349.5, `cm_collide = 0`.

**6. Facade layouts and the lower level are assumed.**
- **Where:** every `F_*_skin` / `F_*_detail`: window sizes, the three-column rhythm, the half-sunk hopper row, the
  end-face windows, and the two-doors-per-unit (back-to-back) reading.
- **Evidence:** no Street View in the block; the 3D mesh shows two light window rows on the E faces and one light
  shape per unit at the foot. The lidar does confirm a landing on **both** long faces of A, B, C and on D E, which
  supports the back-to-back reading.
- **Fix:** no change; state it in the manifest `note`. A's W landing returns run to d 5.3 (a longer landing or a
  second door); leave as is unless better imagery appears.

**7. A/C boxes are all-or-nothing per face (a bug in `ac_pick()`).**
- **Where:** `ac_pick()` returns `(sum(map(ord, name + side)) + 3 * col) % 3 == 0`; the `3 * col` term is always
  0 mod 3, so the column never matters. Result: B W, B E, E W and E E have A/C in all three upper windows; A, C and D
  have none (`w_far.png`, `e_far.png`). The NOTES intent is "about one in three".
- **Fix:** use `+ col` instead of `+ 3 * col`, so each face gets exactly one A/C box.

**8. Same-material / hidden coplanar overlaps (no visible flicker expected).**
- Lintel boxes (`F_*_detail`, `MAT_BrickRed`) share the −Z plane with the skin's head reveal; same material.
- `M_Coping_*` outer faces share planes with `M_Unit_*` walls only inside the higher unit or under the `F_Roof_coping`
  cap; `M_RoofRun_*` bottoms sit on `M_Coping_*` / membrane level, inside. Nothing to fix.

**9. Site items (landscape, not this hero):**
- The W-side shrubs / small tree (u 337.5–341, v −595…−608.5) and the round fountain / planter in the W court.
- The tall crowns over E and S of the S wall (12–20 m over grade).
- The retaining wall / landing SW of E (u 337–342, v −616.5…−617, z ≈ 28).
- `tree_hero_clash.py --hero margaret_morrison_apts --fix` at integration (task notes).

## Notes for the export lane

- **Verify gate:** keep the existing waiver (`--accept-iou "<reason in verify.json>"`); my counts above agree with it.
- **Fix order:** defect 1 (the one that changes how the building reads), then 2 and 3 in the same `door()` /
  `long_face()` pass, then 4. 5 and 7 are optional. All in `src/facades.py`.
  - Re-run `facades.py` (it re-execs the massing), then `verify --accept-iou …`, `stats`, `export` and `pack`.
  - Re-run `renders/review/audit.py`: BURIED must stay empty and every STOOP `lowest_rise_over_grade` > 0.
  - Re-run `renders/review/stoop_lidar.py` from `src/` and compare the landing `d` with the new door column.
  - Re-render `w_far e_far w_b_door e_c_door` with `multi.py` inside the render lock.
- **Budgets:** plenty of room (6.9k / 60k tris, collider 4.7k / 16k). Do not add a 9th material.
- **Integrate (task notes):** after `build_buildings.py`, run
  `uv run --project pipeline python pipeline/tree_hero_clash.py --hero margaret_morrison_apts --fix`, then
  `uv run python build_landscape.py` in `pipeline/`, re-check to 0 unresolved, and commit the tree fix with the hero.
- **Manifest `sources`:** the two CMU Housing links in NOTES.md. Name: OSM way/27591681 is tagged
  `name=Margaret Morrison Apartments`, `building=dormitory`; "5148" is only a Google map label.

## Fixes after review

Export pass, 2026-12-03. All fixes are in `src/facades.py` (backup of the reviewed version:
`src/facades.py.prefix_export.bak`). It was re-run headless: it re-execs the massing, rebuilds every facade, roof and
detail object, re-applies the box UVs (1 unit = 1 m) to all 50 meshes and saves.

| # | Defect | Fix | Check |
|---|---|---|---|
| 1 (MEDIUM) | Doors and stoops 1.4 m too far N | `long_face()`: the door column is now at d = 2.90 from each unit's N end on both long faces. The entry and lower windows moved to d = 4.75 and 6.15, with the grade checks kept. The upper (bedroom) row keeps 1.45 / L/2 / L-1.45. The stoop (±0.70 m) now spans d 2.2 to 3.6, clear of the inner-corner return skins. | `audit_after_fix.txt`: the stoop centres are at v −585.35 (A), −592.70 (B), −600.05 (C), −607.35 (D), −614.65 (E), i.e. d = 2.9. That falls inside the lidar landing clusters (median d 2.5 to 3.5, `stoop_lidar.py`). |
| 2 | Entry floor 0.2 m low | `D_ENTRY = 5.40` (door threshold and landing top only). | Landing tops A 24.27, B 24.68, C 25.09, D 25.49, E 25.91. Lidar landing medians: A 24.24 / 24.30, B 24.74 / 24.63, C 25.04 / 25.10, D E 25.50. |
| 3 | Lowest E treads 3 to 6 cm under the DEM | New `stoop_grade()` takes the max bilinear DEM under the step run (landing edge to 0.2 m past the foot, middle half of the width). It iterates until the riser count and run length agree. The landing base uses the min grade under the landing minus 0.3 m. | Every STOOP line in `audit_after_fix.txt` has `lowest_rise_over_grade` > 0 (0.20 to 0.40; it was −0.03 / −0.06 on B E / D E). BURIED is empty. All 16 massing volumes are closed. |
| 4 | Duplicate `.001` return names | Each return is named by its step too: `F_<unit>_<side>_return_<N|S>`. | No duplicate object names (audit OBJ list). |
| 5 (optional) | Duct read as separate bars per roof | Thin `MAT_MetalGrey` pipe bridges (0.12 m) at u 349.5 join the runs B→C and C→D over the copings. Each sits just over the higher coping cap, with two legs down to the lower roof. It is in `F_Roof_detail`, so `cm_collide = 0`. The lidar-measured `M_RoofRun_*` volumes are unchanged. | `renders/after_fix/top.png` |
| 7 | A/C all-or-nothing per face | `ac_pick()` uses `+ col`, so each long face now has exactly one A/C box. | `renders/after_fix/w_far.png`, `e_far.png` |
| 6, 8, 9 | Assumed layouts, hidden coplanar overlaps, site items | No model change. Defect 6 is recorded in the manifest `note`. The integration notes keep the tree fix (`tree_hero_clash.py --hero margaret_morrison_apts --fix`, then `build_landscape.py`). | |

After the fixes, `hero.mjs verify` (same waiver, counts updated) gives:
- roof median 0.05 m, p95 0.41 m
- tolerant IoU 0.728 (was 0.730)
- 269 lidar-only cells (was 267): the stoops moved within the ring
- 0 model-only cells
- gate ok, waived

`hero.mjs stats` gives 6,918 tris, 8 materials, SHADOW 292 and COLLIDER 4,706 (not collapsed).

Packed glb: 228.1 kB, 8 meshes / 8 primitives. Renders `w_far e_far w_b_door e_c_door top` are in `renders/after_fix/`, made with `multi.py` inside the render lock.
