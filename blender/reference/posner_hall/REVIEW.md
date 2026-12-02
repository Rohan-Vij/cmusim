# Posner Hall: independent fidelity review

Reviewer pass 3, 2026-12-02 (resumed run; massing and facades were already done and verified). I reviewed the model
only and changed nothing. The .blend was never saved: probes and renders ran from scratch scripts outside the repo
(Blender `-b`, no `save_mainfile`). Every render and the Chrome session went through `render-lock.mjs`.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are the grid G from NOTES.md (TH = −15.8°):
`u = x cos TH + y sin TH`, `v = −x sin TH + y cos TH`.
Model: `POSNER_HALL` in `blender/posner_hall.blend` (91 mesh objects, 21,642 tris, 9 materials), built by
`src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify posner_hall` and `hero.mjs stats posner_hall`, re-run by me: identical to the facade pass numbers.
- A world-space triangle dump of every model object, used for:
  - a coplanar-contact scan (BVH nearest within 1 cm, normals within 2.6°, plane offset ≤ 5 mm, area per object pair)
  - the bottom vertices of every object against the bilinear DEM, and window vertices below DEM + 0.1 m
  - smooth-shading flags and polygon planarity of the skins (all flat, all planar to 0 mm)
- Blender WORKBENCH renders (REF hidden except terrain and neighbours):
  - top-down (ortho 95 m) and 8 obliques (headings 0–315° every 45°, tilt 38°, 150 m, 35 mm, target G (386, −321) z 30)
  - eye-level views at the Street View spots: north forecourt, entrance recess, Tech St lawn, Tech St mid-block,
    Tech St SE corner, NE corner, Kraus Campo (west), NW
  - 2 views with backface culling (Tech St lawn, west), which show no holes
- Google Maps 3D (viewed only, nothing saved): obliques from the NE (heading 225), from the N over the roof (180),
  a low view of the north front (196), from the W over CFA (100), and from the SW (60).
- Google Street View (viewed only, nothing saved):
  - Tech St lawn (Jun 2013) at headings 205, 250, 335
  - Tech St at the SE corner (Nov 2024) at headings 265, 330
  - Tech St mid-block (Nov 2024) at headings 215, 290
  - the north forecourt stair (Nov 2017) at heading 196
  - There is no Street View on the Kraus Campo side.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median \|r\| 0.04 m, p95 0.28 m, bias −0.04, 0 model-only cells, model max 45.32 against DSM 45.34. The worst cells are roof-edge spill around the north bay and skylight (+0.5–1.1 m in the DSM, one cell each) and the fan stacks (model 0.5 m high, defect 7). The IoU needs the waiver, and I endorse it (below). |
| Massing | 4 | The Google 3D obliques match it: the long brick bar splayed on Tech St, the raised centre strip with the gabled glazed skylight, the white roof box with its clerestory, the mechanical yard with two round fans, the white overrun at the south wall, the 1.5 m cornice ledge on three sides, and the glazed north bridge bay. The roof seams at the 0.6 m band steps are visible in 3D too. Small misses: the mechanical screen is an open, light silver frame in 3D but a dense, near-black louvred block in the model (defect 5), and the fans are 0.5 m tall (defect 7). |
| East facade (Tech St) | 3 | Upper storeys are right: 3.06 m bays, cast-stone surrounds, grey spandrels, the string course, the green steel trellis on brackets with a grille deck, the white 4th floor with twin windows between narrow piers, the thin roof fascia, and the plain brick SE corner block with its service door. All of these match Street View 2013/2024. **But the ground floor south of the lawn (≈33 m, v −324…−356) is a blank banded brick wall with one narrow window and one door. The model gives it 11 windows** (defect 1). The ground-floor windows that do exist (north part) are narrower than modelled (defect 3). The banded brick of the ground floor is missing (defect 4). |
| North facade (forecourt) | 4 | A close match to the 2017 pano and the low 3D view: two end blocks with two window stacks per floor, the trellis ledge, the white 4th floor with two windows each, the glazed bridge (4 × 2 lights) over a curved green fascia, the brick piers with stacked slit windows, the recessed back wall with the tall arched entrance and the small window above, the slender white column up to the soffit, and the plaque on the east block by the NE corner. The only miss is that the end blocks' ground-floor windows are as wide as the upper ones in the photo but narrower in the model (defect 3). |
| West / south facades | 4 | The west face over Kraus Campo (2nd and 3rd floor rows, trellis, white 4th-floor band) matches 3D. Because grade is 24.5 there, the ground floor is buried, which is right. The south face and the SW strip are plain brick up to 33.4 and rely on Hall of the Arts covering them. That lane is being modelled in parallel, so the interface is unverified (defect 6). |
| Roofs | 4 | Membrane bands, centre strip, skylight with 16 rafters per slope, roof box with clerestory band and white coping, mechanical yard, ducts and the south overrun are all present and placed from the lidar. The skylight glass reads near white where 3D shows green-grey glazing (defect 8). The screen is too dark (defect 5). |
| Ground contact | 5 | Every skin, pier, return and massing block reaches below the DEM (bottom − DEM ≤ −0.09 m everywhere). Lowest window vertices: east ground floor +0.24 m above grade, west 2nd floor +0.37 m (Kraus Campo). The column foot is 19.50 inside the 19.20–19.80 landing. The entrance sill is 19.75, flush with the landing top 19.80. The landing stands 0.2–0.26 m proud of the DEM at the recess mouth, which is a step; the stair down to the street is landscape. |
| Model quality (web) | 4 | 21,642 / 60k tris. Glass naming ok (`MAT_Glass`, `MAT_SkylightGlass`). `SIGN_1` is a 10-tri panel with a `(`-note text. SHADOW 324 / 3,000. **COLLIDER 14,687 / 16,000 (1,313 headroom)**, so every addition must be `cm_collide = 0` or go in a `_DETAIL` collection. All skins are flat-shaded and planar. No holes with backface culling. Coplanar scan: no different-material same-facing overlaps. The large hits are back-to-back contacts (opposite normals, culled materials), mostly the internal walls between `M_BodyN/M/S` (≈550 m², hidden) and window frames against reveals. Same-facing duplicates: only `F_RET_*_Skin` against `F_N_*_Skin` (4.2 m² each, same material, defect 9). The diagonal streaks in the WORKBENCH renders are shadow-map acne from the render's studio shadows, not geometry: the faces are flat and planar, and the streaks also appear on the terrain. |

## Lidar metrics

`hero.mjs verify posner_hall` (re-run 2026-12-02; identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.04 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.28 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.04 m | |
| iou_lidar (raw) | 0.8186 | |
| iou_lidar_tolerant | **0.8887** | ≥ 0.97 ✘ (gate 0.95 ✘): **needs the waiver** |
| iou_osm | 0.862 | |
| cells lidar-only > 1 m | 321 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 45.32 / 45.34 | |

**IoU waiver: I endorse it as written in NOTES.md.**
- The lidar-only samples in verify.json fall in three groups:
  - west and south of the SW corner (x 255–262, y −448…−433; 269, −454): Hall of the Arts' west wing and roofs
  - 4–13 m east of the Tech St wall (x 291–304, y −448…−410): the street-tree row, plus the brick dumpster enclosure and
    dumpsters at the SE corner, which Street View Nov 2024 shows as a ≈2.4 m brick wall on the sidewalk
  - off the NW corner (275, −374): the Posner Center terraces and planters
- None of these is Posner Hall. `src/classify_cells.py` brings the masked tolerant IoU to 0.980, and model-only is 0.
- Reason text for export:
  `--accept-iou "lidar-only cells are Hall of the Arts (abuts S/SW faces, 178 cells), Tech St street-tree crowns, SE dumpster enclosure and Posner Center terrace walls; neighbour+tree-masked tolerant IoU 0.980 (src/classify_cells.py)"`

## Prioritized defects

### HIGH

**1. The Tech St ground floor south of the lawn is blank brick in reality, but the model has 11 windows there.**
- **Where:**
  - `F_E_F1_20.5_0` (2 windows), `F_E_F1_20.6_0`, `F_E_F1_20.7_0`, `F_E_F1_20.9_0`, `F_E_F1_21.1_0`, `F_E_F1_21.2_0`,
    `F_E_F1_21.3_0` (1 each), and `F_E_F1_21.5_0` (3 windows)
  - the matching openings in `F_E_Skin`
  - span G v −324.1…−356.3 on the east wall, world (296.7, −420.8) → (286.2, −451.2), sills 20.38–21.38, heads 23.60
- **Evidence:**
  - Street View Jun 2013 from the Tech St lawn (≈ G (409, −320)):
    - heading 335 (north): a ground-floor window under every upper bay, which the model has right (`F_E_F1_20.4_0`)
    - headings 250 and 205 (south): from about the lawn spot to the SE corner the ground floor is one long wall of
      banded buff brick on a rusticated base. It has only **one narrow window** (≈0.9 m wide, full ground-floor
      height) and **one narrow door** a few bays south of the lawn, then nothing.
  - Street View Nov 2024 at the SE corner (headings 265, 330): the ground floor behind the dumpster enclosure and the
    tree row is blank up to the string course. The first windows are the 2nd floor.
  - Model views `sv_mid`, `sv_se` and `obl225` show a full row of small windows there.
- **Fix** (`facades.py`, east wall ground-floor loop):
  - Generate ground-floor windows only for bays with v > −323 (keep `F_E_F1_20.4_0` unchanged).
  - Do not cut those openings in `F_E_Skin` south of it, so the wall stays solid brick from the water table up to the
    string course.
  - Add one narrow window (0.9 × ~3.0 m, sill on the water table, same frame and surround system, two lights + transom)
    at about v −327, and one flush door (1.0 × 2.3 m, `MAT_MullionSilver` frame + `MAT_CorniceGreen` leaf, sill at
    grade) at about v −331.
  - The pano positions are good to about ±5 m, so set the exact bays from the 2013 lawn pano at headings 220–255:
    window and door are in consecutive bays south of the last full-size window.
  - Use `cm_collide = 0` on the new pieces. Net change is about −700 tris.
  - Re-render `sv_lawn`, `sv_mid` and `sv_se`.

### MEDIUM

**2. (Verification note for fix 1) The ground-floor window that sits abeam of the lawn spot is larger than the rest.**
- **Where:** about v −318…−320, world ≈ (298, −417), at the south end of `F_E_F1_20.4_0`.
- **Evidence:** In the 2013 pano at heading 250, the last window before the blank stretch is a wide twin-light window,
  about 2nd-floor width, sitting on the water table. The windows north of it are narrow (see defect 3).
- **Fix:** When you split the run for defect 1, make that last bay's window 1.75 m wide (2nd-floor module) instead of
  the narrow ground-floor one. Optional; take it from the same pano.

### LOW

**3. Ground-floor window widths are off.**
- **Where:**
  - East north part `F_E_F1_20.4_0` (v −323…−284): real windows ≈1.0–1.1 m wide, tall, 2 lights + transom (Street View
    Nov 2024 mid-block, heading 290). Modelled 1.30 m.
  - North end blocks `F_N_W_F1_0` / `F_N_E_F1_0`, world (284.0–288.5, −376.8…−375.4) and (302.2–306.7, −381.7…−380.3):
    in the 2017 forecourt pano these are about as wide as the 2nd-floor windows above (≈1.75 m). Modelled ≈1.3 m.
- **Fix:** Set the east ground-floor module to 1.05 m and the north end-block ground-floor windows to 1.75 m, centred on
  the same stacks.

**4. The banded brick is missing.**
- **Where:** `F_E_Skin`, `F_N_E_Skin` and `F_N_W_Skin` below the string course (water table 20.45 → 24.45).
- **Evidence:** Street View 2013 and 2024 show the ground floor in alternating light and darker buff bands (about one
  dark band of 3–4 courses every ≈0.6 m) above a darker rusticated base. The upper floors are plain lighter buff.
- **Fix:** Only if the pack's mesh budget allows a 10th material (`MAT_BuffBrickDark`, about (0.66, 0.57, 0.46)):
  - add 5 mm-proud band strips, `cm_collide = 0`, about 6 bands × wall length ≈ 1k tris
  - otherwise leave it; it is a texture-level detail

**5. The mechanical screen reads near-black. Google 3D shows a light silver open frame with the two fan housings
visible inside.**
- **Where:** `ROOF_MechLouvres` (414 tris) and `M_MechScreenN/S/E/W`, G u 380.6–392.7, v −347.9…−334.2, world centre
  (279.2, −433.4), z 39.4–42.95.
- **Evidence:**
  - `obl045`, `obl090`, `obl135`, `obl225`, `obl270` all show a dark block.
  - Google 3D from the SW and NE shows a light grey screen.
  - The normals are fine: louvre side faces all point outward. The darkness comes from the 10 dense louvre rows
    self-shadowing and from cavity.
- **Fix:**
  - Check in the app first.
  - If it is dark there too, halve the louvre rows to 5 and give the blades `MAT_MetalPanel` (lighter) instead of
    `MAT_MullionSilver`, or drop the blades and keep the screen faces.

**6. The interface with Hall of the Arts is unverified.**
- **Where:**
  - `F_S_Skin` (21.57 → 33.4 plain brick), world (261.1, −454.2) → (285.4, −447.0)
  - `F_W_S_Skin` (22.76 → 33.4 plain brick), world (261.1, −447.4) → (265.6, −432.2)
- **Evidence:** Both rely on Hall of the Arts' roofs at 33.4 / 31.4 to hide them. Google 3D from the W shows a row of
  square windows just under the 4th-floor band at the SW, above HotA's lower west-wing roof. I cannot tell whether
  that row is HotA's own top storey or Posner's.
- **Fix:**
  - After the Hall of the Arts hero is integrated, take one `shot.mjs` from Kraus Campo toward the SW corner.
  - If any of Posner's brick shows above HotA's roof below 33.4, add a 3rd-floor window row (`F_W_S_F3`, same module
    as `F_W_N_F3_0`) on the exposed length.

**7. The fan stacks are 0.5 m too tall.**
- **Where:** `M_Fan1` / `M_Fan2`, tops 45.30 (`ROOF_MechLouvres` to 45.32). The worst cell is (280, −431): model 45.32
  against DSM 44.81.
- **Fix:** Lower the fan tops to 44.85 and their grilles with them. The massing changes, so re-run verify; it should
  only improve.

**8. The skylight glazing is near white.**
- **Where:** `MAT_SkylightGlass` base colour (0.78, 0.82, 0.85) on `M_Skylight`, ridge world (291.0, −394.1) →
  (286.2, −411.3).
- **Evidence:** Google 3D shows green-grey tinted glazing, and NOTES.md asked for green-tinted.
- **Fix:** Base colour ≈ (0.42, 0.55, 0.53). Keep the name so night lighting still finds it.

**9. The recess returns duplicate the end-block skins.**
- **Where:** `F_RET_E_Skin` against `F_N_E_Skin` and `F_RET_W_Skin` against `F_N_W_Skin`, 4.2 m² each, same-facing
  coplanar `MAT_BuffBrick` faces at the entrance recess returns, world ≈ (299.3, −381) and (291.3, −379), z 19.3–33.35.
- **Evidence:** It is invisible today because it is the same material, but it would shimmer if the brick ever gets a
  texture or UV-dependent shading.
- **Fix:** Drop the duplicated quads from `F_RET_*_Skin`, or from the end-block skin's return faces.

### Not defects (checked)

- Back-to-back coplanar faces between `M_BodyN`, `M_BodyM` and `M_BodyS` (≈550 m² each side) are internal, culled
  and hidden, and cost about 10 tris.
- `SIGN_1` carries a `(`-note because the plaque wording is illegible. The red "Posner Hall" signboard on the north
  lawn is a landscape item, not part of the hero.
- The 0.6 m roof steps between the bands are in the lidar and show as seams in Google 3D.
- The west 2nd-floor sills sit 0.37–0.6 m above the Kraus Campo grade. The ground floor is buried on that side.

## Summary

This is a faithful, well-placed model:
- The roof fit is excellent and the IoU shortfall is fully explained by neighbours and trees.
- The north front, with the column, arched entrance, bridge and trellis, is very close to the photos.
- The east and west upper storeys and the roof furniture match Street View and 3D.

One high-priority facade error needs fixing before export: 11 ground-floor windows on the southern half of Tech St,
where the real wall is blank except one narrow window and a door. Everything else is low-priority polish. All fixes
must stay out of the collider (1,313 tris of headroom).

## Fixes after review (export pass)

All in the re-runnable scripts (`src/massing.py`, `src/facades.py`); the .blend was rebuilt with
`facades.py` (which re-execs `massing.py`), then `hero.mjs verify --accept-iou`, `stats`, `export`, `pack --glass-id`.

| # | Defect | Fix |
|---|---|---|
| 1 (high) | 11 ground-floor windows on the blank southern half of Tech St | East ground-floor windows are generated only for G v > -323 (13 windows). The 11 bays south of that are solid brick from grade to the string course, except one narrow window (0.9 x 3.0 m, sill on the water table, v -327.95) and one flush door (1.0 x 2.3 m at grade 20.08, MullionSilver frame + CorniceGreen leaf, v -331.0), both on the nearest bay centres. Door leaf/frame are in the cm_collide=0 trellis/detail object. The water table now breaks around both doors (the SE service door too) with end faces. |
| 2 (medium) | Last window before the blank stretch is a wide twin light | The southernmost remaining window (v -321.83) is 1.75 m wide with a centre mullion (`F_E_F1W_0`). |
| 3 (low) | Ground-floor window widths | East north-part module 1.05 m (single light + transom); north end-block ground-floor windows 1.75 m. |
| 4 (low) | Missing brick banding | Not done: it needs a 10th material and the pack already merges into 8 meshes; left as is. |
| 5 (low) | Mechanical screen near-black | The screen ring (`M_MechScreenN/S/E/W`) and louvres now use MAT_WhitePanel (light, 0.1 metallic); louvre rows halved (10 -> 5, 0.64 m pitch). Lidar unchanged. |
| 6 (low) | Hall of the Arts interface | Deferred: needs the HotA hero integrated first (check from Kraus Campo toward the SW, then add an F_W_S 3rd-floor row if Posner brick shows). |
| 7 (low) | Fan stacks 0.5 m tall | `FANS` tops 45.3 -> 44.85; `model_max_z` now 44.87 (DSM 44.81 at the old worst cell). |
| 8 (low) | Skylight glass near white | MAT_SkylightGlass base colour (0.42, 0.55, 0.53), name kept. |
| 9 (low) | Duplicate faces at the recess returns | `F_RET_E_Skin` drops its start cap and `F_RET_W_Skin` its end cap (the ones coplanar with the end-block skins). |

UVs: every mesh in POSNER_HALL has box-projected UVs (1 unit = 1 m); `facades.py` now asserts this at the end (`uv_added: []`).

Re-verify (`hero/verify.json`): roof median 0.04 m, p95 0.28 m, iou_lidar 0.8186, iou_lidar_tolerant 0.8887 (waived,
reason as in NOTES.md: HotA wings, Tech St trees, SE dumpster enclosure, Posner Center terraces; masked IoU 0.980),
0 model-only cells, model max z 44.87. Gate ok; target miss only on IoU.

Budgets (`hero/stats.json`, `hero/pack.json`): 20,292 visual tris (20,282 after pack), 9 materials in 8 meshes /
9 primitives, SHADOW 324, COLLIDER 13,989 (was 14,687; no collapse decimation), 599.2 kB, pack ok, glass ids 107 open /
295 punched triangles.

Check renders (WORKBENCH, render lock held): Tech St blank stretch, Tech St north part, north front, roof, and the
three manifest viewpoints; no holes, door and narrow window read correctly.
