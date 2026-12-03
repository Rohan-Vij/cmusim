# Greek Quad house way/27630030 (Pi Kappa Alpha & Kappa Kappa Gamma): review

Independent review pass, 2026-12-03, by an agent that did not build the model. It replaces the earlier self-review
(kept in short at the end). Nothing in the .blend was changed: every Blender run was `-b` with no `save_mainfile`.

Evidence:
- `node scripts/hero.mjs verify greek_house_27630030` and `stats` on the current .blend (12:07). A plain `verify` fails
  the IoU gate (0.8017) and rewrites `hero/verify.json` without the waiver, so it was re-run straight away with
  `--accept-iou` and the manifest's waiver text; `verify.json` has `ok: true` and `iou_waiver` again.
- Fresh WORKBENCH renders of the current .blend in `renders/review/indep/` (top, 8 obliques, 8 eye-level views from
  `renders/review/multi.py`), `indep/cull/` (5 views with backface culling, to find flipped normals and holes) and
  `indep/match/` (`indep/match.py`: views placed at the Morewood Pl Street View pano, world headings 290 and 225, 75 deg).
- `indep/probe.py` / `probe.txt` (per object: materials, z range, non-manifold edges, `cm_collide`) and
  `indep/probe_doors.py` / `probe_doors.txt` (every door-sized opening's bottom against the DEM).
- Google imagery, looked at but never saved or traced, in one `render-lock.mjs` slot: satellite top-down
  (40.44548, -79.94152), Google 3D obliques from the W (heading 90) and from the E (heading 270), and the Street View
  pano tagged "1065 Morewood Pl" (Nov 2020) at headings 290 and 225.

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.03 m, p95 0.20 m over 257 cells, bias -0.03, 0 model-only cells. Model max 32.43 against DSM max 32.64. The worst cells (0.2-0.4 m) are on the 28.57 / 29.52 step line and the shed eaves (DSM smear). IoU tolerant 0.80 is waived for tree crowns; `src/lidar_only.py` accounts for every lidar-only cell. |
| Massing | 5 | The satellite top-down puts the four shed bays where the model has them. Offsets from the S bay: centre (+6, +14) m, NE (+16, +28) m, NW (+2, +34) m. All four measured in the image at the same 8.4-8.6 px/m. Google 3D from the W shows the light slatted screen on the NW bay's S face and the dark slats on the centre bay facing the courtyard. From the E it shows the dark slatted porch on the NE bay facing Morewood Pl. Two blocks with the split level, as modelled. |
| E face (Morewood Pl) | 3 | Many details match the pano: the two full-height slots on the S stair wall, the round galvanised exhaust hood, the precast band with the ribbon window under it, the two slots with window AC units and the boxed unit, the board-formed concrete E annex under the NE bay's light slab band and the red-stained board lean-to. Three mismatches show from the main viewpoint: the missing brick pier at the 1065 doors (defect 1), the lean-to doors (defect 2) and the NE-wing door position (defect 3). |
| S face | 3 | The S bay with its canopy, posts and glazed double door, and the S stack slots, come from Google 3D. Trees hide the rest of the face, so the window rhythm is assumed. The SE plant-room box is not confirmed (defect 6). |
| W / courtyard / N | 3 | Tree crowns screen these faces in every view. The porches under the shed eaves match Google 3D. The window grid (3 rows, about every third with an AC unit) is the house rhythm, not observed. |
| Roofs | 4 | Membrane flat roofs, metal shed roofs at 19.5 deg, metal coping on every edge, stack caps, hatch, vents and skylights. The skylight and vent positions are approximate, from the light boxes in the top-down. |
| Ground contact | 4 | Every skin runs below the DEM. The culled renders show no holes or slivers. All door bottoms are within ±0.15 m of local grade except the courtyard double door (defect 4). Every other opening the float probe flagged is a window sill 0.7-1.0 m up, which is correct. |
| Model quality (web) | 5 | 6,866 tris (budget 60k), 131 objects, 8 materials packed to 8 meshes, 233.6 KB. The material set is the same as greek_house_27630033 / 35 (`MAT_BrickRed`, `MAT_Concrete`, `MAT_DarkBronze`, `MAT_GlassDark`, `MAT_MetalPanel`, `MAT_RoofMembrane`, `MAT_WhitePanel`) plus `MAT_MetalRoof`. Glass is only `MAT_GlassDark`. SHADOW 288 / 3,000, COLLIDER 4,756 / 16,000. All 25 WINDOW_DETAIL / ROOF_DETAIL objects have `cm_collide = 0`. No flipped normals (culled views). No `SIGN_` panels: no Greek letters can be read anywhere, which is correct (see defect 7 for the address plate). |

## Lidar metrics (`hero.mjs verify`, with the vegetation waiver)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.03 m | <= 0.15 ✔ |
| roof_residual_p95_abs | 0.202 m | <= 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| iou_lidar_tolerant | 0.8017 | >= 0.97 ✘, waived (240 lidar-only cells: the big Quad tree W, the N, courtyard, SE and S trees, the E service yard, hedges) |

## Defects

### HIGH
None.

### MEDIUM
1. **Missing brick pier at the S block's E doors ("1065").** In Street View (pano "1065 Morewood Pl", heading 225),
   the two dark steel doors on the S block's E face are separated by a narrow brick pier, about 1.3 m wide and
   0.3-0.5 m proud. It runs from grade to the coping, and the round exhaust hood is mounted on its face. The model has
   both doors and the hood on one flat wall (`F_Body_S_E5_skin` / `F_Body_S_E5_detail`; door leaves at u 305.0,
   v 168.1-169.0 and v 170.6-171.5, z 19.67-21.85). Real doors are about 1.2 m N of the lean-to's N face, with the pier
   between them.
   Fix: add a brick pier at u 304.95 → about 305.35, v about 169.2-170.5, z 17.92-28.57, with a coping cap and
   `MAT_BrickRed`. Add it to the massing as well if the lidar allows; it is below the 1 m DSM resolution. Move the
   hood onto the pier's face and keep one door on each side. Each door reads as a single leaf of about 0.9 m.
   The `morewood-pl-e` viewpoint looks straight at this bay.

### LOW
2. **Lean-to doors (`M_Annex_SE`).** Street View (heading 225) shows a blank N face in red-stained board, with no door,
   and a single light-grey door on the E face. The model has a light door on the N face (`F_Annex_SE_N2_detail`,
   u 305.5-306.4, v 167.95) and dark double doors on the E face (`F_Annex_SE_E1_detail`, u 307.05, v 165.0-166.5).
   Fix: delete the N-face door and its opening. Make the E opening a single light-grey leaf (`MAT_MetalPanel`), about
   1.0 x 2.1 m, centred on the E face.
3. **NE-wing steel door position.** The model puts the door (`F_Body_S_E7_skin` / `_detail`, u 304.15,
   v 181.7-182.6) under the precast band and ribbon window, on the NE wing's E face. In Street View (heading 290) the
   door, with the wall pack above it, sits just N of that face, in the re-entrant corner with the slot wall (N block E
   face, u about 301.3, v about 183.5-184.5). The face under the ribbon window is plain brick with a downpipe.
   Fix: move the door and its wall pack to the corner, or leave the brick under the ribbon window blank.
4. **Courtyard glazed double door slightly buried.** `F_Body_N_S0_skin` / `_detail` (u 292.4-294.2, v 185.05): the
   bottom is at 19.87, local DEM 19.97-20.31, so the W leaf is up to 0.44 m below grade. The N block's ground floor is
   at about 20.5. Fix: raise the opening bottom to about 20.3, or add a 0.2 m concrete landing in front of it.
5. **Name split by block is inferred.** Pi Kappa Alpha (1063) is placed in the N block and Kappa Kappa Gamma (1065)
   in the S block. The evidence is the Google pin, the pano address tag and CMU's Fall 2024 polling list. Google Maps
   lists its "Kappa Kappa Gamma" place on Bayard Street, not Morewood, so KKG may no longer use 1065.
   Fix: none in the model. The manifest note should keep "inferred" and mention this.
6. **SE plant room not confirmed.** The `M_Canopy_S2` footprint (u 300.4-305.0, v 159.95-162.85, top 23.34) is built
   as a solid brick box to grade with louvres. NOTES listed it as a possible porch roof, balcony or low-wall top seen
   only on the lidar, and no view in this review confirms walls under it. Fix: accept, or check from the Forbes walk
   when foliage is off.
7. **Address plate "1065"** next to the S block's E door (Street View, heading 290) is the only readable lettering
   on the building. Optional: a flat `SIGN_1` panel (≤ 48 tris, `text` "1065") on `F_Body_S_E5` beside the N door at
   about z 21.6. Not needed for faithfulness at walking distance.
8. **Faces nobody can see** (S except the bay, W, courtyard, N): the window grid and AC pattern are assumed. Accept.

## Earlier self-review (same lane as the facades, before this pass)

It scored scale 5, massing 5, E face 4, S 3, W/court/N 3, roofs 4, ground 4 and quality 5. It found and fixed the
half-buried lower-level windows (the `auto_windows` local-grade check, 7,094 → 6,866 tris) and accepted the inferred
name split, the pseudo-random AC units and the schematic porch slats. This review re-checked the fix: no window
opening is below grade.

## Fixes after review (export pass, 2026-12-03)

All fixes are scripted in `src/massing.py` / `src/facades.py` (re-run `facades.py`, which re-execs the massing, rebuilds
every facade collection, box UVs 1 unit = 1 m on every mesh, verifies and saves).

| # | Severity | Fix |
|---|---|---|
| 1 | medium | Fixed. New massing stack `M_Pier_E` (u 304.90-305.35, v 169.2-170.5, grade to 28.67 = coping height), so the facade clipper skins it on three sides and the roof trim gives it a precast cap. The exhaust hood moved onto the pier's E face. The doors are now single 0.9 m leaves at v 168.05-168.95 and 170.75-171.65, each with its wall pack. |
| 2 | low | Fixed. Lean-to N face is blank boards with battens. The E face has one light-grey steel leaf (`MAT_MetalPanel`), 1.0 x 2.1 m, centred at v 165.65, sill on the highest local grade. |
| 3 | low | Fixed. The NE wing's E face under the ribbon window is plain brick. The steel door (0.9 m) and wall pack are in the re-entrant corner on the N block's E face at v 183.62-184.52; the first full-height slot now starts above the wall pack (z 22.47). |
| 4 | low | Fixed. Courtyard glazed door sill on the highest grade at the wall line and in front (z 20.36; the probe now gives gap +0.05 to +0.39), with a 1.2 m deep concrete landing down to the courtyard. |
| 5 | low | Manifest note keeps "inferred" and now mentions the Bayard Street KKG listing. |
| 6 | low | Accepted (plant room kept). |
| 7 | low | Done. `SIGN_1` (12 tris, `MAT_SignPanel`, sign node only) beside the N door at about z 21.2-21.4, `text` "1065". The runtime draws it with real font glyphs; nothing is modelled as strokes. |
| 8 | low | Accepted. |

Checks after the fixes: `indep/probe_doors.py` puts every door bottom within -0.06 to +0.05 m of grade at its jambs.
WORKBENCH views from the Morewood Pl pano positions are in `renders/review/after_fix/` (pier with hood between the
doors, blank lean-to N face, the corner door, the courtyard door).

| Metric | Value |
|---|---|
| verify (`--accept-iou`, same waiver) | ok: roof median 0.03 m, p95 0.202 m, IoU tolerant 0.8017 (waived), 0 model-only cells |
| stats | 6,904 tris in Blender (6,892 packed, sign node apart), SHADOW 300 / 3,000, COLLIDER 4,778 (no collapse) |
| pack (`--glass-id`) | ok: 236.6 KB, 8 meshes / 8 primitives, 8 materials, SIGN_1 "1065", glass 18 open / 134 punched |
| hideProcedural | none (no other OSM way under the model) |
