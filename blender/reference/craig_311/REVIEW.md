# 311 S. Craig St. (`craig_311`, OSM way/44156182): independent fidelity review

Reviewer pass 3, 2026-12-09. I did not build this model and I changed nothing in it. The .blend was never saved. Every
check ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`). Every render burst and the
Chrome session held a `render-lock.mjs` slot (`craig_311`), released after each burst. craig_center was not touched. Its
glb was only imported into the unsaved session for context renders.
Model: `CRAIG_311` in `blender/craig_311.blend`: 12 mesh objects, 3,048 tris, 13 materials, built by `src/massing.py` +
`src/facades.py`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me. Copies are in `renders/review/verify.json` and `renders/review/stats.json`.
  The numbers match NOTES.
- A world-space audit of all objects (`renders/review/audit.txt`) covering bounds in grid G, materials, `cm_collide`,
  zero-area faces, manifoldness, signed volume of the massing, and an exact coplanar-overlap scan (polygon clipping in
  the G frame). I also checked the shared wall against the exported `public/models/craig_center.glb`.
- WORKBENCH renders in `renders/review/` (suffix `_ctx` = with craig_center imported):
  - `top`
  - `obl_000`…`obl_315` (the heading is the camera's view direction)
  - street level: `st_filmore`, `st_filmore_sw`, `st_filmore_se`, `st_lot_e`, `st_lot_ne`, `st_n`, `st_n_nw`
  - close-ups: `cu_se_loggia`, `cu_sw_loggia`, `cu_garage`, `cu_roof`
  - aerials: `air_w`, `air_nw`
- Google imagery, viewed only and never saved:
  - Street View Nov 2024, pano `9yha8…` ("4612 Filmore St"), headings 0 (fov 100), 320, 40, 345, 322 and 30 (fov 45).
  - Street View Nov 2020 from the Zebina Way lot, panos `VVgrS…` (headings 275 and 290) and `65K8D…` (heading 250).
  - Google 3D: the top-down view, an oblique from the N looking S (heading 190), and one from the W looking E (heading 95).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.04 m, p95 0.10, bias −0.01, model max 19.76 = DSM max 19.76, `cells_model_only_beyond_1m` 0. IoU gate missed (`iou_lidar_tolerant` 0.7321), but NOTES' attribution holds in the imagery: Craig Center and the three neighbours inside the 6 m buffer, the Filmore St poles with transformers (Nov 2024 heading 320), the lot tree and Filmore trees, parked cars. The waiver is justified. |
| Massing | 4 | Flat-roofed box, parapet, two air handlers, the W curb and three storeys over a block plinth all match Google 3D and Street View. The corner loggia stacks are real and open on both faces at SW, SE and NE (sky and neighbours show through). Their proportions are off: the openings are too tall and the corner pier too thin (defect 2). |
| S face (Filmore St) | 3 | Plinth, floor joints, plain parapet, 2 windows per storey and the corner stacks are right, and there is no door or sign. Wrong: every window is an **L-shaped** opening, a 2-light × 4-row main window plus a one-row head extension toward the centre. The model has a full 3.5 × 2.35 m rectangle of 4 × (transom + 3) lights (defect 1). |
| E face (Zebina lot) | 3 | The lower-ground block storey, the two roll-up doors with guard posts and wall packs, the NE loggia stack (glazed back wall visible) and a mostly blank wall are right. The window column beside the NE stack is S of the doors in the lot pano, but the model puts it directly above the S door (defect 3). It is also L-shaped (defect 1). |
| N face | 3 | Assumed to mirror S. Google 3D from the N shows the NE loggia stack and two windows per storey, so the assumption broadly holds. Window shape is as defect 1 (soft). The lower part is hidden by the Winthrop-side buildings. |
| W face | 3 | Above Craig Center's 9.8 m strip the wall is plain cream with a few windows, as modelled. Google 3D (soft) puts them at different v positions, and an opening at the NW corner suggests the NW loggia may also be open to the W (defect 5). |
| Roofs | 4 | Membrane, coping, the two handlers in the right place with fans on top, and the hatch curb are right. In the top-down view each handler has 4 fan discs in a 2 × 2 cluster at its E end. The model has 2 and 3 discs evenly spaced (defect 4). |
| Ground contact | 5 | Skins start 0.5 m below the lowest sampled DEM per face, and the massing goes to Z_BASE 2.57. The roll-up doors are sunk 0.05 m below grade. Nothing floats in any street render. No pedestrian door on S or E is correct for the imagery. |
| Model quality | 4 | 3,048 tris (≤ 60k), SHADOW 396 / 3,000, COLLIDER 2,043 / 16,000, glass naming ok (`MAT_Glass`). 13 materials are fine: cfa/cic/craig_center pack 13–17 into 8 meshes. The massing is closed with positive volume. Two items: 6 zero-area faces in `M_Main` (defect 6), and joint strips plus a skin gap hidden behind Craig Center (defect 7). Coplanar scan: only the four coping corner overlaps (0.22 m² each, same material, invisible) and hidden bottoms. |
| Signs | 5 | None. Correct: nothing is legible on any face in the imagery, and the Google pins (Integrated Innovation Institute, Pittsburgh Arts & Lectures) are not signage. |

## Lidar metrics (re-run, no waiver)

`roof_residual_median_abs` 0.04, `roof_residual_p95_abs` 0.10, `roof_bias_median` −0.01, `iou_lidar_tolerant` 0.7321,
`iou_lidar` 0.6372, `iou_osm` 0.8759, `cells_lidar_only_beyond_1m` 288, `cells_model_only_beyond_1m` 0, `gate_missed` [iou],
`targets_missed` [iou]. Worst cells (world x, y → G u, v; model z / DSM z):
- (−244, 52..57) → u ≈ −238.5, v 73.3..78.3: 17.62 / 17.73–18.08. This is the W curb block (`M_RoofCurb`, top 18.15) and
  its hatch. The raw-point map (`ana.py map`) puts ≥ 18 m only on the curb itself (u −240.5..−237.6, v 73.5..75.9), so
  the 1 m DSM smears the curb edge. Accepted.
- (−237, 59) → unit0's E edge: 19.68 / 19.40. (−238, 59) → the duct gap: 19.25 / 19.44. Within 0.3 m. Accepted.
- (−230, 62) → u −223.6, v 81.5: 17.62 / 17.82, parapet smear by the E edge. Accepted.

**The waiver is justified.** No cell is model-only, and every lidar-only cell is a neighbour, tree, pole or car that
the imagery confirms. The `--accept-iou` string in NOTES can go into the manifest as written.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The windows are L-shaped: a 2-light main window plus a one-row head extension toward the centre. The model has full 4-light rectangles.**
- **Where:**
  - `F_Walls` / `D_Window_Detail`, built by facades.py `W_S` and `W_N`: `(3.60, 7.10, "big", (0,1,2))` and
    `(11.90, 15.40, "big", (0,1,2))`.
  - Each modelled window is a 3.5 × 2.35 m hole from floor+0.20 to floor+2.55, with 3 vertical mullions, a transom and
    2 rails (`window(kind="big")`).
  - S face windows are centred at world ≈ (−236.4, 41.8) and (−228.1, 42.6) at Z 7.1–16.35.
  - Also the E-face column by the NE stack (`W_E` entry `88.6–90.4`, defect 3).
- **Evidence:** Street View Nov 2024 `9yha8…` headings 345 / 322 / 30 at fov 45, which are sharp.
  - Each opening is a main window, 2 lights wide (one central mullion) and 4 rows high, with a thicker top rail.
  - The **top row continues sideways toward the central pier** as a strip about 1.1–1.2 m wide and about 0.5 m high.
    Its infill reads light / frosted (blinds or a spandrel). The rest of the wall under the strip is plain.
  - Approximate measure from the frontal pano (fov 100, ±0.5 m):
    - corner pier ≈ 0.6
    - loggia opening ≈ 1.8–2.0
    - plain wall ≈ 1.6
    - main window ≈ 2.35
    - extension ≈ 1.15
    - central pier ≈ 3.5–3.8 m
  - So each glazed group runs from about s 4.1 to s 7.6 from its corner, and the main part is on the outer side.
  - The E-face column by the NE stack (`65K8D…`, heading 250) is the same type, with its extension on the S side.
- **Fix:**
  - Add a window kind `"L"` with two holes:
    - main: (s_out, s_out + 2.35, floor+0.20, floor+2.55), 1 vertical mullion at mid-width, 3 rails giving 4 equal rows;
    - extension: (s_out + 2.35, s_out + 3.5, floor+2.00, floor+2.55), on the centre side, 1 light, joined to the main
      window's top row (one shared head).
  - S and N: W window s 4.1..7.6 (extension 6.45..7.6); E window mirrored, s 11.4..14.9 (extension 11.4..12.55).
  - The extension can stay `MAT_Glass`, or be a light spandrel (`MAT_SpandrelGlass` name, light grey) to match the
    frosted look.
  - Keep N = mirror of S (Google 3D N oblique, soft, agrees on 2 groups per storey).

**2. The corner loggia openings are too tall (2.70 m against about 1.95 m), and the corner pier is too thin (0.30 m against about 0.6 m).**
- **Where:**
  - massing.py `F_LV = (6.90, 10.35, 13.80)`, `VOID_H = 2.70`, `CW = 2.30`, `PIER = 0.30` (`VOIDS` SW / SE / NE / NW).
  - facades.py loggia holes `(PIER, CW, fz, fz + VOID_H)` on every face end.
  - Visible in `renders/review/st_filmore_ctx.png`, `st_filmore_sw_ctx.png` and `cu_se_loggia_ctx.png`. There the loggia
    holes run from the floor joint to above the window heads.
- **Evidence:** Street View Nov 2024 `9yha8…` heading 322 / 30 (fov 45):
  - The loggia sill (a concrete ledge) is about 0.15 m **above** the adjacent window sill, and the loggia head about
    0.25 m **below** the window head. The openings are a band about 1.9–2.0 m tall inside the window band, not
    floor-to-ceiling.
  - Between the storeys there is a solid painted band about 1.5 m tall.
  - The corner pier reads 0.5–0.7 m on the S face (frontal pano at fov 100, and the obliques at headings 320 / 40).
  - A dark guard rail is visible inside the bottom W loggia.
  - The loggias are open on both faces at SW, SE and NE: sky and Craig Center's brick show through the W pair, and sky
    and the brick house through the E pair. The model has this right.
- **Fix:**
  - massing.py: `PIER = 0.60`, `CW = 2.50` (opening about 1.9 m). Cut the voids from `fz + 0.35` to `fz + 2.30`: replace
    `(fz, fz + VOID_H)` with `(fz + 0.35, fz + 2.30)` in the cutter loop and the facades hole loop.
  - Keep the concrete sill reveal (`m_sill=CONC`) and add a thin dark rail across each opening at sill + 0.9
    (`MAT_MullionDark`, detail, `cm_collide = 0`).
  - Re-check the loggia back-wall glazing heights (now `fz + 0.02 .. fz + 2.35`) so they sit inside the new void, e.g.
    `fz + 0.37 .. fz + 2.28`.
  - Re-run verify. The roof is unchanged, so the metrics should not move.

**3. The E-face window column by the NE loggia stack sits above the S garage door. In the imagery it is S of both doors.**
- **Where:**
  - facades.py `W_E` entry `(88.6 - V0, 90.4 - V0, "mid", (0,1,2))`, world ≈ (−229.5, 69.0..70.8) at Z 7.1–16.35.
  - The roll-up doors are at v 88.1–91.4 / 91.8–95.1. There is also the narrow column at v 84.2–84.9.
  - Visible in `renders/review/st_lot_e_ctx.png` and `st_lot_ne_ctx.png`.
- **Evidence:** in Street View Nov 2020 `65K8D…` (heading 250) the 3-high window column (with its head extension to the
  S) is left (S) of the S door's jamb by about 0.5–1 m, over the block wall and wood fence. The two doors fill the block
  storey up to close to the NE corner. In `VVgrS…` (heading 290) a separate narrow 4-row column is about mid-face, and
  more windows are hidden by the lot tree.
- **Fix:**
  - Move the column to about main v 86.0–87.6 with an extension v 85.0–86.0 (window kind `"L"`, extension on the S side).
  - Drop or move the `narrow` column at v 84.2–84.9, which would now collide.
  - Keep the doors. Optionally move the N door's N jamb closer to the corner (about v 95.6): the lot pano shows almost no
    block between the N door and the corner, so this is ±0.5 m.

### LOW

**4. The air-handler fan layout does not match.**
- **Where:** `R_Roof_Detail`, facades.py loop over `MS["UNITS"]`: `n = 2 if (u1_-u0_) < 4.3 else 3`, discs r 0.62 evenly
  spaced along u. unit0 is u −236.6..−232.5 and unit1 u −231.2..−226.7, both v 78.2..80.7.
- **Evidence:** Google top-down. Each unit has **4** smaller fan discs in a tight 2 × 2 / diamond cluster on its E half,
  and the W half is a plain panel box.
- **Fix:** 4 discs of r ≈ 0.40 per unit, centred at (u1 − 1.1 ± 0.5, v mid ± 0.5).

**5. The W-face window positions and the NW loggia (soft evidence).**
- **Where:** facades.py `W_W` (v 68.0–69.6 on storeys 1–3, v 80.0–81.6 and 88.6–90.4 on storeys 2–3) and `VOIDS["NW"]`
  (open "v" only).
- **Evidence:** Google 3D from the W (heading 95) is soft.
  - Above Craig Center's roofs there is a wide window near v ≈ 85–87, a narrow two-row column near v ≈ 75–76, and a
    window near v ≈ 69 (which matches).
  - A dark opening sits at the very N end of the W face on the upper storeys, consistent with the NW loggia being open
    to the W as well.
- **Fix (optional, low confidence):** move the two upper W windows to about v 85.0–86.8 (mid) and v 75.2–76.0
  (narrow). Consider `VOIDS["NW"]` open "uv" for storeys 2–3 (the storey 1 opening would sit at the Craig Center
  strip roof, 9.8). Leave as is if no better view is found.

**6. `M_Main` has 6 zero-area faces.**
- **Where:** `M_Main` (shadow and collider source), from the EXACT booleans plus `dissolve_limit` in massing.py.
- **Fix:** run `bmesh.ops.dissolve_degenerate(bm_, dist=1e-4, edges=bm_.edges)` before the triangulate step.

**7. Hidden geometry and a possible bare strip on the shared W wall.**
- **Where:**
  - facades.py adds the floor-joint grooves along the full W face (s −0.1..L+0.1), including the 6.90 joint inside the
    Craig Center cut-out `(-OFF-0.01, V1-74.6, 0.0, 9.85)`. Those quads sit in the 0.10 m slot between `M_Main`
    (u −241.05) and Craig Center (u −241.15), which is wasted and could flicker through any gap.
  - Craig Center's exported strip (brick face u −241.149, coping to u −241.109 at Z 9.85) spans only v 74.6–93.5. So
    for v 93.5–96.05, Z < 9.85, the W face has neither skin nor neighbour: a 2.5 m bare massing face with no plinth.
- **Fix:**
  - Skip joints whose z range lies inside a hole (or add the cut-out before the joints and clip them).
  - Check v 93.5–96.05 in a W-side render. If it is exposed, end the cut-out at v 93.5 (`V1 - 93.5` instead of
    `V1 - 74.6` as the near s).

**8. Nits.**
- The four parapet-coping boxes overlap at the corners with coplanar tops (0.22 m² each, same material). Trim each to
  stop at the neighbouring coping's inner edge.
- `MAT_PaintedMasonry` (0.80, 0.79, 0.76) reads slightly cool next to the warm cream / beige paint in the 2024 panos.
  Something like (0.82, 0.78, 0.70) is closer. It is a shared name, so check other heroes before changing the value.

## Notes for the export pass

- Fix defects 1–3, then re-run `hero.mjs verify` (expect IoU 0.73, roof median 0.04, model-only 0) and `export` / `pack`
  with `--accept-iou` and the NOTES reason.
- Window positions in defects 1 and 3 come from wide-angle panos and are ±0.5 m. Keep the S / N symmetry.
- The entrance is still unseen (none on S or E). NOTES' reading, entry through Craig Center, stands.

## Fixes after review (export pass)

All fixes are scripted: `src/massing.py` and `src/facades.py` (re-run `facades.py`, which re-execs the massing).

| # | Defect | Fix |
|---|---|---|
| 1 (medium) | S/N windows L-shaped | New `window_L` (two holes, one L-shaped reveal, shared head). Main window 2.35 x 2.35 m (floor+0.20..+2.55), 1 central mullion + 3 rails (4 rows, the top rail at the extension sill); a one-row extension 1.15 m wide, floor+2.00..+2.55, toward the centre pier, `MAT_Glass` with a centre bar. S and N: W group main s 4.10-6.45 + ext 6.45-7.60, E group ext 11.40-12.55 + main 12.55-14.90 (N keeps the same s values, so it stays the mirror of S). |
| 2 (medium) | Loggias too tall, pier too thin | `massing.py`: `PIER` 0.60, `CW` 2.50, voids cut from floor+0.35 to floor+2.30 (`L_SILL` / `L_HEAD`). Skin holes match, CONC sill reveal kept, two thin dark guard rails (sill+0.90 and sill+0.45) 0.34 m inside each opening in `D_Window_Detail` (`cm_collide = 0`). Back-wall glazing floor+0.37..+2.28, transom at floor+1.90. |
| 3 (medium) | E column over the S garage door | E column moved to main v 86.0-87.6 with its extension S at v 85.0-86.0 (kind L); the narrow v 84.2-84.9 column dropped; the N door's N jamb moved to v 95.6 (guard post to 95.85). |
| 4 (low) | Fan layout | 4 discs r 0.40 per unit in a 2 x 2 cluster at (u1-1.1 +-0.5, vmid +-0.5). |
| 5 (low) | W window positions | Upper W windows moved to v 85.0-86.8 (mid) and v 75.2-76.0 (narrow), storeys 2-3. NW loggia left open to the N only (evidence too soft). |
| 6 (low) | Zero-area faces in M_Main | `dissolve_degenerate(dist=1e-4)` before triangulate: M_Main now has 0 zero-area faces (262 polygons). |
| 7 (low) | W-wall hidden joints / bare strip | The 6.90 joint on the W face now starts at v 74.6 (none inside the Craig Center cut-out). The "bare strip" v 93.5-96.05 is not bare: craig_center's `M_Strip` massing (stucco, top 9.80) spans v 93.5-98.9 with its E face at u -241.15, so the cut-out stays as it is. |
| 8 (nit) | Coping overlaps; cool paint | E/W copings now stop at the S/N copings' inner edge (no coplanar overlap). `MAT_PaintedMasonry` warmed to (0.82, 0.78, 0.70). The runtime shares materials by name and colour, and craig_407 / utdc already use their own values, so other heroes are unaffected. |

Checked in WORKBENCH renders `renders/export/s_face.png`, `e_ne.png` and `se_loggia.png`.

Verify after the fixes (`hero.mjs verify --accept-iou` with the NOTES waiver): tolerant IoU 0.7321 (waived; neighbour+tree-masked
0.992), roof median 0.04 m, p95 0.10, bias -0.01, model-only cells 0, model max z 19.76 = DSM max. The roof is unchanged.
Stats: 3,880 triangles (massing 408, facade 1,426, window detail 1,534, roofs 120, roof detail 392), shadow 396,
collider 2,608 (not collapsed), glass naming ok, no signs. Pack (`--glass-id`): 136.3 kB, 8 meshes, 13 primitives, ok.
