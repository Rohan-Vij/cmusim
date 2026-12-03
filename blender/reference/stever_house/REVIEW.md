# Stever House: independent fidelity review

Reviewer pass 3, 2026-12-02 (resumed run; the massing and facade passes were done, no review existed). I reviewed the
model only and changed nothing in it. The .blend was never saved: every probe and render ran from scratch scripts in
Blender `-b` with no `save_mainfile`. The scripts are `renders/review/audit.py` (object audit, buried-glass check,
coplanar scan, lidar-only classification, adapted from the Donner House review) and `renders/review/multi.py`
(renders). Every render and the Chrome session held a `render-lock.mjs` slot (owner `stever_house`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are grid M from NOTES.md (+2.2°):
`u = x cos + y sin`, `v = −x sin + y cos`; the SE wing uses grid S (−12.2°). Model: `STEVER_HOUSE` in
`blender/stever_house.blend` (105 mesh objects, 10,535 tris, 14 materials, 0 signs), built by `src/massing.py` +
`src/facades.py`.

Evidence used:
- `hero.mjs verify stever_house` (re-run with the existing `--accept-iou` reason) and `hero.mjs stats stever_house`.
- `renders/review/audit.py`: bounds of all 105 objects in grid M with their bottom against the DEM; massing closure
  (36 volumes, 0 non-manifold edges, all positive volume); every vertical `*Glass*` face whose bottom is > 0.15 m
  below the DEM 0.6 m outside it; a cross-object coplanar scan (≤ 5 mm, normals within 2.5°); a re-run of verify's
  masks that sorts each lidar-only cell (`renders/review/lidar_only.json`).
- Raw lidar probes (`ref.json` points binned in grid M) at the N entry recess and the worst verify cells.
- WORKBENCH renders in `renders/review/` (REF hidden except terrain): `top` (image up = south), 8 obliques
  `obl000`…`obl315` (95 m out, 75 m up, the number is the world heading the camera looks toward), and eye-level
  `e_court`, `court_close`, `se_corner`, `gable`, `e_north`, `n_entry`, `nw`, `w_drive`, `sw`, `s_face`.
- Google Maps, viewed only, nothing saved or traced:
  - Street View **Sep 2023**, 1030 Morewood Ave (40.44625, −79.94226, heading 262): the whole E elevation, SE wing
    and gable to the white NE block.
  - Street View **Sep 2023**, 993 Morewood Ave (40.44662, −79.94232, heading 230): NE corner, N end, penthouse.
  - Street View **Sep 2023**, the service road between Stever and Morewood Gardens (40.44597, −79.94277, headings
    30 and 75): the SW stair tower and the SE wing's W return.
  - Street View **Apr 2023**, 1052 Morewood Ave (40.44578, −79.94239, heading 268): the S side from the SE (tower,
    dark curtain recess, wing S face).
  - Google 3D obliques did not load at a usable position (the 3D URL camera landed ~1 km north twice); the facade
    pass's Dec 2026 8-heading survey stands for the roof and the W face. No usable Street View on the west drive.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median \|r\| 0.02 m, p95 0.28, bias −0.01, 0 model-only cells, model max 37.56 = DSM max 37.56. Tolerant IoU 0.8925 misses the 0.95 gate, but all 159 lidar-only cells are outside the walls and are trees/shrubs (see Lidar metrics). |
| Massing | 4 | Two offset bar halves with the 1.9 m W step, SW stair tower, raised block + penthouse, skewed SE wing with the steep E-facing gable and finial, E stair bay with its 30.8 cap, entrance canopy and the recessed N entry all match the lidar and the Sep 2023 panos. A spurious 10 m parapet strip runs across the roof at the step (defect 1); a short parapet at the NW block's E edge is missing (defect 7). |
| E elevation (Morewood Ave) | 4 | Sep 2023 pano: gable pavilion (pointed brick gable, stone coping, finial, 3-lite windows), brick over a white base on the wing, full-height court curtain wall over a one-storey entrance, narrow glazed stair slot between brick piers with a dark cap, 8 window columns on the N half over a white base, white NE block rising above the brick. All present. The stair-slot fins read as a solid grey pilaster bundle (defect 4), and the canopy is two grey metal slabs where the real porch is a white flat-roofed box (defect 5). |
| S elevation / SW tower | 3 | The dark curtain recess between the tower and the wing and the wing's white base + brick are right. But the tower's column of narrow stair windows is on its S face (Sep/Apr 2023 panos), where the model has plain brick on a 1.5–2.5 m concrete plinth; the model puts the stair slots on the W face instead (defect 2). |
| W elevation | 3 | Brick-to-grade S half (10 columns) and white-based N half (7 columns) follow the facade pass's obliques; no Street View reaches the west drive, so column counts are unconfirmed. |
| N elevation | 4 | Sep 2023 (993 Morewood): white NE block with columns of narrow windows, white N end. The recessed full-height dark curtain entry is plausible (not visible in any pano; the lidar shows the recess open to the sky and no canopy). |
| Roofs | 4 | White membrane at the lidar level, raised block and penthouse in dark metal, condensers on the wing, the duct. Two roof vents have no lidar support, and a ~1 m rooftop unit on the raised block is missing (defect 8). |
| Ground contact | 4 | BURIED list empty. Main entrance doors (`F_Court_E_detail`) bottom 0.04–0.09 m below DEM, N entry doors (`F_N_Rec_detail`) 0.04–0.09 above, every skin buried 0.4–2.0 m. Only the SW tower's tall concrete plinth reads wrong (defect 2). |
| Model quality (web) | 4 | 10,535 / 60k tris; 14 materials (the pack regroups to ≤ 8 meshes, as for Tepper/Cohon); glass naming ok (`MAT_Glass`, `MAT_GlassDark`, both double-sided); all opaque materials back-face culled; SHADOW 456 / 3,000, COLLIDER 7,463 / 16,000; massing closed; all detail `cm_collide = 0`. Coplanar defects: a 0.3 m brick/white overlap on the E face (defect 3) and sill-top/reveal-bottom z-fighting on ~130 windows (defect 6). No `SIGN_` panels (defect 9). |

## Lidar metrics

`hero.mjs verify stever_house --accept-iou "<existing reason>"` (re-run 2026-12-02, unchanged from the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.02 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.28 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.01 m | |
| iou_lidar (raw) | 0.8147 | |
| iou_lidar_tolerant | **0.8925** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.9055 | |
| cells lidar-only > 1 m | 159 | see below |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 37.56 / 37.56 | |

My classification of the 159 lidar-only cells (all in the 6 m ring, none inside OSM; `renders/review/lidar_only.json`):

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 102 | crowns: Morewood lawn, between Stever and Mudge, the W side |
| solid > 4 m | 40 | 34 are the young street trees on the Morewood lawn (u 256.2–261.6, v 109–165, 4–7 m over grade; Sep 2023 pano shows the row of small trees and lamp posts there); 3 are the big crown N of the NW block (u 238.5–240.5, v 164–165, 21.5–22.0); 2 are the skirt of that crown in front of the N entry (u 244.5, v 164.7–165.7, 16.8, see below); 1 is at the gable (u 257.5, v 111.2, crown) |
| low (< 4 m) | 15 | shrubs along the W side (u 234.5–234.9) and the lawn edges, plus the crown skirt N of the entry |
| DSM only | 2 | interpolation next to crowns |

The N-entry patch is not a missing canopy: the raw points over the recess itself (u 243–247, v 160.2–163.3) are empty
(ground), and the 16.6–17.4 returns start 4 m out at v 164 and merge into the 20.5–22 m crown at u 238–242. **The
waiver in NOTES.md is fair.**

Worst roof cells (world x, y → grid M):
- (240, 132) / (241, 132) → M (244.9–245.9, 122.6): model 33.24–33.28, lidar 33.86–34.22. A ~1 m unit on the raised
  block's roof (defect 8).
- (231, 140…145) → M (236.2–236.4, 131–136): model 29.80, lidar 29.17–29.21. The spurious parapet strip (defect 1).
- (234, 124) → M (238.6, 114.9): model 29.70, lidar 29.15. The roof vent at M (238.5, 115.0) (defect 8).
- (235, 169) → M (241.3, 159.9): model 29.15, lidar 29.69. The missing NW-block E-edge parapet (defect 7).
- (232…236, 115) → SW tower N edge, 0.5 m: parapet/deck edge mix; nothing to fix.

## Prioritized defects

No HIGH defects: nothing is buried, floating, mis-scaled or missing at the massing level, and the budgets pass.

### MEDIUM

**1. A spurious parapet strip runs across the main roof at the W step.**
- **Where:** `M_Para_N_W` (`STEVER_HOUSE_MASSING`), u 236.2–236.65, v 128.5–162.65, z 29.05–29.80. For
  v 128.5–138.8 it stands on the roof of the S half, 1.9 m inside the real W edge (u 234.3, which already has
  `M_Para_S_W`). Visible as a brick bar on the roof in `top.png`, `obl045.png`, `obl315.png`.
- **Evidence:** verify worst cells at M (236.2–236.4, 131–136): model 29.80, lidar 29.17–29.21 (flat roof).
- **Fix** (`massing.py` line 94): `walls("M_Para_N", M, 236.2, 254.85, 138.8, 162.65, …, "w")` (start at v 138.8,
  where the W face steps in). `F_W_N_detail`'s coping already starts at v 138.6, so no facade change. It is massing,
  so it feeds the shadow proxy and collider; re-run verify.

**2. SW stair tower: the column of narrow stair windows is on the S face; the S face also has a too-tall concrete plinth.**
- **Where:** `F_SWT_S_skin` / `F_SWT_S_detail` (`STEVER_HOUSE_FACADE_S`), the tower's S face u 234.1–242.45,
  v 103.15, and `F_SWT_W_skin` / `F_SWT_W_detail` (W face u 234.1, v 103.15–107.1). Renders: `s_face.png`, `sw.png`.
- **Evidence:**
  - Street View Sep 2023 on the service road S of the tower (headings 30 and 75): the long brick face along the road
    carries one column of ~6 narrow, tall windows near its E end, staggered at stair half-landings, and runs in brick
    down to the walk with a wall lamp and a yellow bollard; no light base. East of it, past the dark curtain recess,
    the wing's W return has a tall (~4 m) light stone base with a louvre grille.
  - Street View Apr 2023 from Morewood Ave (heading 268): the same column of narrow windows on the tower face that
    faces S/SE, next to the dark curtain recess.
  - The model has plain brick on the S face with one small 2-lite window low down on a concrete plinth 1.5–2.5 m tall
    (grade falls to 10.2–10.8 there), and 5 stair slots on the W face.
- **Fix** (`facades.py`, SW tower):
  - Add `slot(w, sc, width=0.6, levels=…)` on the S face at s ≈ 6.8–7.4 from the W corner (u ≈ 241.0), one per
    half-landing: z ≈ 14.6, 17.8, 20.9, 24.1, 27.2 (floor lines + 1.6 m), sill and head as on the W-face slots.
  - Run the brick to `ground − 0.3` on the S face (no visible concrete above grade; keep at most a 0.3 m plinth).
  - Keep the W-face slots only if the export lane can confirm them (the massing pass cited a SW-corner pano; the
    Sep 2023 pano from the same corner shows the windows on the road face). If not confirmed, move them rather than
    duplicate.
  - Optional: give `F_Wing_S_skin`'s W return (u ≈ 245.3–245.6, v 104–107) a `MAT_CastStone` base to ~4 m above grade
    with a dark louvre panel (`MAT_MullionDark`, ~1.0 × 1.2 m).

### LOW

**3. Brick and white panel overlap coplanar on the E face at the NE block.**
- **Where:** `F_E_N_skin` (to v 158.55) and `F_E_NE_skin` (from v 158.25), both at u ≈ 254.9–255.0. A 0.3 m wide
  full-height z-fighting stripe between brick and white, seen from Morewood Ave (audit: 17 brick/white + 5 white/white
  COPLANAR hits).
- **Fix:** end `E_N` at v 158.25 or start `E_NE` at v 158.55 (whichever the NE block's real corner is; the massing
  says NE parapets start at 158.4, so use 158.4 for both).

**4. E stair bay fins read as a solid grey pilaster bundle.**
- **Where:** `F_EBay_E_detail`: 5 `MAT_MullionSilver` fins, 0.08 m wide, 0.30 m + 0.11 m proud, over a 3.3 m slot
  (u 256.6, v 129.75–132.65, z 13.4–30.0). Renders `e_court.png`, `court_close.png`, `se_corner.png`.
- **Evidence:** Sep 2023 pano: the slot reads as glass with a fine light mullion grid between brick piers; any fins are
  shallow. From an oblique the model shows only grey.
- **Fix:** fin depth to 0.12 m proud of the glass (`G_W … G_W + 0.12`), and add 3 horizontal transoms per floor in
  `curtain(…, rows=[…])` so the glass reads as gridded.

**5. Entrance canopy: two grey metal slabs at different heights; the real porch is a white flat-roofed box.**
- **Where:** `M_Canopy_W` (u 252.45–255.6, v 121.65–125.3, 15.6–16.05) and `M_Canopy_E` (u 255.6–258.1,
  v 123.0–129.4, 16.35–16.85), both `MAT_MetalPanel`. Renders `e_court.png`, `court_close.png`.
- **Evidence:** Sep 2023 pano: a one-storey white porch with a white fascia over the recessed doors, plus a low white
  wall in front of the stair bay. The lidar slopes 15.8 → 16.9 toward the street (NOTES).
- **Fix:** keep the massing footprint (it feeds the lidar fit), but give both canopy pieces `MAT_WhitePanel` sides
  and a `MAT_CastStone` fascia band; optionally make the W piece one sloped slab 15.8 → 16.9 so the step disappears.

**6. Sill tops coplanar with the reveal bottoms on every punched window (~130).**
- **Where:** `F_{W_S,W_N,E_N,Wing_E,Wing_S,Wing_N,PavN_E,Gable_E,Court_N}_detail` (`MAT_CastStone`) against their
  `_skin` (`MAT_Brick`) at z = floor + 0.90 (e.g. 17.50 on floor 2): 40 / 28 / 32 / 12 / 8 / 4 / 4 / 4 / 4 hits. A
  1.15 × 0.15 m z-fighting strip per window, seen from above.
- **Fix:** in `punched()`, make the sill box `za − 0.05 … za + 0.01` (or start it at `w = OFF`).
- Other COPLANAR lines are same-material massing parapet corners, the hidden `M_GableEnd` W face against the gable
  detail, and the cast-stone cap corners at 16.78 — leave them.

**7. Missing parapet along the NW block's E edge at the N recess.**
- **Where:** u ≈ 241.85–242.3, v 159.0–162.65 (the W side of the recessed N entry). The model roof is 29.15 there.
- **Evidence:** raw points 29.7–29.8 at u 241–242, v 159.5–162.5; verify cell M (241.3, 159.9) model 29.15 / lidar
  29.69.
- **Fix:** `walls("M_Para_NWE", M, 241.85, 242.3, 159.0, 162.65, Z_ROOF − 0.1, Z_PARA, PT, "e")` in `massing.py`,
  with the usual cast-stone coping in `facades.py`.

**8. Roof clutter vs lidar.**
- The vents at M (238.5, 115.0) and (238.5, 128.0) in `F_Roof_detail` have no lidar support (29.15 flat); move them to
  lidar bumps or drop them. The other three vents are fine to keep.
- A ~1 m unit on the raised block (lidar 33.9–34.2 at M ≈ (244.9–245.9, 122.6), model 33.24–33.28): add a
  `MAT_MetalPanel` box about 1.5 × 1.5 m, top 34.2 (check the extent with `src/zgrid.py 243 248 120 125 0.5 2.2 max`).

**9. No sign.** The Sep 2023 pano shows a small dark plaque beside the main entrance on the white base S of the stair
bay (about M (256.7, 127.5), 1.2–1.8 m above the walk). Its wording is not legible. Add `SIGN_1` (≤ 48 tris, flat
box ~0.6 × 0.45 m, `cm_collide = 0`) with `text = "(Stever House entrance plaque, wording not legible)"`.

**10. Site items (landscape, not this hero):** the concrete retaining wall + railing along the wing's S face and the
ramp down from Morewood Ave; the brick-paved entrance walk and planters; the young street trees on the Morewood lawn.

## Notes for the export lane

- Verify gate: keep the existing `--accept-iou` reason; my classification agrees (all 159 lidar-only cells are trees,
  shrubs and crown skirts, none inside OSM, no missing Stever volume).
- Fix order: defect 1 and 7 (`massing.py`), then 2, 3, 6 (`facades.py`), then 4, 5, 8, 9. Re-run `facades.py`
  (it re-execs the massing), `hero.mjs verify --accept-iou …`, `stats`, `export`, `pack`, and re-run
  `renders/review/audit.py`: BURIED must stay empty, and there must be no COPLANAR line with `MAT_Brick` against
  `MAT_CastStone` at a sill height or `MAT_Brick` against `MAT_WhitePanel` on the E face.
- Budgets have plenty of room: ~+300 tris against 60k, collider 7.5k / 16k.
- Integrate (from the workflow notes): after integrating, run
  `cd pipeline && uv run python tree_hero_clash.py --hero stever_house --fix`, then `uv run python build_landscape.py`,
  re-run the check to 0 unresolved, rebuild and commit. The Morewood lawn street trees (u 256–262) and the big crown N
  of the NW block (u 238–242, v 163–169) are the likely clashes.
- Manifest `sources`: the four CMU links in NOTES.md.

## Fixes after review

Export lane, 2026-12-02. All fixes are scripted in `src/massing.py` and `src/facades.py` (re-run `facades.py`, which
re-execs the massing, then `hero.mjs verify --accept-iou …`). Check renders (render lock held) in `renders/fixes/`:
`s_face`, `sw`, `e_court`, `court_close`, `top`, `obl315`.

| # | Defect | Fix |
|---|---|---|
| 1 | Spurious parapet strip on the S-half roof | `M_Para_N_W` now starts at v 138.35. The lidar also shows a parapet along the W step face (29.7–29.8 at v 138.0–138.5, `zgrid.py 233.5 238 136.5 141`), so `M_Para_Step_N` (u 234.3–236.65, v 138.35–138.8) was added. The worst cells at M (236.2, 131–136) are gone. |
| 2 | SW tower stair windows on the wrong face, tall plinth | Five 0.6 × 1.6 m half-landing slots on the S face at s 7.1 (u ≈ 241.2), sills 14.6 / 17.8 / 20.9 / 24.1 / 27.2, above the service door. The W-face slots could not be confirmed and were moved, not duplicated. The S-face concrete plinth now stops 0.3 m above the lowest grade (`finish(..., plinth=)`), so the face is brick to the walk. The optional cast-stone base on the wing's W return was not done. |
| 3 | Brick/white z-fight on the E face | `finish()` takes per-end `ext0` / `ext1`. `E_N` ends and `E_NE` starts at v 158.4 with no overlap, and the base band and coping stop there too. The audit shows no MAT_Brick vs MAT_WhitePanel COPLANAR line. |
| 4 | E stair-bay fins read as a solid block | Fins are now 0.12 m proud of the glass (were 0.41 m), with 3 silver transoms per floor (floor line, +1.05, +2.10), so the slot reads as gridded glass. |
| 5 | Grey two-piece canopy | Both canopy volumes are `MAT_WhitePanel` with a membrane roof. `M_Canopy_W`'s roof now slopes 15.85 → 16.85 along u, as the lidar does (15.8 → 16.9), so it meets `M_Canopy_E` without a step. Both carry a 0.3 m cast-stone fascia band with a cap (`fascia()` in facades.py). |
| 6 | Sill top coplanar with the reveal bottom (~130 windows) | The sill box runs `za − 0.08 … za + 0.01`. The audit shows no MAT_Brick vs MAT_CastStone COPLANAR line at sill heights. |
| 7 | Missing parapet at the NW block's E edge | `M_Para_NWE_E` with a cast-stone coping. It sits at u 241.55–242.05, v 159.5–162.65, from a 0.25 m raw-point grid (29.6–29.8 there), which is about 0.3 m W of the review's estimate. |
| 8 | Roof clutter vs lidar | Dropped the vents at M (238.5, 115) and (238.5, 128). Added a MAT_MetalPanel unit on the raised block, u 244.4–245.6, v 122.5–123.7, top 34.25. The lidar shows 34.2–34.3 at u 244.5–245.5, v 123.0–123.5, so the unit is about 1.2 m and not the estimated 1.5 m. |
| 9 | No sign | `SIGN_1` (10 tris, dark metal 0.6 × 0.45 m, `cm_collide = 0`, text `"(Stever House entrance plaque, wording not legible)"`) is on the white base of the stair bay's S pier, facing Morewood Ave, 1.2–1.65 m above the walk. |
| 10 | Site items | Left for the landscape spec, as recommended, and recorded in the manifest `note`. |

The re-run of `renders/review/audit.py` has an empty BURIED list and all 38 massing volumes are closed. The only
COPLANAR lines left are same-material parapet and coping corners, plus the two the review said to leave
(`M_EBay_Para_E` against the bay coping, and the hidden `M_GableEnd` W face).

After the fixes:
- `hero.mjs verify` (with the waiver, updated to the review's 159-cell classification): roof median |r| 0.01 m, p95
  0.12 m (was 0.28), tolerant IoU 0.8926, 0 model-only cells, model max 37.56 = DSM max.
- `stats`: 10,673 tris, SHADOW 480 and COLLIDER 7,517, both without collapse.
- `pack --glass-id`: 330.9 kB, 8 meshes / 14 primitives, 10,663 tris, ok.

Manifest: `data/heroes/stever_house.json` has hideProcedural [], since no other OSM way overlaps the footprint. It
also has 3 Morewood Ave viewpoints, the 4 CMU sources and `lighting.floorHeight` 3.15.

Still open, for integrate: `cd pipeline && uv run python tree_hero_clash.py --hero stever_house --fix`, then
`build_landscape.py`, then re-check.
