# McGill House: independent fidelity review

Reviewer pass 3, 2026-12-03. I did not build this model. I only reviewed it and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. The scripts are in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan and lidar-only classification. It is
  Boss House's review audit with the slug changed. Output is in `audit.txt` and `lidar_only.json`.
- `multi.py`: WORKBENCH renders, using Boss's review cameras mirrored about the courtyard.
- `lidar_fit.py`: raw points against the roof planes, eaves and wall faces.
- `eside.py`: the lowest raw returns beside the E and W walls, binned by v and u (defect 3).
- `door_probe.py`: the faces around the W courtyard door.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `mcgill_house`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are in grid G from NOTES.md (+29.4°):
`u = x cos + y sin` runs across the bar (larger u = ENE, the chimney / plaza side), and `v = −x sin + y cos` runs along
it (larger v = NNW, Margaret Morrison St). The model is `MCGILL_HOUSE` in `blender/mcgill_house.blend`, built by
`src/massing.py` and `src/facades.py`. It has 16 mesh objects, 3,975 tris, 8 materials and no signs.

Evidence used:
- `hero.mjs verify mcgill_house --accept-iou "<NOTES reason>"` and `hero.mjs stats mcgill_house`, re-run. Both match
  the facade pass exactly.
- `audit.py` (`audit.txt`):
  - the bounds of all 16 objects in grid G, with each object's bottom against the DEM;
  - massing closure: 7 volumes, 0 non-manifold edges, all with positive volume;
  - buried glass: no vertical `*Glass*` face sits more than 0.15 m below the DEM measured 0.6 m outside it, so the
    BURIED list is empty;
  - a coplanar scan across objects;
  - a re-run of verify's masks that sorts every lidar-only cell.
- Raw lidar (`src/_pts.npy`) against the model, using `lidar_fit.py` and `eside.py`. Note that `ref.json` keeps only
  returns more than 1.5 m above bare earth, so the lowest return in a cell is never ground.
- WORKBENCH renders in `renders/review/`, with REF hidden except the terrain:
  - `top`;
  - 8 obliques, `obl000` to `obl315`, 70 m out and 70 m up, each named by the world heading the camera looks toward;
  - eye level: `n_street`, `n_close`, `ne`, `e_mid`, `e_plaza`, `se`, `s_gap`, `sw`, `w_court`, `w_door` and `nw`.
  - The long thin straight streak across the terrain in `obl090`, `obl135` and `obl180` is a WORKBENCH stencil-shadow
    artifact from the open skin meshes. It is not geometry: no object reaches above z 36.75, and `REF_terrain` has no
    face spanning more than 8 m in z.
- Google Maps, Dec 2026, viewed only. Nothing was saved or traced.
  - Satellite top-down, about 70 m view height.
  - 3D oblique from the ENE (camera about 50 m out and 40 m up, heading 240). It shows the E slope, the chimney's two
    stacks, the white box by the S stack and, at the foot of the E face, trees, a paved plaza with steps and the round
    pavilion. The lower E face is hidden by trees.
  - Two closer 3D attempts from the ENE and SSE. The 3D mesh is too coarse at that range to read windows, so I used
    neither.
  - Street View, Nov 2024, pano `ibC0…` at (≈548, −334), headings 165 and 205, in front of Delta Tau Delta House. It
    shows the N gable from the NE above DTD's roof.
  - Street View, Nov 2024, pano `i5jQ…` at (≈521.6, −342.6) at the foot of the Boss/McGill stair, headings 135 and
    150. It shows the N gable and the W (courtyard) face, with Boss's E face opposite.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | **Roof:** raw points sit +0.020 m (W slope, 4,013 pts, p5–p95 −0.06…+0.12) and +0.016 m (E slope, 3,863 pts, p5–p95 −0.06…+0.12) above the model planes, steady along the bar (+0.013…+0.023 per 5 m strip). Ridge 36.72 vs raw p50 36.61 / p95 36.69 / max 36.75; the ridge cap tops out at 36.75. **Walls:** wall-face returns p50 W 294.22 / E 305.45 / N −570.03 / S −604.25 against massing faces 294.25 / 305.45 / −570.03 / −604.25. The skins sit 0.12–0.15 m proud, inside the p10–p90 scatter. Chimney-breast returns p50 u 305.95 vs the modelled 305.90. The tolerant IoU of 0.639 misses the gate, but every lidar-only cell is a tree, a neighbour or site structure (see Lidar metrics). |
| Massing | 5 | One gable-roofed bar (26.8° slopes, 0.8–0.95 m overhangs), the E chimney breast in a notched eave, a brick saddle and two stacks. The top-down and the heading-240 3D view show the same: one broad dark gable with no dormers, the chimney mid-length on the E eave with a gap between the stacks, and the white box by the S stack, about a metre E of the ridge. |
| N gable (street) | 5 | Both panos match. There are 3 window columns round the ridge line with blank brick outboard, 3 brick rows plus the row under the vent, and the round-headed louvred vent under the apex. The rubble stone storey has 3 windows on the same columns. The **window AC box is in the E column, middle brick row**, as modelled. The real stone is warm brown-grey rubble, darker than `MAT_Fieldstone` (defect 6). The patterned brick panels high on the gable are not modelled (defect 8). |
| W face (courtyard) | 4 | The stair pano (heading 150) shows regular rows on the W face and a **round-headed window with a light stone surround about mid-length**, matching the modelled stair-hall arch. Boss's E face opposite has the same feature. The face also carries **window AC units under several windows**, but only the gable unit is modelled (defect 4). The stone-storey windows at the N end are unresolved (defect 2). |
| E face (chimney) | 3 | No eye-level view exists: DTD hides it from the street, and Street View snaps back to Margaret Morrison St. The 3D view confirms the breast and the notched eave, and shows trees along the wall foot. The column rhythm is Boss's W face mirrored, which is plausible but unconfirmed. Lidar puts a flat surface at 27.2–28.0 against the wall S of the breast (defect 3). |
| S gable | 3 | It is not visible anywhere: the Hamerschlag/Commons terrace is 3.5–6 m south, and there is no Street View. The upper rows plus the vent, the twin of the N gable, are a fair guess. |
| Roofs | 5 | Dark grey shingle, a light ridge cap, white gutters (the E one broken at the chimney notch), downspouts with offsets, cast-stone stack caps, and the white box placed as in Google 3D. |
| Ground contact | 4 | BURIED is empty. Every skin is buried 0.4–5.9 m; the W door step sits on the DEM (step 22.54–22.94, DEM 22.8). There is a small coplanar z-fight on the door threshold (defect 5), and the E-face foot S of the breast is in doubt (defect 3). |
| Model quality (web) | 4 | 3,975 / 60k tris. Glass naming is ok (`MAT_GlassDark`, double-sided, the only glass); opaque materials are back-face culled. SHADOW 102 / 3,000, COLLIDER 2,651 / 16,000. The massing is closed and every detail object has `cm_collide = 0`. The 8 materials are exactly the pack's 8-mesh cap. There is no `SIGN_`. Only same-material coplanar overlaps remain, apart from defect 5. The Boss export-lane fixes (the door slot and the buried S-gable junk) are already in this `facades.py`: `door_probe.py` finds no reveal faces inside the door at 23.92 / 24.08, and the S gable skin starts at 24.08. |

## Lidar metrics

`hero.mjs verify mcgill_house`, re-run 2026-12-03 with the NOTES waiver. The results are unchanged from the facade pass.

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.177 m | ≤ 0.15 ✘ (explained below) |
| roof_residual_p95_abs | 0.323 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.175 m | |
| iou_lidar (raw) | 0.5191 | |
| iou_lidar_tolerant | **0.639** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.9305 | |
| cells lidar-only > 1 m | 331 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 36.75 / 39.68 (tree) | |

**The 0.177 roof median is the DSM's max-of-cell bias, not a geometry error.** My own raw-point check (`lidar_fit.py`)
puts the points +0.016 to +0.020 m above the model planes, which confirms the explanation in NOTES.md
(`src/dsmcheck.py`). Do not lift the roof.

My classification of the 331 lidar-only cells (`audit.py`). All of them are in the 6 m ring; none is inside the OSM outline.

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 200 | tree crowns: the courtyard W of the wall, SE of the building, off the N gable |
| neighbour (OSM outline) | 45 | 40 Delta Tau Delta House, 5 Hamerschlag House |
| solid > 4 m | 56 | 25 are the **Hamerschlag/Commons terrace** 3.5–6 m south of the S gable (v −607.8…−610.2, z 29.5–31, 4.3–5.7 m over the DEM), the same terrace Boss's review found. 11 are **crowns off the N gable** (v −565…−568, z 23.8–29.3; Street View shows the street trees there). 9 are the **raised plaza / pavilion** E of the chimney (u 307.6–312, v −587.6…−599, z 27.9–28.5). 6 are DTD roof-edge cells (u 308.7–312.4, z 30–31.4). 5 are courtyard crown or shed cells (u 287.5–291.2). |
| low (< 4 m) | 23 | 16 plaza cells E of the chimney (z 25.8–28.8), the courtyard shed / S terrace edge, and crown edges |
| DSM only | 7 | interpolation under crowns |

None of these cells is McGill structure. **The waiver reason in NOTES.md is fair.** A reason that matches this
classification, for the export lane:
"331 lidar-only cells, none McGill structure (renders/review/audit.py): 200 multi-return tree crowns (courtyard W, SE,
off the N gable); 40 Delta Tau Delta House + 5 Hamerschlag House (in their OSM outlines); 25 the Hamerschlag/Commons
terrace 3.5-6 m S of the S gable; 11 solid crown cells off the N gable; 9 + 16 the raised plaza/pavilion E of the
chimney; 6 DTD roof-edge, 5 courtyard crown/shed, 7 low edge and 7 DSM-only cells; 0 model-only cells".

## Prioritized defects

There are no HIGH defects. Nothing is mis-scaled, floating or buried; the massing matches lidar and Google 3D; and
the budgets pass.

### MEDIUM

None.

### LOW

**1. The E and S faces are assumed from Boss mirrored (record it; no change).**
- **Where:** `F_Wall_E_*` (`MCGILL_HOUSE_FACADE_E`, `MCGILL_HOUSE_TRIM_DETAIL`) and `F_Gable_S_*`.
- **Evidence:** no eye-level view of either exists. Google 3D confirms only the breast, the notch and the stacks.
- **Fix:** none. Say so in the manifest `note`.

**2. No ground-row windows on the W face's exposed stone storey at the N end.**
- **Where:** `F_Wall_W_skin`, stone storey z grade…24.0, v −570…−578 (u 294.13). Renders `nw.png` and `w_court.png`
  show 1.5–2.4 m of blank stone.
- **Evidence:**
  - The rule `ROW_G[0] > grade + 0.3` drops the first W column (v −573.675, DEM ≈ 21.6–22.0 against a 21.55
    threshold).
  - Boss's review reported stone-storey windows on McGill's W face in its NW pano.
  - In the stair pano (heading 135–150) the foot of the W face is behind the rubble garden wall and the shrubs, so I
    could neither confirm nor rule them out. The N gable's stone storey does have 3 windows.
- **Fix:** only if a view confirms them: add `ROW_G` windows at v −573.675 and −575.775 with the sill at
  `max(ROW_G[0], grade + 0.15)`. Re-run `audit.py`; BURIED must stay empty. Otherwise leave the face as it is and note it.

**3. A flat surface at z 27.2–28.0 touches the E wall S of the breast, above the one First-floor window there.**
- **Where:** E face, v −595…−589, at u 305.5–306.5 (within 0.05–1.0 m of the 305.57 skin face). The window is the
  First-floor E column at v −590.425, z 25.00–26.75 (`F_Wall_E_skin` / `F_Wall_E_detail`). Renders `e_mid.png` and
  `se.png`.
- **Evidence:**
  - `eside.py`: the lowest returns in the 0.5 m bins next to the wall are 27.2–28.0 at v −595…−589, against a DEM of
    23.9–24.7. Returns in that band also continue E to u 311, the flat cells NOTES.md calls the raised plaza.
  - In front of the breast (v −589…−585) the lowest returns drop to 24.6–25.1.
  - Google 3D (heading 240) shows trees along this stretch of wall, with the paved plaza, steps and round pavilion
    beyond. So this is either a terrace deck reaching the wall or a dense low crown. I could not tell which.
  - If it is a terrace, the v −590.425 First-floor window and the brick below z ≈ 27.8 are hidden in reality.
- **Fix:** leave the facade until a view resolves it. If a terrace is confirmed, drop the First-row window at
  v −590.425, and tell the landscape area to build the terrace (z ≈ 27.8, u 305.6–311, v −596…−589) against the wall.
  Flag it for `landscape-area` either way.

**4. Only one window AC unit; Street View shows many.**
- **Where:** `F_Wall_W_detail` (W face) and the gables. The only unit today is in `F_Gable_N_detail` (E column, ROW_2).
- **Evidence:** the stair pano (heading 150) shows white window AC boxes under at least 4 windows of the visible W-face
  bays, and many on Boss's E face opposite. CMU Housing lists window AC.
- **Fix:** optional. Reuse `ac_unit()` (`MAT_WhiteMetal`, `cm_collide = 0`) on 4–6 W-face windows in ROW_1 and ROW_2
  N of the stair hall (v −573.675…−583.975). That adds about 60 tris and no new material.

**5. Coplanar threshold z-fight at the W courtyard door.**
- **Where:** `F_Wall_W_skin`. The `MAT_CastStone` step top (u 293.68–294.25, v −588.20…−586.20, z 22.94) and the
  `MAT_Fieldstone` door-hole bottom reveal (u 294.10–294.22, v −587.95…−586.45, z 22.94) overlap over
  0.12 × 1.5 m. Found by `audit.txt` (COPLANAR … `MAT_CastStone` vs `MAT_Fieldstone`) and `door_probe.py`.
- **Fix:** in `facades.py`, either drop the reveal face at the bottom of a door hole that sits on a step, or set the
  step top 1 cm below the door sill (22.93). Then re-run `door_probe.py`.

**6. The stone storey reads smooth light grey; the real one is warm brown-grey rubble.**
- **Where:** `MAT_Fieldstone`, (0.47, 0.45, 0.42). Both panos show it.
- **Fix:** none required. The material is shared by name and colour with Boss and Henderson, so retune all of them
  together or not at all (the same as Boss defect 5).

**7. Same-material coplanar overlaps (no visible flicker expected).**
- `M_Chimney_Saddle` (35.30) overlaps both stacks (from 35.25) on their v faces, and shares the v −589.30 face with
  `M_Chimney_Breast`.
- A `F_Wall_W_detail` downspout meets the `F_Roof_detail` downspout offset at the SW corner (u 294.08, v −603.75,
  z 29.23, `MAT_MullionDark`).
- The `F_Gable_N_detail` water table meets the W/E water tables at z 24.08.
- **Fix:** none needed. Boss kept the same overlaps for the same reason.

**8. Gable brick decoration is not modelled.**
- **Where:** `F_Gable_N_*`, beside and above the vent (z ≈ 33–35.5).
- **Evidence:** both panos show recessed or patterned brick panels high on the N gable. They read only as texture.
- **Fix:** none, or 2–4 shallow `MAT_BrickRed` panels 0.03 m proud (`cm_collide = 0`) if tris allow.

**9. No sign.**
- No lettering on the building was readable. The red wayfinding post at the stair is landscape.
- **Fix:** add `SIGN_1` only if the export lane finds a name plaque (≤ 48 tris, `cm_collide = 0`, existing material:
  8 materials are already the pack's 8-mesh cap).

**10. Site items (landscape, not this hero):**
- the Boss/McGill stair with its rails and the rubble garden walls and piers along Margaret Morrison St;
- the crowns off the N gable;
- the courtyard trees and shed;
- the E plaza, its steps and the round pavilion (see defect 3);
- the Hamerschlag/Commons terrace south of the S gable;
- `tree_hero_clash.py --hero mcgill_house --fix` at integration (from the task notes).

## Notes for the export lane

- **Verify gate:** use `hero.mjs verify mcgill_house --accept-iou "<reason>"` with the NOTES reason or the one above.
  The 0.177 roof median is the DSM max-of-cell bias, so leave the roof on the points.
- **Fix order:** there is nothing required. Defect 5 is a 1-line fix worth making; 4 is optional; 2 and 3 only if
  views turn up. All of them are in `src/facades.py`.
  - Re-run `facades.py` (it re-execs the massing), then `verify --accept-iou …`, `stats`, `export` and `pack`.
  - Re-run `renders/review/audit.py`: BURIED must stay empty.
  - Re-run `renders/review/door_probe.py`.
- **Budgets:** there is plenty of room (4.0k / 60k tris, collider 2.7k / 16k). Do not add a 9th material.
- **Manifest:**
  - `hideProcedural` []: Boss (way/27591450) is a separate building 15 m west.
  - `lighting.floorHeight` 3.2, as on Boss.
  - Viewpoints:
    - the N gable from Margaret Morrison St, about (540.5, −332.7), heading 160, pitch 12;
    - the stair foot, about (522.0, −342.7), heading 135, pitch 10 (the N gable and the W face);
    - the courtyard W face, about (535.0, −372.0), heading 60, pitch 12.
  - `sources`: the published links in NOTES.md.
  - `note`: the E and S faces follow Boss mirrored (defect 1).
- **Integrate (task notes):** after integration, run
  `uv run --project pipeline python pipeline/tree_hero_clash.py --hero mcgill_house --fix`. Then run
  `uv run python build_landscape.py` in `pipeline/`, re-check to 0 unresolved clashes, and commit the tree fix with
  `public/data/trees.json`.

## Fixes after review (export lane, 2026-12-03)

All in `src/facades.py`. Re-run it (it re-execs the massing), then `hero.mjs verify --accept-iou`, `stats`, `export`, `pack`.

- **Defect 5 (door threshold z-fight): fixed.** `door()` now flags its hole `"stepped"`, and `skin()` emits no bottom
  reveal for a stepped hole, so the cast-stone step top is the only face at the threshold. `door_probe.py` no longer
  lists a `MAT_Fieldstone` face at z 22.94. The `audit.py` COPLANAR `MAT_CastStone` vs `MAT_Fieldstone` entry is gone
  (`renders/review/audit_after_fix.txt`). The other COPLANAR entries are the same-material ones of defect 7, unchanged.
  There are no BURIED lines and the massing is still 7 closed volumes.
- **Defect 4 (window AC units): done.** 5 `ac_unit()` boxes on the W face N of the stair hall, alternating rows:
  ROW_1 at v -583.975, -579.275 and -573.675, ROW_2 at v -581.075 and -575.775. They use `MAT_WhiteMetal` in
  `F_Wall_W_detail` (`cm_collide = 0`). That is +160 tris and no new material. Check renders: `renders/export/nw.png`,
  `w_court.png` and `w_door.png`.
- **Not changed:** defects 1, 6, 7, 9 and 10 need no model change. Defects 2 and 3 wait for a view, and defect 8 stays
  out because its position and pattern are uncertain. All of these are recorded in the manifest `note`.
- **Verify** (same waiver as above): `iou_lidar_tolerant` 0.639, roof median 0.177, p95 0.323, 0 model-only cells.
  The gate passes with the IoU waiver. `targets_missed` lists IoU and roof median, both explained above.
- **Stats:** 4,133 tris (was 3,975), 8 materials, glass naming ok, shadow 102 tris, collider 2,793 tris (not collapsed).
- **Pack:** `public/models/mcgill_house.glb` is 142.8 kB, with 8 meshes / 8 primitives, 4,133 tris and 8 materials.
  `--glass-id` found 161 punched glass tris. `hero/pack.json` has `ok: true`.
- **Manifest:** `data/heroes/mcgill_house.json`, `hideProcedural` [], `lighting.floorHeight` 3.2, with 3 viewpoints,
  2 sources and a note.
