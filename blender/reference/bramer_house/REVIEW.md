# Bramer House: independent fidelity review

Reviewer pass 3, 2026-12-09. I did not build this model. I reviewed it only and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `rv_audit.py`: object audit (bounds in grid G, bottom against the DEM, materials, `cm_collide`, UV layers), massing
  closure, buried / high openings, a polygon-clipped coplanar scan across objects, inward-facing wall faces, and a
  0.25 m top-down ray grid over the roof for holes. Output in `audit.txt`.
- `multi.py`: WORKBENCH renders (top, 8 obliques, 10 eye-level views, 2 Street View matches, 4 close-ups).
- `probe.py` / `probe2.py`: dump the faces of given objects inside a grid-G box.
- `audit.json` is the builder's `src/audit.py` output (raw-point roof check, lidar-only classes); I re-checked its
  numbers but did not overwrite it.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `bramer_house`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (−23°):
`u = x cos + y sin` runs ESE (larger u = the parking court), `v = −x sin + y cos` runs NNE along the main ridge.
Model: `BRAMER_HOUSE` in `blender/bramer_house.blend`, built by `src/massing.py` and `src/facades.py`. It has 23 mesh
objects, 3,614 tris, 8 materials and 0 signs.

Evidence used:
- `hero.mjs verify bramer_house --accept-iou …` and `hero.mjs stats bramer_house`, re-run. Both are identical to the
  facade pass.
- `rv_audit.py` (above), the builder's `audit.json`, and my own count of the raw points inside way/544174395.
- WORKBENCH renders in `renders/review/` (REF hidden except the terrain):
  - `top`; 8 obliques `obl000` … `obl315` (45 m out, 45 m up, numbered by the world heading the camera looks toward);
  - eye level: `w_far`, `w_close`, `sw`, `s`, `se`, `court_e`, `e_door`, `ne`, `n`, `nw`;
  - `sv_h80`, `sv_h76`: from the Morewood Pl pano position (local 344.4, 103.7, eye 19.8);
  - close-ups from above: `chim_s`, `chim_e`, `dormers`, `s_gable`.
- Google Maps, Dec 2026, viewed only; nothing was saved or traced.
  - Top-down satellite and 3D obliques at headings 90 and 270: the house is under a closed canopy. Only fragments of a
    grey slate roof show between crowns; the 3D mesh is tree canopy. Nothing about the massing can be judged from it
    beyond "slate gable roof under trees", which the model matches.
  - Street View, Morewood Pl, Nov 2017 (heading 76, fov 35, zoomed) and Nov 2020 (heading 70). The 2017 pano is the
    only usable view: the SSW gable, S chimney, W slope with vent, and sunroom.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Raw-point roof check (`audit.json`): 294 pure-roof cells, median \|r\| 0.084 m, p95 0.377, bias −0.031, 0 cells with the model over the points. Ridge 33.65 vs ridge points p95 33.64; chimney caps 34.95 / 34.85 vs cap points p50 34.89 / 34.81. Plan sits on the OSM outline and the lidar ridge line (u 304.5–304.8). `cells_model_only_beyond_1m` 0. The DSM residual compares 1 cell only (0.139), because the DSM over the roof is canopy; the raw-point check replaces it. |
| Massing | 4 | Main 1.5-storey gable block (~44° slopes), low sunroom on the SSW end, cross wing on the ESE side with its own gable, wall dormer A, shed dormer B, two stacks: all from RANSAC roof planes. Google 3D shows nothing but canopy, so the massing rests on lidar alone. Unresolved: the planar 21° patch 4–5 m over the court at world (390, 107) and the N end beyond v 256.5 (canopy). |
| SSW gable + sunroom (Street View) | 3 | Matches the 2017 pano well: dark brown squared rubble with light mortar, stack flush with the gable face rising ~1.3 m over the ridge with a corbelled cap and a single clay pot, wide green bargeboards, grey slate, hooded vent on the W slope, sunroom with a low roof, a deep green fascia, gutter and SW downspout, pale multi-light frames. Loses two points for the recessed triangles in the upper gable either side of the stack (defect 2): in the pano the stone runs flat right up to the verge. The real E bargeboard also shows small bracket blocks (defect 7). |
| W elevation | 4 | Stone wall ~4.8 m to the eave with 4 ground-floor casements; the pano only glimpses pale frames between shrubs, so the rhythm is assumed. Fascia, gutter and downspouts read right. |
| E (court) elevation | 3 | Entirely assumed (no Street View in the court). The layout (wall dormer A, shed dormer B ribbon, entrance between dormer A and the wing) is plausible for the roof shapes the lidar shows. Loses a point for the stone wedges either side of dormer A (defect 3), which read as a stone apron painted across the slate. |
| N gable + wing | 3 | Never seen. The N gable profile sits 0.06 m under the verge along its full length (probed), the wing gable likewise; window placement is a fair guess. |
| Roofs | 4 | Slate with verge slabs, green bargeboards, fascias and box gutters, dormers, two stacks with caps, clay pot, vent pipe. The 0.25 m ray grid over the roof finds no holes (first hits: slate 2,555, membrane 818, green trim 122, cast stone 71, stone 17). Both chimney caps z-fight with the massing top (defect 4). |
| Ground contact | 5 | Every wall skin is buried 0.6–1.3 m (base 23.80 against DEM 24.4–25.2). No glass or door face starts below grade. Door threshold 24.95 over DEM 24.71 at the step (a 0.24 m step with a cast-stone block). Downspouts end 0.13 m under grade. Ground-floor sills 25.75 sit 0.5–1.4 m above the DEM all round. |
| Model quality (web) | 4 | 3,614 / 60k tris. Glass naming ok (`MAT_GlassDark`, the only unculled material); all opaque materials back-face culled. SHADOW 132 / 3,000, COLLIDER 2,075 / 16,000. All 11 massing volumes closed (0 non-manifold edges, positive volume). 0 inward-facing wall faces ≥ 1 m². Every mesh has a UV layer. `F_Trim_detail` has `cm_collide = 0`. 8 materials = the pack's 8-mesh cap. Coplanar overlaps that can show: defects 4 and 5; the rest are internal (massing faces behind skins). |

## Lidar metrics

`hero.mjs verify bramer_house --accept-iou …`, re-run 2026-12-09, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.139 m (1 cell) | ≤ 0.15 ✔ (but see below) |
| roof_residual_p95_abs | 0.139 m | ≤ 1.0 ✔ |
| iou_lidar (raw) | 0.3759 | |
| iou_lidar_tolerant | **0.5119** | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.8546 | |
| cells lidar-only > 1 m | 287 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 35.15 / 48.45 | dsm max is canopy |

The DSM roof check compares only 1 cell because the DSM over the roof is tree canopy (crowns to z 51). The builder's
raw-point check (`src/audit.py`) is the real roof test: 294 pure-roof 0.5 m cells, median |r| 0.084 m, p95 0.377 m,
0 cells with the model over the points. I accept it.

Lidar-only classification (`audit.json`): 240 multi-return canopy cells (z spread ≥ 2 m), 45 single-return / solid
cells (crown tops floating over the roof, clipped shrubs on the W slope, cars in the court, the court patch), 2 DSM-only.
None is unmodelled Bramer structure except possibly the court patch (defect 6). **The IoU waiver is fair.** A reason
for the export lane:
"House under a closed tree canopy (crowns to z 51 over a 33.65 ridge): 287 lidar-only cells = 240 multi-return canopy,
45 single-return crown tops / W-slope shrubs / court cars / 3-cell court patch, 2 DSM-only; raw-point roof check 294
pure-roof cells, median |r| 0.084 m, 0 model-over-points cells; 0 model-only cells".

**way/544174395** (98 m², E of the wing): I agree with NOTES.md that it is not a building. Of its 101 one-metre
cells, 29 have returns only 1.4–3.5 m above the DEM with 11–21 m of vertical spread above them (understorey under
crowns); a roof would block those low returns. Only 3–4 cells at its W edge (392–393, 106–107) are planar at 3.4–3.5 m:
that is the court patch (defect 6), not a 98 m² building. Do not include it in the hero. But see defect 1.

## Prioritized defects

### HIGH

**1. Phantom procedural box way/544174395 will stand 2.5 m from the wing gable, 23 m tall.**
- **Where:** `public/data/buildings.json` already carries way/544174395 as an `outline` part, bottom 24.49, top
  **48.24** (height 23.45 m from the canopy lidar max), footprint world (391–403, 102–118), i.e. in the parking court
  right off the wing's ESE gable (u 314.1, world (387–389, 108–113)).
- **Evidence:** the lidar count above, NOTES.md ("no structure there", only crowns in the top-down and 270/300
  obliques), and Google top-down (canopy and paved court). Once the hero replaces the procedural Bramer, this flat-roofed
  box is three times the cottage's height and blocks the court elevation (`court_e`, `e_door`, `ne` views).
- **Fix:** not a Bramer model change. It is not part of Bramer House, so per the task note it must not go in this
  manifest's `hideProcedural`; flag it to the integrate step to drop it in `data/overrides.json` with the evidence
  ("not a building: 1,141 points, 29 cells with returns 1.4–3.5 m above DEM under 11–21 m crowns, no planar roof"). If
  the orchestrator prefers a lane-local fix, `hero.mjs manifest bramer_house --hide way/544174395` with that note is the
  fallback. Do not integrate Bramer without one of the two.

### MEDIUM

**2. S gable: two recessed triangles under the verge either side of the chimney.**
- **Where:** `F_S_gable_skin` (`BRAMER_HOUSE_FACADE_S`), face v 242.08. The W piece's top runs from (u 300.18, z 29.36)
  to (303.71, **31.40**) and the E piece's from (305.49, **31.40**) to (309.32, 29.36). The verge underside is 32.57 at
  u 303.71 and 32.88 at u 305.49. Between the skin top and the verge, `M_Main_Roof`'s gable face (v 242.20, 0.12 m
  behind) shows: ~2.1 m² on the W side, ~2.9 m² on the E side. Renders `s.png`, `s_gable.png`, `sw.png`, `sv_h76.png`
  (a visible diagonal crease from the stack foot down to each eave). This is the one face the public sees from
  Morewood Pl, and the 2017 pano shows flat stone right up to the bargeboards.
- **Cause:** `top_s()` treats `CHS[0] - 1e-6 <= u <= CHS[1] + 1e-6` as "in the chimney", and `skin()` samples the
  segment end at `b - 1e-7`. The 1e-6 slack is larger than 1e-7, so the end of the outer segment at the chimney edge
  returns `Z_CH_S0` (31.40) instead of `roof_main(u) - 0.06`, and the outer segment is interpolated eave → 31.40.
- **Fix:** in `facades.py` `top_s()`, use a strict test `CHS[0] < u < CHS[1]` (no 1e-6 slack). Re-run and probe:
  `probe.py -- F_S_gable_skin 299 310 241.9 242.3 27 40` should show the outer pieces' tops at about 32.51 (u 303.71) and
  32.82 (u 305.49).

**3. E wall: stone wedges on the slate either side of wall dormer A.**
- **Where:** `F_E_skin` (`BRAMER_HOUSE_FACADE_E`), face u 309.32. Its top rises from 29.30 at v 243.75 to **30.57** at
  v 244.33 (S wedge, 0.58 m wide) and falls from 30.57 at v 246.77 to 29.30 at v 248.45 (N wedge, 1.68 m wide). The
  slate at the wall line is only ~29.42, so the wedges stand up to 1.1 m in front of the roof slope. Renders
  `court_e.png`, `e_door.png`, `dormers.png`, `obl270.png`: a stone trapezoid much wider than the dormer, spreading down
  to the eave.
- **Cause:** the same tolerance bug in `top_e()` (`DA0 - 1e-6 <= v <= DA1 + 1e-6`): the neighbouring segments get the
  dormer height at their ends. The vertical returns at DA0 / DA1 are already there, so the intended shape (dormer face
  with vertical sides down to the eave) appears as soon as the wedges go.
- **Fix:** strict test `DA0 < v < DA1` in `top_e()`. Probe `probe2.py -- 306 310 242.5 248.5 29.3 31 Fieldstone`: no
  `F_E_skin` vertex above 29.30 outside v 244.33–246.77.

### LOW

**4. Both chimney caps z-fight with the massing tops.**
- **Where:** `M_Chimney_S` top 34.95 is coplanar with the `F_Trim_detail` cast-stone cap top (u 303.68–305.52,
  v 242.05–243.42, z 34.95; overlap 1.96 m²). `M_Chimney_E` top 34.85 likewise with its cap (2.21 m²). Visible as brown
  streaks across the pale caps in `chim_s.png` and `chim_e.png`, i.e. from any aerial or web-swing view.
- **Fix:** in `massing.py`, stop each chimney massing at the cap underside (S 34.77, E its cap bottom) or 0.05 under the
  cap top; or raise the cap tops 0.02. Keep the lidar check (cap points p50 34.89 / 34.81) within a few cm.

**5. Door threshold z-fight.**
- **Where:** the cast-stone step top (z 24.95) overlaps the door reveal floor of `F_E_skin` (u 309.20–309.32,
  v 248.45–249.45, z 24.95, +Z), 0.12 m².
- **Fix:** start the step at u 309.32 (the skin face) or set its top to 24.97.

**6. The court patch is still unexplained.**
- **Where:** world ~(390–393, 106–107), u 314.9–320, v 249.4–252.3: 3–4 planar cells at z 28.3–29.3 (3.4–3.5 m over the
  court), 21° falling NNE, at the W edge of way/544174395, right off the wing gable.
- **Fix:** no change required. It could be an entry canopy or carport roof off the wing gable, which would also suggest
  the entrance is there rather than in the main E wall. Record it in the manifest note with the entrance assumption.

**7. Bargeboard bracket blocks missing.**
- **Where:** S gable E rake (`F_Trim_detail` green bargeboards). The 2017 pano shows small blocks / lookouts under the
  wide green board.
- **Fix:** optional: 3–4 small `MAT_CorniceGreen` blocks under each S-gable rake board (`cm_collide = 0`). Do not add a
  material.

**8. Assumed elevations.**
- Every opening on the E, N and wing elevations, the W window rhythm, the sunroom S ribbon and E window, and the
  entrance position are assumptions; the S gable's W half is unseen. Dormer B's face may be shingle or board rather than
  stone. The flat eave soffit takes the prism's slate material.
- **Fix:** no change; say so in the manifest `note`.

**9. No sign; materials at the pack cap.** No lettering is visible anywhere. Any addition must reuse one of the
8 materials (`model-pack.mjs` limit).

**10. Site items (not this hero):** the closed canopy over the roof (real crowns overhang the roof; expect many
`tree_hero_clash` hits: shrink `r` or acknowledge with `"heroClash"` rather than deleting real trees), the clipped
shrubs on the W slope, the stone retaining walls along Morewood Pl, the court paving and parked cars.

## Notes for the export lane

- **Fix order:** defects 2 and 3 (one-line changes in `top_s()` / `top_e()` in `facades.py`), then 4 (massing.py) and
  5; 7 optional.
  - Re-run `facades.py` (it re-execs the massing), then `verify --accept-iou "<reason above>"`, `stats`, `export`,
    `pack`.
  - Re-run `renders/review/rv_audit.py`: no new COPLANAR lines beyond the internal massing ones; ROOF_HOLES 0.
  - Re-render `s`, `s_gable`, `court_e`, `chim_s`, `chim_e` with
    `multi.py <outdir> s s_gable court_e chim_s chim_e` inside the render lock.
- **Defect 1** goes to the integrate step (or `--hide way/544174395` with a note if the orchestrator says so). Do not
  integrate without it.
- **Budgets:** plenty of room (3.6k / 60k tris, collider 2.1k / 16k). Do not add a 9th material.
- **Manifest `sources`:** the two CMU PDFs in NOTES.md.

## Fixes after review

The fixes are scripted in `src/facades.py`; the previous version is kept as `src/facades_preexport.py.bak`. Re-run facades.py, then `hero.mjs verify`.

- **S gable recessed triangles (medium): fixed.** `top_s()` now uses the strict test `CHS[0] < u < CHS[1]`. Probe: the
  outer gable-skin pieces now rise from the eave 29.36 to 32.61 at u 303.71 and 32.92 at u 305.49. Those tops are 0.06 m under
  the roof plane, inside the 0.10 m verge slab, so the stone runs flush up to the bargeboards. The chimney piece still
  stops at 31.40, under the stack skin. Render: `renders/review/fix_s_gable.png`.
- **Stone wedges beside dormer A (medium): fixed.** `top_e()` now uses the strict test `DA0 < v < DA1`. Probe2: no F_E_skin vertex is
  above 29.30 outside v 244.33-246.77. Render: `renders/review/fix_court_e.png`.
- **Chimney cap z-fight (low): fixed.** Both cast caps (and the S clay pot) now sit 0.02 m over the massing tops (S 34.97,
  E 34.87), within 0.08 m of the lidar cap p50. The massing, and so the shadow, collider and verify, is unchanged.
- **Door threshold z-fight (low): fixed.** The cast step now starts at the skin face (w = OFF), so the door reveal floor is the
  only face at 24.95 inside the opening.
- **S-gable bargeboard brackets (low): added.** There are 3 MAT_CorniceGreen blocks under each S rake board at 25/55/85 % of the
  span, in TRIM_DETAIL (no collide). There is still no 9th material.
- **way/544174395 (high, integration):** not a Bramer model change and **not** in `hideProcedural`, because it is not part of Bramer
  House. The manifest note records the evidence. The integrate step must hide it in `data/overrides.json`, otherwise the
  23 m procedural box stays 2.5 m from the wing gable.
- **The court patch, the assumed openings and entrance, signage, and trees (low):** no model change. They are recorded in the manifest note.

Re-run: `hero.mjs verify` gives ok, `iou_lidar_tolerant` 0.5119 (waived: closed canopy), roof median |r| 0.139 (1 DSM cell),
`cells_model_only_beyond_1m` 0. `hero.mjs stats` gives ok: 3,686 tris (+72, the brackets), 8 materials, SHADOW 132, COLLIDER 2,051, not collapsed.
Pack: ok, 127.1 kB, 8 meshes / 8 primitives, glass id 2 prims (0 open / 2,190 punched).
