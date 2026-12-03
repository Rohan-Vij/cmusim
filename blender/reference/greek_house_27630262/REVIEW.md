# Greek Quad house way/27630262 (Alpha Sigma Phi, 5031 Forbes Ave): review

Independent review pass, 2026-12-03, by an agent that did not build the model. Nothing in the .blend was changed: every
Blender run was `-b` with no `save_mainfile`.

Evidence:
- `node scripts/hero.mjs verify greek_house_27630262 --accept-iou "<the facade pass's reason, unchanged>"` and `stats`
  on the current .blend. `hero/verify.json` is still `ok: true` with `iou_waiver`.
- Fresh WORKBENCH renders of the current .blend, made with `renders/review/multi.py` (top view, 8 obliques at 45° steps,
  9 eye-level views): `renders/review/indep/`. Six of those views were re-rendered with backface culling
  (`renders/review/indep/cull/`, `indep/cull.py`) to look for flipped normals.
- `renders/review/indep/probe.py`: material values, a per-object summary (tris, z range, materials, `cm_collide`,
  `text`), and the lowest vertices of each mesh island against the DEM (to find floating parts).
- Raw lidar above the wing roof (`src/pick.py 320.5 333 90.5 98.9 29.45 32 list`).
- Google imagery, looked at but never saved or traced, in one `render-lock.mjs` slot:
  - Street View, Forbes Ave "5032", Nov 2024 (40.444349, -79.941433), heading 350;
  - Street View, Forbes / Devon, Nov 2024 (40.444330, -79.941321), heading 320;
  - Street View, Devon Rd "1098", Nov 2020 (40.44462, -79.94112), heading 260;
  - Street View, Morewood Pl, Nov 2020 (40.444907, -79.941588), heading 160;
  - Street View, Forbes Ave "5031", Nov 2024 (40.444408, -79.941780), heading 40;
  - the satellite / 3D view from overhead.

Identity: the "ΑΣΦ" letters on the main S face are clear in the Nov 2024 Forbes panos, which confirms NOTES.md. The
Google pin still reads "Delta Gamma", the house's earlier occupant (CMU FSL history). Manifest name:
**"Alpha Sigma Phi House (Greek Quad)"**.

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.05 m, p95 0.18 m over 293 cells, bias -0.04, 0 model-only cells. Model max z 30.87 against DSM max 30.83 in the footprint. The worst cells are the E duct run's edge (u ~339, v ~105, +0.5-1.0 m in the 1 m DSM) and an unmodelled low unit on the wing roof (defect 2). |
| Massing | 5 | Matches the satellite view: the long block with end bays stepped 0.4 m N, the wing to Forbes with its widened S end, the wide chimney on the N side, the two brown mushroom fans near the wing junction, the small vent N of them, the white duct run along the E end, the NW annex and the E lean-to. |
| S faces (Forbes) | 4 | Window for window against both Nov 2024 Forbes panos. The main S face E part has 3 columns × 2 upper rows of white sliders with AC units in the E two; the "ΑΣΦ" `SIGN_1` sits between columns 2 and 3 over the dark storefront; the brick wing S end is blank; the 3-storey glazing slot is in the wing's brick SE return with the white wing E face (2 columns, AC units) N of it; the E terrace has a brick plinth and white pipe rail running past the E end wall. The W terrace, its stair down E toward the wing, and the dark flat canopy by the W door match the "5031" pano. The stair from the E court down to the Forbes path is missing (defect 3). |
| E end (Devon Rd) | 3 | Blank red brick with coping, as seen. But the narrow full-height glazed strip at its S end is not there in reality (defect 1). The security light is at the wrong corner (defect 4). The E lean-to is hidden by arborvitae in every pano, so it can't be checked. |
| N side (lot) | 4 | The Morewood Pl pano confirms: single / pair / single window columns in 3 rows each side of the proud brick chimney, one column on each end bay, AC units, the round exhaust vent and downspout near the NW bay, and the NW annex with the white door on its W face. The ground row W of the chimney differs a little (defect 5). The service door position is assumed. |
| W side | 3 | The W end column of windows (v 106.5) matches the NW pano. The wing W face is mirrored from the E face, which is not seen (trees, edge-on). The N concrete stair with rails beside the annex is not modelled (site item; NOTES lists it). |
| Roofs | 4 | Light grey membrane, dark metal coping on every parapet, the raised wing S parapet (29.85), round fan hoods, vent, E unit with louvres, chimney cap. Missing the low white unit on the wing roof (defect 2). |
| Ground contact | 5 | Every wall skin runs below the DEM. Door thresholds sit on their deck (`door()` puts the leaf at `Z_DECK_*`; the islands the probe flags at +0.35 m are the glazed panels at zs + 0.35). Terrace plinths reach the DEM. The wing E door at the slot foot is set at local grade + 0.05. The backface-culled renders show no holes. |
| Model quality (web) | 5 | 4,712 tris (budget 60k), 64 objects. Materials: 8 visual (`MAT_BrickRed`, `MAT_StuccoCream`, `MAT_RoofMembrane`, `MAT_MetalPanel`, `MAT_DarkBronze`, `MAT_WhitePanel`, `MAT_Concrete`, `MAT_GlassDark`), plus `MAT_SignPanel`, which is only on the sign node `SIGN_2`, so the visual pack stays at 8 meshes. Glass is only `MAT_GlassDark`. SHADOW 348 / 3,000 from the 25 massing objects; COLLIDER 3,649 / 16,000. Every detail collection has `cm_collide = 0`. No flipped normals. `SIGN_1` has `text` = "ΑΣΦ", and the runtime's hero default (sans, #f2f2f2, no background) will draw it pale on cream, as in reality. `SIGN_2` is a `(`-note and is not drawn. |

## Lidar metrics (`hero.mjs verify`, with the vegetation waiver)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.05 m | <= 0.15 ✔ |
| roof_residual_p95_abs | 0.18 m | <= 1.0 ✔ |
| iou_lidar_tolerant | 0.8156 | >= 0.95 gate ✘ (waived), >= 0.97 target ✘ |
| cells lidar-only > 1 m | 151 | trees, shrubs, rails, 4 DSM-only edge cells |
| cells model-only > 1 m | 0 | 0 ✔ |

The waiver holds. The lidar-only samples sit under the big street trees along Forbes S of the wing (u 316-334,
v 84-89) and the large tree W of the long block. Both are clearly crowns in every pano and in the satellite view,
and `src/lidar_only.py` classified the rest as shrubs and rails on the terraces. Nothing structural is missing from
the footprint.

## Prioritized defects

No HIGH defects. Nothing is mis-scaled or missing at the building scale, and the Forbes front matches Street View.

### MEDIUM

**1. The glazed strip at the S end of the E end wall is not real.**
- **Where:** `slot(W, W.s_at(99.35), W.s_at(99.85), 21.20, 28.60)` in `src/facades.py`, line 468 (E end section). The
  glass is in `F_E_End_skin` (`MAT_GlassDark`) and the bars in `F_E_End_detail`, on the E end wall u 342.25,
  v 99.35-99.85, z 21.2-28.6. World is about (356.7, -46.6).
- **Evidence:** In the Devon Rd pano (heading 260), the E wall is blank brick from corner to corner. The narrow
  glazed strip seen just left of its S corner is set back and lower, so it is the wing's E-face slot (u 334.2,
  v 90.9-91.5), visible past the corner. The Forbes / Devon pano (heading 320) also shows no glass near the E wall's
  S corner. The massing pass's note ("a narrow vertical glazed strip at its S end") was read from the same Devon pano.
- **Fix:** delete that `slot(...)` call so the E end is plain brick. Keep the wing's E slot.

### LOW

**2. A low rooftop unit on the wing roof is missing.**
- **Where:** wing roof at u 326.9-327.9, v 93.8-94.7 (world about (337.5, -45.5)).
- **Evidence:** In the raw lidar, 30+ points rise to 29.55-29.68 over the 29.34 membrane there. They cause the DSM
  worst cells (337/338, -45/-46) at +0.2-0.25 m. The satellite view shows a white box with a shadow at that spot,
  S of the two fans.
- **Fix:** add a `MAT_MetalPanel` box about 1.0 × 0.9 m, 29.30-29.70, at u 326.9-327.9, v 93.8-94.7, in
  `_ROOF_DETAIL` (`cm_collide = 0`).

**3. The stair from the E entrance court down to the Forbes lawn path is missing.**
- **Where:** next to the wing's SE corner, between the court (DEM ~20.1) and the Forbes path (~18.6). About
  u 334.5-337.5, v 89-90.5; approximate.
- **Evidence:** the satellite view shows a striped flight of steps just E of the wing's S end. The model's court and
  its approach are plain REF terrain, so the court reads as a slope.
- **Fix:** optional. Add a concrete `stair_u`-style flight (about 8 risers, 0.17 m) in `F_Terraces`, colliding.
  Otherwise leave it to the landscape spec for the Forbes frontage.

**4. The E end security light is on the wrong corner.**
- **Where:** in `src/facades.py` line 418, a `BRONZE` box on the S face E part at u 341.85, z 23.55-23.80.
- **Evidence:** the Devon Rd pano shows one wall light near the top of the E end wall at its N corner (about v 111,
  z ~28.8). No light is visible at the SE corner in either Forbes pano.
- **Fix:** move it to the E end wall at v ~110.8, z 28.6-28.9, on `F_E_End_detail`. Or drop it.

**5. The N side's ground row W of the chimney differs slightly.**
- **Where:** `F_N_Main_skin` / `F_N_Main_detail`, ground row (21.90-23.00) at u 316.6-321.2.
- **Evidence:** the Morewood Pl pano shows, from the chimney W: a single window under u 324.4, a single under the E
  member of the pair (u 321.2), and a wide 3-pane window at about u 318.3. Nothing is under u 316.6, where the round
  vent is. The model has the wide window at u 321.2 and a single at u 316.6.
- **Fix:** optional. Move the wide ground window to u ~318.3, put a single at u 321.2, and drop the ground window at
  u 316.6. NOTES already gives the N columns as ±0.4 m.

**6. The wing W face and the E lean-to are assumed.** The wing W face mirrors the E face, and no pano shows it
(trees, edge-on). The E lean-to is lidar-only (arborvitae). There is nothing to fix without imagery. Keep the
manifest note that says so.

**7. `MAT_BrickRed` tone (shared).** Linear (0.45, 0.20, 0.15) reads pink-brown. The Forbes panos show a slightly
more orange red-brown. Don't change it in this lane: about 10 heroes share the name and value.

## Defects as JSON (for the export pass)

```json
[
  {"severity": "medium", "what": "Phantom full-height glazed strip at the S end of the E end wall; the real E wall is blank brick (the strip in the Devon Rd pano is the wing's E slot seen past the corner)", "where": "src/facades.py line 468 slot(W, W.s_at(99.35), W.s_at(99.85), 21.20, 28.60); F_E_End_skin glass + F_E_End_detail bars, u 342.25 v 99.35-99.85 z 21.2-28.6", "fix": "delete the slot() call; keep the wing E slot"},
  {"severity": "low", "what": "Low white rooftop unit on the wing roof not modelled (lidar points 29.55-29.68 over the 29.34 membrane; satellite white box S of the fans)", "where": "wing roof u 326.9-327.9, v 93.8-94.7 (world ~337.5, -45.5)", "fix": "MAT_MetalPanel box 29.30-29.70 in _ROOF_DETAIL, cm_collide=0"},
  {"severity": "low", "what": "Stair from the E entrance court down to the Forbes lawn path missing (satellite); court reads as a terrain slope", "where": "beside the wing SE corner, approx u 334.5-337.5, v 89-90.5, court ~20.1 to path ~18.6", "fix": "optional ~8-riser concrete flight in F_Terraces (colliding), or leave to the landscape spec"},
  {"severity": "low", "what": "Security light on the S face at the SE corner; the real one is high on the E end wall at its N corner", "where": "src/facades.py line 418, BRONZE box u 341.85 z 23.55-23.80", "fix": "move to E end wall v ~110.8 z 28.6-28.9 (F_E_End_detail) or drop"},
  {"severity": "low", "what": "N side ground row W of the chimney: real has a single under u 324.4, a single at u 321.2 and a wide 3-pane at ~318.3, none at 316.6 (vent)", "where": "F_N_Main_skin / F_N_Main_detail ground row 21.90-23.00, u 316.6-321.2", "fix": "optional: wide window to u ~318.3, single at 321.2, drop the one at 316.6"},
  {"severity": "low", "what": "Wing W face (mirrored) and E lean-to (lidar only) are assumed", "where": "F_WingW_N_skin, F_WingW_S_skin, M_LeanTo_E", "fix": "none; keep the manifest note"},
  {"severity": "low", "what": "MAT_BrickRed reads pink-brown vs the real orange red-brown", "where": "MAT_BrickRed (0.45, 0.20, 0.15), shared by ~10 heroes", "fix": "none in this lane; global palette pass"}
]
```

## Notes for export / integrate

- `public/models/greek_house_27630262.glb` and `data/heroes/greek_house_27630262.json` don't exist yet, so
  `tree_hero_clash.py --hero greek_house_27630262` can't run until export and manifest are done. Expect clashes from
  the big Forbes street trees S of the wing (crowns to z 33 over u 316-334, v 84-89) and the tree W of the long block.
  Then run `tree_hero_clash.py --hero greek_house_27630262 --fix`, `build_landscape.py`, re-check, and commit the tree
  fix (task notes).
- Manifest name: "Alpha Sigma Phi House (Greek Quad)". Sources: the CMU FSL history page and the CMU Greek Quad
  housing page (NOTES.md).

## Fixes after review

All fixes are in `src/facades.py` (re-runnable; re-run 2026-12-03, saves the .blend). Check renders, headless, under the
render lock: `renders/review/fix/e_end.png`, `north.png`, `wing_roof.png`.

1. **Medium, fixed:** the phantom glazed strip at the S end of the E end wall is gone (the `slot()` call on `E_End` was
   removed). The E end is plain brick. The wing's E-face slot is unchanged.
2. **Low, fixed:** the low white rooftop unit on the wing roof is modelled as a `MAT_MetalPanel` box at u 326.9-327.9,
   v 93.8-94.7, z 29.30-29.70, in `F_Roof_detail` (`_ROOF_DETAIL`, `cm_collide = 0`). Roof p95 dropped from 0.18 to 0.17.
3. **Low, not fixed:** the stair from the E court down to the Forbes path. The DEM there is flat at 18.6-18.7 m over
   u 334.5-337.5, v 89-90.5, and the court at v 92.5 reads only 19.2, so a 1.5 m flight at an approximate position
   would stand proud of the terrain. Left to the landscape spec.
4. **Low, fixed:** the security light moved from the S face's SE corner to high on the E end wall at its N corner
   (v 110.8, z 28.60-28.90, `F_E_End_detail`).
5. **Low, fixed:** the N side ground row W of the chimney now has a single under u 324.4, a single at u 321.2 and a wide
   (1.7 m) 3-pane window at u 318.3; no ground window under u 319.8 or u 316.6 (the vent). The upper rows are unchanged.
6. **Low, no change:** the wing W face (mirrored) and the E lean-to stay assumed; the manifest says so.
7. **Low, no change:** `MAT_BrickRed` is shared, left for a global palette pass.

Re-verify (`hero.mjs verify --accept-iou "<the facade pass's reason, unchanged>"`): `ok: true`, roof residual median
0.05 m, p95 0.17 m, tolerant IoU 0.8156 (waived, the 151 lidar-only cells are trees, shrubs and rails), 0 model-only
cells. Stats: 4,634 visual triangles, 9 materials (incl. `MAT_SignPanel` on `SIGN_2` only), shadow proxy 348 tris,
collider 3,628 tris (not collapsed), glass naming and signs ok.
