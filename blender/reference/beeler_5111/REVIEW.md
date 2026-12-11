# 5111 Beeler Street: independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model, and I changed nothing in it. The .blend was never saved: every
probe and render ran from scripts in Blender `-b` with no `save_mainfile`. Scripts, all in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan and lidar-only classification. It is
  adapted from the beeler_5126 review and handles empty material slots. Output: `audit.txt`, `lidar_only.json`.
- `probe.py`: faces past the NE gable wall, and normals of the stoop, step, sign and chimney cap.
- `probe_mat.py`: material slots of the massing objects.
- `multi.py`: renders.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `beeler_5111`).

Frame: grid G from NOTES.md, origin (597.25, -79.822), rotated +30.5°. +u = NE along Beeler St, +v = NW away from the
street, so the front faces -v. Model: `BEELER_5111` in `blender/beeler_5111.blend` (28 mesh objects, 1,769 tris,
8 named materials, `SIGN_1`). It is built by `src/massing.py` and `src/facades.py` (facades re-runs massing).

Evidence used:
- `hero.mjs verify beeler_5111 --accept-iou "<the NOTES reason>"` and `hero.mjs stats beeler_5111`, both re-run. They
  are identical to the facade pass.
- Raw lidar (`ref.json`, 24,744 points) in grid G:
  - main ridge band (v -0.2..0.9) and front-half ridge band (v -2..-1), zmax per 0.5 m in u;
  - the bay ridge band (u 1.6..2.6), per 0.25 m in v;
  - chimney cap returns;
  - the SW wing eave;
  - plane fits of the front-yard and NE-drive lidar-only patches.
- WORKBENCH renders in `renders/review/`, REF hidden except the terrain:
  - `top`;
  - 8 obliques, `obl000`–`obl315`;
  - the three facade-pass Street View spots, `svA` / `svB` / `svC`;
  - `door`, `garage`, `ne_drive`, `ne_side`, `sw_side`, `rear`, `rear_sw`.
- Google Street View, Nov 2024 (viewed only; nothing saved or traced):
  - pano A, heading 325: bay, garage, drive;
  - pano B, heading 345: the whole front behind the evergreen;
  - pano C, heading 10: front, SW wall and chimney;
  - a pano in front of 5117/5118, heading 300: the NE side and gable, mostly hidden by trees.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | **Main ridge:** lidar zmax is 30.36–30.50 from u 0 to 4.0 (model 30.46). It falls 0.68/m SW of u 0.3 (29.93 at u -0.5..-1.0; model 29.92), which confirms the SW hip start. **NE end:** returns stop between u 4.0 and 4.5 at full ridge height (30.50 → 30.09), so it is a gable. **Front-half ridge:** ~29.05–29.09 at u -4..-2.5 (model 29.14). **Bay ridge:** 28.9–29.0 (model 29.00). **Chimney:** cap returns 31.04–31.22 over u -3.94..-3.21, v 0.36..1.49 (model box u -3.95..-3.21, v 0.35..1.50, cap 31.15). **SW wing:** eave returns reach u -6.0 (model eave -6.15). |
| Massing | 5 | The L plan (a front half 2.1 m wider to the SW), the main hip-and-gable roof, the wing's own SW hip, the front-gable bay and the exterior chimney all match the lidar and Street View (pano C: hip all round the SW part, tall straight chimney; pano A: bay gable flush with the NE corner). All 6 massing solids are closed (0 non-manifold edges, positive volume). |
| SE (front) elevation | 4 | **Matches pano A/B/C:** <br>• Bay: a white 4-section garage door in a block base, a twin window on the main floor, one upper window, salmon lap gable with red rakes, downspout and floodlight on the NE corner. <br>• SW part: front door with storm door and cream quoins; triple picture window; three upper windows, the SW one small; downspout on the SW corner. <br>• Window rhythm and heads line up. <br>**Defect:** the stoop steps are wrong (defect 2). |
| NE / SW sides | 3 | **SW:** the wing wall and chimney are right. The rear-half SW windows are typical guesses. **NE:** the gable reads as brick to the apex, as in Street View from 5117. The windows are not visible in any imagery (trees) and come from the obliques. A phantom bay eave (fascia and soffit) sticks out of the NE gable wall (defect 3). |
| NW (rear) elevation | 3 | Not seen in Street View (fenced yard). Two upper windows plus window, door, window below is a typical layout. Ground contact is fine (rear step buried 0.3 m). |
| Roofs | 3 | **Geometry:** excellent (see scale). **Materials:** broken. The main roof's 8 slope faces have no material, and its soffit and fascia faces show shingle (defect 1). In `top.png` the main roof is light default grey next to the dark bay roof. Gutters, ridge and hip caps, rakes, chimney cap and flue are present. |
| Ground contact | 4 | **Openings:** the BURIED list is empty, so no glass is below grade. **Burial:** every skin and the massing go 0.6–2.3 m below the DEM. **Garage:** the door bottom (20.33) sits on the drive (DEM 20.3–20.4). **Front door:** the sill (22.45) is on the stoop landing (22.40). **Stoop:** its NE end drops 0.56 m to grade instead of stepping down (defect 2). |
| Model quality (web) | 2 | 1,769 / 60k tris, SHADOW 124 / 3,000, COLLIDER 1,044 / 16,000. Glass is `MAT_GlassDark` (double-sided), opaque materials are back-face culled, detail objects have `cm_collide = 0`, and there are no degenerate faces. **But** `M_Body` and `M_Roof` carry an empty material slot 0 from the boolean union (defect 1). It is invisible to `hero.mjs stats` (8 named materials) and would export as a 9th, unnamed default-material primitive. |
| Signs | 4 | `SIGN_1` has `text` "5111": a 0.44 × 0.14 m, 10-tri box on the brick SW of the door at Z 23.86–24.0, where pano B shows the numerals. It needs a dark-text `data/signs.json` style at integrate (see the NOTES). |

## Lidar metrics

`hero.mjs verify beeler_5111 --accept-iou "..."` (re-run; unchanged):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.130 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.231 m | ≤ 1.0 ✔ |
| iou_lidar (raw) | 0.389 | |
| iou_lidar_tolerant | **0.545** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.829 | |
| cells lidar-only > 1 m | 96 | explained below |
| cells model-only > 1 m | 0 | 0 ✔ |
| model_max_z / dsm_max | 31.35 / 30.61 | flue top over the chimney cell max |

My own classification of the 96 lidar-only cells (`renders/review/lidar_only.json`). None is inside the OSM outline.

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 47 | tree crowns: the evergreen and maple in the front yard, trees over the NE drive and the rear |
| solid > 4 m | 20 | **Front yard:** u -8.2..-1.6, v -5.6..-9.0, Z 25.3–26.7 (4.0–5.1 m over DEM). A plane fit over these returns gives median \|r\| 0.34 m, p90 0.82, so this is not a roof (the house roof fits to 0.03). Pano A/B show the big evergreen there. **NE drive:** 3 more cells near u 2.8..7.1, v -5.3..-9.4. |
| low (< 4 m) | 21 | shrubs over the drive and the NE side (u 0..10, v -10..-1, 2.9–3.9 m over DEM). The flat patch at u 5.5–9.5 has a plane fit median 0.20 m, p90 0.63: vegetation, not a roof. Pano A shows the dense shrub mass in front of 5117 and trees between the houses. |
| inside 5117 (way/544174140) | 7 | the neighbour |
| DSM only | 1 | interpolation |

**The waiver reason in NOTES.md is fair.** The split differs a little from the facade pass because that pass assigned
"near 5117" cells by distance, not by outline. The conclusion is the same: no lidar-only cell is 5111 structure. The
roof median (0.130) is the DSM max-of-cell bias over only 5 ridge cells. The raw-return fit (median 0.042, p95 0.15)
puts the roof on the points.

## Prioritized defects

### HIGH

**1. Empty material slot 0 on `M_Body` and `M_Roof`, which shifts every roof material by one.**
- **Where:** `BEELER_5111_MASSING`, in `src/massing.py`.
  - `union()` builds the result with `bpy.data.meshes.new_from_object()`, and the exact boolean leaves a `None`
    material slot 0. The script then *appends* its materials after it.
  - `M_Body` slots are `[None, MAT_BrickRed]`, and all 20 faces use index 0 (no material).
  - `M_Roof` slots are `[None, MAT_RoofShingle, MAT_TrimWhite, MAT_BrickRed, MAT_SidingSalmon]`, while the loop assigns
    0 = shingle, 1 = trim, 2 = brick:
    - all 8 roof slopes (e.g. u 1.07 / v -1.76 / Z 28.98, area 30.4 m², and u 1.07 / v 2.40, area 29.8 m²) have **no
      material**;
    - the 11 soffit and fascia faces render as **shingle**;
    - the 3 NE gable-triangle faces render as **white trim**.
  - `M_Bay_Roof`, the rakes and `M_Chimney` are not unions and are correct.
- **Effect:**
  - The main roof, which is the most visible surface from above, exports with the glTF default material: light grey,
    not `MAT_RoofShingle`. It is visible in `top.png` and the obliques.
  - The white soffits and fascias go dark.
  - The unnamed material is a 9th primitive, so `model-pack.mjs` will either exceed the 8-mesh budget or merge it.
  - `hero.mjs stats` does not see this: it counts named materials only.
- **Fix:** in `massing.py` `union()`, right after `target.data = me`, add `me.materials.clear()`. The later `append`
  calls then land at indices 0..3, as the face loop expects. `M_Body` gets only `MAT_BrickRed` at 0, so its faces
  are fine. Re-run `facades.py`, which re-execs the massing. Then check with `renders/review/probe_mat.py`: no
  `None` slot and no `NONEFACE` lines. `M_Roof` slopes should be `MAT_RoofShingle`, soffit and fascia
  `MAT_TrimWhite`, and the u 4.01 triangle `MAT_BrickRed`. Lidar fit and proxies are unchanged.

### MEDIUM

**2. Front stoop treads are nested the wrong way, leaving a 0.56 m drop at its NE end.**
- **Where:** `F_Stoop` (`BEELER_5111_ENTRANCE`), in `facades.py`. The landing is u -4.8..-3.3 with its top at 22.40.
  The three "treads" all start at u -3.3:

  | top (Z) | outer end (u) |
  |---|---|
  | 22.21 | -2.4 |
  | 22.02 | -2.7 |
  | 21.84 | -3.0 |

  The lower two sit entirely inside the first box. What shows is one 0.9 m long block at 22.21 that ends in a 0.56 m
  riser to grade (~21.65) at u -2.4, around world (597.2, -84.5). The iron rail (`F_Stoop_rail`) slopes down past it
  as if there were steps (`door.png`, `garage.png`).
- **Effect:** wrong at the main entrance, where players walk. The collider makes a 0.56 m ledge.
- **Fix:** reverse the outer ends so the highest tread is the shortest:

  | top (Z) | u range |
  |---|---|
  | 22.21 | -3.3..-3.0 |
  | 22.02 | -3.3..-2.7 |
  | 21.84 | -3.3..-2.4 |

  That gives risers of 0.19 / 0.19 / 0.18 and about 0.19 to grade. Keep the rail's slope on the stair nosings.
  - **Landscape note:** the red brick steps between stone walls, which climb from the drive beside the garage up to
    the front walk (pano A), are landscape, not this hero.

**3. Phantom bay eave sticking out of the NE gable wall.**
- **Where:** `M_Bay_Roof` (`BEELER_5111_MASSING`). Its NE eave is at `B_EAVE_U1` = u 4.14, with a `MAT_TrimWhite`
  fascia face at u 4.14 over v -3.84..-1.44, Z 27.25–27.50 (0.60 m²), and the soffit under it. This is 0.13 m past
  the gable wall (u 4.01) and 0.03 m past the NE skin (u 4.11). From v -3.6 back, the bay's NE slope is under the main
  front plane (main roof 28.0–29.2 there, against a bay eave at 27.5).
- **Effect:** the fascia shows as a 2.4 m white band across the brick gable under the main rake, around world
  (602.1, -80.0, 27.4). It is plain in `ne_side.png` (top left) and visible from the drive and from 5117. The real
  bay gable is flush with the NE wall and dies into the main roof (pano A).
- **Fix:** in `massing.py`, set `B_EAVE_U1` (and the `M_Rake_Bay` extent) to `GABLE_NE + 0.09` (u 4.10, just inside
  the skin), or clip the bay roof hull at u ≤ 4.10. The main rake `M_Rake_NE` (to u 4.18) already finishes the NE
  corner. Its lidar effect is nil.

### LOW

**4. Coplanar pairs (`audit.txt`).**
- **Lintel:** the `F_BayFront_detail` garage lintel (`MAT_RailSteel`) has its underside on the `F_BayFront_skin`
  opening-head reveal (`MAT_Concrete`) at Z 22.18, u ~1.0..3.3, v -3.9. It flickers seen from the drive looking up.
  Fix: drop the lintel bottom 5 mm, or start the reveal at 22.185.
- **Underground and hidden:**
  - `M_Body` / `M_Chimney` bottoms at 19.82 are underground.
  - `M_Body` / `M_Roof` / `M_Bay_Roof` at the wall-top planes are inside the skins.
  - `SIGN_1` / `F_Front_skin` are really 1 cm apart; the audit's world-coordinate plane offset reads them as
    coplanar.
  - No fix needed for these.

**5. Openings that no imagery shows.**
- **Where:** `F_NE_skin` / `F_NE_detail` (two per floor), `F_Rear_skin` / `F_Rear_detail` (two upper; window, back
  door, window below) and `F_SW_rear_skin` (one per floor beyond the chimney).
- **Evidence:** the NE wall is behind trees in every pano, and the rear is fenced. Nothing contradicts the model.
- **Fix:** none. Say so in the manifest `note` ("side and rear window layouts typical for the type").

**6. `SIGN_1` style.**
- **What:** the real numerals are dark on brick, but the runtime default text is light.
- **Fix:** at integrate, add a `data/signs.json` entry for beeler_5111 `SIGN_1`, for example
  `{"font":"sans","colour":"#1e1e1e","background":"none","effect":"raised"}`. Lanes do not edit the shared file.

**7. Site items (landscape and integration, not this hero).**
- **To landscape:**
  - the big evergreen and the red maple in the front yard (lidar 4–5 m and 4–6 m);
  - the dense shrubs along the NE drive;
  - the drive between dry-stone walls;
  - the brick steps beside the garage;
  - the beige vinyl fence on the SW and rear.
- **At integrate:** run `tree_hero_clash.py --hero beeler_5111`. The front-yard evergreen stands about 2 m off the
  front wall: shrink `r` if its crown runs into the wall; don't remove it.

## Notes for the export lane

- **Fix order:**
  1. Defect 1, in `massing.py` `union()`. This is required before export.
  2. Defect 3, in `massing.py` (bay eave/rake to u 4.10).
  3. Defect 2, in `facades.py` (stoop treads).
  4. Defect 4's lintel offset.
  Re-run `facades.py`, which re-execs the massing.
- **Checks after the fixes:**
  - `renders/review/probe_mat.py`: no `None` slots.
  - `renders/review/audit.py`: BURIED must stay empty, and the lintel line must be gone.
  - `verify --accept-iou "<NOTES reason>"`. The numbers should be unchanged: the bay-eave trim is under the main rake.
  - `stats`, `export`, `pack`.
  - In `pack.json`, confirm 8 primitives with no unnamed material.
- **Manifest:**
  - name "5111 Beeler Street", CMU-owned (`cmu: true`);
  - no `hideProcedural` for B1/B2/B3 or any neighbour;
  - sources: USGS 3DEP lidar and OSM. Google imagery is reference only.
  - viewpoints from Beeler St, near the facade-pass panos A/B.
- **Budgets** have plenty of room: 1.8k / 60k tris, collider 1.0k / 16k.

## Fixes after review

Export pass, 2026-12-11. All fixes are in the re-runnable scripts. `src/facades.py` (which re-runs `src/massing.py`) was
run once headless and saved the .blend. Pre-fix copies: `src/massing_preexport.py.bak`, `src/facades_preexport.py.bak`.

| # | Severity | Fix | Check |
|---|---|---|---|
| 1 | high | `massing.py` `union()`: `me.materials.clear()` right after `target.data = me`, so the boolean result has no empty slot 0. | `probe_mat.py`: M_Body `[MAT_BrickRed]`, M_Roof `[Shingle, Trim, Brick, Salmon]` with 8 slopes on shingle, 11 soffit/fascia faces on trim and 3 NE gable faces on brick. No NONEFACE lines. The pack has 8 meshes and 8 primitives, all named materials. |
| 2 | medium | `facades.py` stoop: tread k now spans u `L_U1 + 0.3(k-1) .. L_U1 + 0.3k` with its top at `Z_LAND - k*RISE`. That gives 22.40 → 22.21 → 22.02 → 21.84 → grade 21.65, risers about 0.19 m. The treads no longer have W faces (the higher neighbour's E face is the riser). The rail is unchanged and sits on the nosings. | `probe.py` STOOPF: tops 22.21 over u -3.3..-3.0, 22.02 over -3.0..-2.7, 21.84 over -2.7..-2.4. |
| 3 | medium | `massing.py`: `B_EAVE_U1 = GABLE_NE + 0.09` (u 4.10, inside the NE skin) instead of 4.14. M_Bay_Roof, M_Rake_Bay and the salmon gable wall all take it from there. | `probe.py` NEPROBE: no M_Bay_Roof or M_Rake_Bay face past the NE skin, so the phantom white band is gone. |
| 4 | low | Garage lintel bottom moved down 5 mm (`GAR[1] - 0.005`), off the opening-head plane at 22.18. | |
| 5 | low | Side and rear openings: no geometry change. The manifest note says they are typical for the type. | |
| 6 | low | SIGN_1 dark-numeral style: `data/signs.json` is a shared file, so it was not edited. The style is listed in the manifest note for the integrate step. | |
| 7 | low | Site items (trees, drive walls, fence): left to integrate (`tree_hero_clash.py --hero beeler_5111`, shrink `r` of the front-yard evergreen and don't remove it) and to a landscape spec. This is noted in the manifest. | |

Box UVs (1 unit = 1 m) were re-applied to all 28 meshes (`UVS 28`).

After the fixes:
- **Verify** (`hero.mjs verify --accept-iou`, same waiver reason): ok, gate_missed []. iou_lidar_tolerant 0.545, roof median 0.130 m, p95 0.231 m, model-only cells 0. targets_missed is only the waived IoU.
- **Stats:** ok. 1,763 tris, 8 materials, SHADOW 124 / 3,000, COLLIDER 1,038 / 16,000 (no collapse).
- **Pack** (`--glass-id`): ok. `public/models/beeler_5111.glb` is 75 kB, with 8 meshes / 8 primitives, 1,753 visual tris, 1 glazing primitive (38 punched tris) and SIGN_1 "5111".
- **Manifest:** `data/heroes/beeler_5111.json` with hideProcedural [] (B1/B2/B3 are private and stay procedural), 3 street viewpoints at the Street View pano spots, sources, and lighting floorHeight 3.0.
