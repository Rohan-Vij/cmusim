# Alumni House: independent fidelity review

Reviewer pass 3, 2026-12-03. I did not build this model. I reviewed it only and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification (adapted from
  the Boss House review; output in `audit.txt` and `lidar_only.json`).
- `multi.py`: WORKBENCH renders (top, 8 obliques, 12 eye-level views).
- `coplanar_probe.py`: lists the cross-material coplanar face pairs behind the audit's hits.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `alumni_house`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (−11.76°):
`u = x cos + y sin` runs along Forbes Ave (larger u = ENE), `v = −x sin + y cos` runs away from Forbes (larger v = NNW,
the back). Model: `ALUMNI_HOUSE` in `blender/alumni_house.blend`, built by `src/massing.py` and `src/facades.py`.
50 mesh objects, 11,614 tris, 8 visual materials + 2 sign materials, signs `SIGN_1` "Alumni House", `SIGN_2` "5017".

Evidence used:
- `hero.mjs verify alumni_house --accept-iou "<same reason>"` and `hero.mjs stats alumni_house`, re-run: identical to the
  facade pass (verify.json rewritten with the same waiver text).
- `audit.py`: 26 massing volumes closed (0 non-manifold edges, all positive volume); no degenerate faces; the BURIED
  glass list is empty; every skin bottom is 0.3–1.8 m under the DEM.
- WORKBENCH renders in `renders/review/` (REF hidden except the terrain): `top`, `obl000`…`obl315` (numbered by the
  world heading the camera looks toward), and eye level `s_street`, `s_close`, `porch`, `sw`, `se`, `e_side`, `e_far`,
  `w_side`, `n_lot`, `n_close`, `ne`, `nw`.
- Google Maps, Dec 2026, viewed only (nothing saved or traced):
  - Street View Forbes Ave (Nov 2024) at 40.444468, −79.942125, heading 8–10, vfov 60 and 22 (the S front, porch close).
  - Street View Morewood Pl (Nov 2020) at 40.444729, −79.941940, heading 282 (the E side).
  - Street View back lot (Nov 2020) at 40.444939, −79.942037, heading 200 (the N gable, fire escape, addition).
  - Street View W lot (Nov 2020) at 40.444814, −79.942365, heading 95 (the W side behind its tree, the addition W face).
  - Google 3D oblique from the S (heading 1, tilt 48): massing, roofs, porch roof.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.109 m, p95 0.247, 0 model-only cells; model max z 32.19 vs the chimney lidar tops 32.18 / 32.12. Brick skins sit 0.10 m proud of the massing, on the outer edge of the wall-face returns (W 281.75 vs returns 281.7–282.0, E 295.75 vs 295.5–295.8, S 24.75 vs 24.8–24.9, N 40.30 vs 40.0–40.3). No published dimensions exist to compare against. |
| Massing | 5 | Google 3D (S oblique) matches `obl000` / `top`: the gambrel main block with 3 front dormers and flush end chimneys, the rear wing as wide as the block under a N–S gable with three stacks and one E dormer, the bowed-centre porch, and the one-storey hipped addition at the NW. The gambrel break (lidar fit, rms 0.09) reads as one steep plane from Forbes, as NOTES.md says; keep the lidar profile. |
| S front (Forbes) | 4 | Street View matches: 3 bays, dark-brown shutters on the 3 upper windows only (none on the ground floor, as modelled), 3 pedimented dormers, white box cornice, red double doors with "ALUMNI HOUSE" over them and the "5017" plaque to the W, six white round columns (pairs at the corners), red railings. Misses: the entrance columns are 2.9 m apart where the photo gives about 3.4 m (defect 3), the porch roof top is white where Google 3D shows dark roofing (defect 2), the steps are narrower with two side rails instead of one centre rail (defect 4), and the sashes are 6/6 everywhere (defect 5). |
| E side (Morewood Pl) | 5 | The 2020 pano matches window for window: the tall window at the S end and the pair at the N end of the ground floor with keystones in the stone belt course, 3 upper windows with stone lintels, the round-headed attic pair, the toothed brick quoins (same buff brick, as modelled), the wing bay with one window per floor, the arched E dormer, the white downspout at the junction and the stone base. |
| W side | 3 | The W pano sees the W gambrel end only through the SW tree: the end chimney, the raking cornice, one round-headed attic window and the apex window are visible, consistent with the mirrored E layout, but the floors below are hidden. The wing bay is left blank (unseen). The addition W face (two small windows, stone base) matches. Assumed layout: say so in the manifest note (defect 8). |
| N gable + addition | 4 | The back-lot pano matches: three round-headed attic openings with the centre one a door, the apex louvre, the red fire escape (landing at the attic door, a flight E down to a small landing, a flight back W to the upper-floor door landing, a hung bottom flight to the E), the upper window / door / small window over the addition, the back door with steps N, the E ground-floor window, the addition's two N windows, quoins and stone base. Misses: the brick stack over the addition stops 1.3 m short (defect 6) and the white post(s) at the addition's NW eave corner are not modelled (defect 7). |
| Roofs | 4 | Lidar-fitted gambrel (55° / 36°) and wing gable (39°), slate colour, dormers with pediment trim, stone chimney caps, dentilled raking cornices and returns. Every chimney flue is drawn as a face coplanar with its cap top (defect 1), and the porch roof top is white (defect 2). |
| Ground contact | 5 | The BURIED list is empty; every skin and the porch plinth is buried 0.3–1.8 m; the front door threshold is the porch deck (18.35) and the back door sits on its concrete landing; both stairs reach grade. |
| Model quality (web) | 4 | 11,614 / 60k tris. `MAT_GlassDark` is the only glass (double-sided), opaque materials are back-face culled. SHADOW 332 / 3,000 (26 massing objects), COLLIDER 6,062 / 16,000. Detail collections (`*_DETAIL`, fire escape, signs) carry `cm_collide = 0`. 8 visual materials = the pack's 8-mesh cap; sign materials live on sign nodes only. Signs are 12-tri boxes with real wording. Two cross-material z-fights (defects 1 and 6). |

## Lidar metrics

`hero.mjs verify alumni_house`, re-run 2026-12-03, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.109 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.247 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.109 m | (DSM max-of-cell reads ridges high) |
| cells_compared | 27 | small house, steep slopes |
| iou_lidar (raw) | 0.6486 | |
| iou_lidar_tolerant | **0.7776** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.745 | |
| cells lidar-only > 1 m | 119 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max in footprint | 32.19 / 31.85 | chimneys stand above the footprint's DSM max; raw chimney points reach 32.18 |

My classification of the 119 lidar-only cells (`audit.py`, raw points per cell). All are in the 6 m ring; none is inside
OSM; none is in a neighbour's outline.

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 86 | tree crowns: the big SW tree over the porch's W end and the SW roof corner, the W-wall trees and shrubs, the NE tree |
| solid > 4 m | 15 | dense crown cells of the SW tree (u 277–280, v 26–34, 9.5–12.3 m over the DEM, spread 0.3–1.3); the SE front-yard tree (u 296.6–297, v 21–23); the NE tree in front of the gable's E corner (u 292.8–294.2, v 43.9–45.6, z 21.9–22.7: north of the modelled fire escape, which ends at v 41.94; the back-lot pano shows a small tree there); one single-point cell at u 282.1, v 18.9 (the SW tree's edge over the porch corner) |
| low (< 4 m) | 15 | the 2.5 m flat pad 4–6 m N of the addition (u 284–288, v 51.5–52.7, z 19.3: the HVAC condenser pen in the back-lot pano), SE yard shrubs, the NE tree's low edge |
| DSM only | 3 | interpolation under crowns |

None of these is Alumni House structure. **The waiver text in verify.json is fair** and can be kept. A version with these
counts if the export lane wants one:
"119 lidar-only cells, none Alumni House structure (renders/review/audit.py): 86 multi-return tree crowns (the SW tree
over the porch and SW roof corner, W-wall trees and shrubs, NE tree); 15 dense crown cells (SW tree, SE yard tree,
the NE tree N of the fire escape); 15 low cells, mostly the HVAC pen pad 4-6 m N of the addition; 3 DSM-only;
0 model-only cells; roof residual median 0.11 m".

## Prioritized defects

There are no HIGH defects. Nothing is mis-scaled, floating or buried, the massing matches lidar and Google 3D, every
face but the W one matches Street View, and the budgets pass.

### MEDIUM

**1. Every chimney's dark flue is a face coplanar with its stone cap top (z-fighting on all 5 chimneys).**
- **Where:** `F_Roof_detail` (`ALUMNI_HOUSE_ROOF_DETAIL`). `MAT_RoofShingle` flue faces lie in the `MAT_CastStone` cap
  top planes:
  - `M_Chimney_W` cap u 281.80–282.80, v 27.10–28.85, z 32.19 (flue u 281.97–282.63, v 27.27–28.68);
  - `M_Chimney_E` cap u 294.75–295.70, v 26.95–28.45, z 32.13;
  - `M_Chimney_WingW` cap u 281.95–283.30, v 36.70–38.50, z 30.28;
  - `M_Chimney_Ridge` cap u 287.70–288.65, v 38.25–39.30, z 31.09;
  - `M_Chimney_WingE` cap u 291.40–293.10, v 39.15–40.30, z 31.01.
- **Evidence:** `coplanar_probe.py` (`PAIR F_Roof_detail MAT_CastStone … MAT_RoofShingle`, +Z normals, same z). In
  `top.png` the cap tops render as a frame around an undecided centre. Every elevated view in the sim (third-person
  camera, upper floors of the neighbours) will flicker there.
- **Fix:** in `facades.py`'s chimney cap code, either cut the cap's top face into a ring around the flue opening, or
  make the flue a recessed box (top 0.05 below the cap top, with inner walls). Do not lift the flue above the cap:
  the W stack is already 0.01 over its lidar top. Re-run `coplanar_probe.py`: no CastStone/RoofShingle pair should remain.

**2. The porch roof top is white; the real porch roof is dark roofing.**
- **Where:** `M_Porch_Roof` (u 282.70–294.80, v 21.00–24.90, top z 21.27) and `M_Porch_Roof_Centre`
  (u 287.15–290.35, v 20.55–21.05), both all `MAT_WhitePanel`.
- **Evidence:** the Google 3D S oblique shows the porch roof as a dark grey surface with a white edge, like the
  addition roof. White is right only for the fascia / entablature, which Street View confirms. From any elevated camera
  the model shows a bright white slab across the whole front.
- **Fix:** in `massing.py`, give the top (+Z) faces of both porch slabs `MAT_RoofShingle` and keep the sides and soffit
  `MAT_WhitePanel`. This adds no material (still 8). The shadow proxy is unaffected.

### LOW

**3. The entrance columns are too close together, and the bowed centre is a box.**
- **Where:** `F_Porch_porch`, the two centre columns at u 287.30 / 290.20 (v ≈ 20.70), 2.90 m on centres.
- **Evidence:** in the Forbes pano at vfov 22, the two columns either side of the steps measure about 3.4 m on centres
  at the porch front's distance (scaled from the 4.05 m bay spacing of the upper windows, with the parallax of the pano
  3.6 m E of the axis taken out). They stand at the ends of the bow, which spans about the same width.
- **Fix:** put the centre columns at about u 287.05 / 290.45 (sc0 − 0.10 and sc1 + 0.10 in `porch()`), on the
  porch's front line where the bow starts, and stretch the centre entablature box to them. The NOTES.md item "bowed
  centre read as a box" can stay a box.

**4. The front steps are narrower than the real ones, with the wrong handrails.**
- **Where:** `F_Porch_porch` steps, u 287.65–289.85 (2.2 m), and `F_Porch_detail`'s two side handrails.
- **Evidence:** the Forbes pano shows the steps about 3.3–3.5 m wide at the foot, between low stone cheek blocks (used
  as planters), with one red handrail on the centre line.
- **Fix:** optional. Widen the steps to the column spacing of defect 3 (about 3.3 m), add a 0.5 m stone cheek block at
  each end of the bottom 3 treads (`MAT_CastStone`), and replace the two side rails with one centre rail.

**5. The sash pattern is 6/6 everywhere.**
- **Where:** all `F_*_detail` window grids on the S, E and W faces.
- **Evidence:** the Forbes and Morewood Pl panos show 6/1 upper-floor windows (6 lights over a plain lower sash) and
  1/1 ground-floor windows; the dormers look 6/6.
- **Fix:** optional. Drop the lower-sash muntins upstairs and all muntins on the ground floor. This also saves triangles.

**6. The brick stack on the N wall over the addition is about 1.3 m too short, and its cap z-fights.**
- **Where:** `F_N_skin`, stack u 287.00–288.05, v 40.28–40.78, top 23.0. Its `MAT_BuffBrick` top face and the
  `MAT_CastStone` cap face (u 286.94–288.10, v 40.28–40.84) are both +Z at z 23.0 (`coplanar_probe.py`).
- **Evidence:** in the back-lot pano the stack rises between the upper-floor door and the small window to well above the
  window heads (about 24.3, under the attic sills). The lidar near the wall is too mixed with the fire escape to settle it.
- **Fix:** raise the stack to about 24.3 with the cap from 24.30 to 24.38 above the brick top, so the two faces no
  longer share a plane.

**7. The white post(s) at the addition's NW eave corner are missing.**
- **Where:** the addition's NW corner, around u 280.3–280.7, v 46.7–47.3 (`F_Add_N_skin` / `F_Add_W_skin`, with a
  downspout in `F_Add_N_detail`).
- **Evidence:** the back-lot pano shows a white square post under the fascia beyond the N face's W quoins. The W-lot pano
  shows the roof running past the brick at the N end, carried on two white posts. The lidar roof edge (raw points to
  u 280.36, v 47.12 at z 20.8) agrees with the modelled eave, so the posts stand under the existing eave, likely with an
  open corner bay.
- **Fix:** add one or two 0.15 m square white posts (`MAT_WhitePanel`, in the TRIM_DETAIL collection) from grade to the
  fascia at the eave corner (u ≈ 280.35, v ≈ 47.15, and if wanted u ≈ 280.35, v ≈ 46.2). If the export lane wants to
  match the open bay, stop the N and W brick skins about 1 m short of the corner. Otherwise record it in the note.

**8. The W face below the attic and the W wing bay are assumed.**
- **Where:** `F_W_skin` / `F_W_detail` (mirrored from E), wing bay v 35.4–40.2 left blank.
- **Fix:** no model change; say so in the manifest `note` (the SW tree hides it in every view).

**9. Remaining coplanar hits are harmless.**
- Hidden faces inside the massing (`M_Walls` / `M_Attic_*` / `M_Cornice*` at z 25.0, dormer bottoms at 24.95), and
  undersides under the porch and addition roofs.
- Same-material base-cap corners at z 17.80.
- Edge-on rake and dentil end faces in the rake planes (u 281.3 / 296.2, wing v 40.9). These are bounding-box false
  positives.
- Door and landing sills that only abut (S door at 18.35, fire-escape landings at 21.85 and 25.30).
- No fix needed.

**10. Site items (landscape / trees, not this hero):**
- The SW tree crown over the porch's W end and the SW roof corner (a real tree: shrink `r`, do not remove it).
- The W-wall trees and shrubs, the SE front-yard tree, and the NE tree N of the fire escape.
- The front walk steps through the clipped hedges from Forbes Ave.
- The red accessibility ramp along the E side of the porch.
- The HVAC condenser pen and dumpster N of the addition.
- At integrate (task notes), run `uv run --project pipeline python pipeline/tree_hero_clash.py --hero alumni_house --fix`,
  then `uv run python build_landscape.py` in `pipeline/`, re-check to 0 unresolved, and commit the tree fix
  (`public/data/trees.json` and its overrides).

## Notes for the export lane

- **Verify gate:** keep `--accept-iou` with the existing reason or the counted one above. The roof residuals meet the
  target; leave the roof planes on the lidar fit.
- **Fix order:**
  - Defect 1 (needed) and defect 2 (needed), then 6, 3 and 7 if time allows. 4 and 5 are optional.
  - Make all the changes in `facades.py` / `massing.py`, then re-run `facades.py` (it re-execs the massing).
  - Then run `verify --accept-iou …`, `stats`, `export` and `pack --glass-id`.
  - Re-run `renders/review/audit.py`: BURIED must stay empty.
  - Re-run `renders/review/coplanar_probe.py`: no flue/cap or stack/cap pairs.
  - Re-render `top s_close n_close` with `multi.py` inside the render lock.
- **Budgets:** ample (11.6k / 60k tris, collider 6.1k / 16k). Do not add a 9th visual material; `MAT_RoofShingle`
  covers the porch roof, flues and posts' needs.
- **Manifest:**
  - `sources`: the CMU *Heart & Home* article (NOTES.md).
  - `note`: the assumed W face, the boxed bow, and the 2024 shutter colour (they were red in 2015).
  - `hideProcedural`: check that no other OSM way overlaps the footprint.

## Fixes after review (export pass)

All fixes are scripted in `src/massing.py` / `src/facades.py`. Re-run `facades.py`, which re-runs the massing first.

- **Defect 1 (medium), chimney flues fixed.** Each stone cap's top is now a ring around a dark flue recessed 5 cm
  below the cap top (four inner walls and a floor). The flue no longer lies on the cap top, and no stack is raised.
  `coplanar_probe.py` finds no flue/cap pair.
- **Defect 2 (medium), porch roof fixed.** The +Z faces of `M_Porch_Roof` and `M_Porch_Roof_Centre` are
  `MAT_RoofShingle`. The fascia sides and soffit stay `MAT_WhitePanel`. Still 8 visual materials.
- **Defect 3 (low), entrance columns fixed.** They stand at the ends of the bow on the front line, u 287.05 / 290.45
  (3.4 m apart), under the front beams. The front railings stop at them. The bow itself is still a straight box
  (manifest note).
- **Defect 4 (low), front steps fixed.** The steps are now 3.2 m wide (the whole bowed bay), with 0.45 m cast-stone
  cheek blocks at the bottom three treads and one red handrail on the centre line.
- **Defect 5 (low), window lights fixed.** Upper-floor double-hungs are 6/1 (muntins in the upper sash only) and
  ground-floor ones are 1/1. The dormers stay 6/6, and the small attic and vent lights are unchanged.
- **Defect 6 (low), N stack fixed.** The brick runs 20.50 to 24.30 with no top face, and the cast-stone cap sits on it
  at 24.30-24.38. `coplanar_probe.py` finds no stack/cap pair.
- **Defect 7 (low), NW posts added.** Two 0.15 m white posts (`F_Add_posts`, TRIM_DETAIL, `cm_collide = 0`) run from
  grade to the eave soffit (20.45) at u 280.35, v 47.15 and v 46.20. The brick corner is kept, and the open bay is
  recorded in the manifest note.
- **Defect 8 (low), no model change.** The assumed W face and W wing bay are recorded in the manifest note.
- **Defects 9 and 10, no change here.** Defect 9 is harmless. Defect 10 (tree fix) is left for the integrate step.

**Re-checks:**
- `hero.mjs verify --accept-iou` with the same reason gives the same result: median 0.109, p95 0.247, model-only 0,
  `iou_lidar_tolerant` 0.7776 (waived), ok.
- `hero.mjs stats`: 11,310 triangles, shadow 332, collider 6,078 (not collapsed), glass naming and signs ok.
- `renders/review/audit_after_fix.txt`: all 26 massing volumes are closed, and there are no BURIED or DEGEN lines.
- Renders are in `renders/fix/` (top, s_close, n_close, porch, nw), made inside the render lock.
- `hero.mjs pack --glass-id`: 335.9 kB, 8 meshes / 8 primitives, 11,286 triangles, 8 materials, ok.
- `hideProcedural` is empty. No other OSM building overlaps the footprint in `public/data/buildings.json`.
