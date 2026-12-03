# 5035 Forbes Ave garage court (OSM way/27630242): review

Independent review pass, 2026-12-03, by an agent that did not build the model. Nothing in the .blend was changed: every
Blender run was `-b` with no `save_mainfile`.

Evidence:
- `node scripts/hero.mjs verify greek_house_27630242 --accept-iou "<the facade pass's reason, unchanged>"` and `stats`
  on the current .blend. `hero/verify.json` is still `ok: true` with `iou_waiver`; `hero/stats.json` is `ok: true`.
- Fresh WORKBENCH renders of the current .blend with `renders/review/multi.py` (top view, 8 obliques at 45° steps,
  9 eye-level views at court / lot / street level): `renders/review/indep/`. Six of them were re-rendered with backface
  culling (`renders/review/indep/cull/`, `indep/cull.py`) to look for flipped normals.
- `renders/review/indep/probe.py`: material values, a per-object summary (tris, z range, materials, `cm_collide`,
  `text`) and the lowest vertices of each mesh island against the DEM.
- DEM sampling across the court, the terrace top and the terrace edges (scratch scripts, numbers below).
- Google imagery, looked at but never saved or traced, in one `render-lock.mjs` slot:
  - satellite top-down over the court (the "5035" address label sits on the S bar's roof; three dumpsters in the court);
  - Street View, Morewood Pl court mouth, Nov 2020 (40.444988, -79.941533), heading 85 (wide) and 100 (zoomed);
  - Street View, Morewood Pl N of the N bar, Nov 2020 (40.445073, -79.941485), heading 130;
  - Street View, Delta Gamma / Alpha Sigma Phi lot, Nov 2020 (40.444907, -79.941588), heading 75;
  - Street View, Devon Rd "1091", Nov 2020 (40.444865, -79.940977), headings 250 and 285.

Identity: NOTES.md is right. This is not a chapter house, whatever the workflow note expected. It is a one-storey
brick garage court with cream sectional garage doors and steel man-doors, and the satellite view labels it "5035". No
signage names it. Manifest name: **"5035 Forbes Ave Garages (Greek Quad)"**. It sits inside the CMU Greek Quad
block, so the manifest can keep the default `cmu` (true), with a note that ownership comes from its location, not from
a document. One correction to NOTES.md: way/27630262 (S of the lot) is now Alpha Sigma Phi's house, not Delta Gamma's
(see `data/heroes/greek_house_27630262.json`).

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.03 m, p95 0.08 m over 74 cells, bias -0.03. Model max z 26.77 (pier cap). The IoU waiver holds. The terrace top and the bermed N bar roof are at the DEM, so most of the outline counts as "ground" in the check. Most lidar-only cells are crowns over the terrace and the hill. The 5 model-only cells are the real N fascia over a DEM smeared up by the berm. |
| Massing | 4 | Matches the satellite view and the panos: the U open to Morewood Pl, two 24.4 m bars facing across a 11.25 m court, the court ending at the terrace's tall concrete wall, the narrow brick pier at the S bar's SE corner and the concrete block with a door beyond it. The pier may be about 0.4 m too wide on its W face (defect 4). |
| Court faces | 4 | Both faces match the panos door for door. The N bar's module (man-door, garage, brick pier, garage, man-door), the 3.66 m brick bay with its white placard, and the last garage near the E end all line up in the heading-85 and heading-100 panos. The S bar's E two thirds match the heading-130 pano. The cream band, the W-end band block and the wall-pack lamp with conduit are right. The band's lower edge sits about 0.2 m high (defect 3). The S bar's W third is hidden by the shrub in every pano, so it is assumed. |
| Court E end | 4 | The heading-130 pano confirms, from the N: man-door, man-door, garage, garage, brick base, and cast concrete from the door heads up to the terrace coping with the hedge above. The 5th door (behind the dumpster) is assumed. Black fence posts show above the concrete behind the N bar's E end in the heading-100 pano, so the fence is plausible. |
| Outer faces | 5 | The S bar's S face and W end are blank brick with a thin light coping, as in the lot pano. The N bar's W end has brick and the projecting cream band block, as in the court-mouth pano. The terrace W face is a concrete block with a dark steel door and an electrical box, with the brick pier rising above the S bar coping. |
| Roofs / terrace | 3 | The plain dark membrane roofs and copings are right. But the terrace's green top (23.68) is coplanar with the DEM (23.6-23.7). In the sim the terrain will poke through it and z-fight with it (defect 2). From Devon Rd the real terrace is a lawn with shrubs and a hedge, sloping up to the sidewalk curb. The flat green top is a fair stand-in once the terrain sits under it. |
| Ground contact | 2 | The model itself is right: skins run below grade, and door leaves sit on the 19.65-19.9 court slab. But the sim terrain comes from the same 1 m DEM, which smears the bermed N bar into a 0.5-1.1 m ridge along its court face (and 0.5-0.7 m at the court's E corners). As things stand, the bottom of every N bar door is buried in every court view (`indep/court_n.png`, `mouth.png`, `court_e.png`). The court is flat asphalt in every pano. Fix at integrate with a terrain patch (defect 1). |
| Model quality (web) | 5 | 4,632 tris (budget 60k), 30 mesh objects, 6 materials (`MAT_BrickRed`, `MAT_Concrete`, `MAT_RoofMembrane`, `MAT_GreenRoof`, `MAT_GarageDoorCream`, `MAT_MetalDark`). No glass. SHADOW 208 / 3,000 from the 16 massing objects; COLLIDER 3,650 / 16,000. Every `TRIM_DETAIL` object has `cm_collide = 0`. The culled renders show no holes, so there are no flipped normals. No `SIGN_`: the placards can't be read in any pano, which is correct. |

## Lidar metrics (`hero.mjs verify`, with the waiver)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.03 m | <= 0.15 ✔ |
| roof_residual_p95_abs | 0.08 m | <= 1.0 ✔ |
| iou_lidar_tolerant | 0.365 | >= 0.95 gate ✘ (waived), >= 0.97 target ✘ |
| cells lidar-only > 1 m | 630 | crowns over the terrace / hill / Morewood Pl, the NW-corner shrub, DSM smear |
| cells model-only > 1 m | 5 | N bar S fascia; raw points 23.05-23.37 over a DEM smeared to ~21 (target ✘, explained) |

Both target misses are explained by the site (a garage court at grade with an earth terrace), not by the model.

## Prioritized defects

### HIGH

**1. The sim terrain buries the bottom of the N bar's doors (DEM smear along the bermed bar).**
- **Where:** the court, u 312.6-340.25, v 134.65-145.90 (grid G). DEM nodes inside it: 311, of which 16 are over 19.95.
  The worst are on the N face line: 20.75 at (u 336.8, v 145.9), 20.61 at (326.9, 145.8), 20.54 at (339.0, 145.8),
  20.52 at (314.9, 145.9). Bilinear DEM 0.3 m in front of the N face: 19.9-20.1, and at the face 20.6-20.8. At the E
  corners: 20.2-20.4 (S bar, u 336-339) and 20.3-21.3 (court E wall, u 341).
- **Evidence:** every court render (`indep/court_n.png`, `indep/mouth.png`, `indep/court_e.png`, `indep/obl045.png`)
  shows a terrain ridge over the bottom 0.3-1.0 m of the N bar's doors. All three Morewood Pl panos show a flat
  asphalt court at door-sill level.
- **Fix:** this is not a model change. At integrate, add a patch to `data/terrain_patches.json`, a shared file outside
  this lane:
  `{"id": "greek_house_27630242_court", "note": "5035 Forbes Ave garage court: flat asphalt at the door sills; the 1 m DEM smears the bermed N bar (and the terrace wall) into a 0.5-1.1 m ridge along the court faces. Polygon = the court plus 1 m into both bars and the terrace (solid massing hides the step).", "mode": "min", "z": 19.75, "polygon": [[338.46, -5.58], [366.05, -17.98], [371.48, -5.90], [343.89, 6.50]]}`
  (u 311.0-341.25, v 133.65-146.90). Then run `build_terrain.py` and re-shoot an eye-level court view. "min" never
  raises the lower W end of the court (19.2-19.5 at Morewood Pl).

### MEDIUM

**2. The terrace's green top is coplanar with the terrain (poke-through and z-fighting).**
- **Where:** `M_Terrace` top face (`MAT_GreenRoof`, z 23.68), u 337-351, v 122.45-149 minus the court notch. DEM nodes
  inside: 336. 69 are above the top (up to +1.87 m, under the shrubs), 75 are within 0.05 above to 0.10 below it,
  and 192 are lower.
- **Evidence:** `indep/top.png`, `indep/obl045.png`, `indep/obl225.png` and `indep/devon_e.png` show grey terrain
  islands through the green. In the sim the near-coplanar 22 % will flicker.
- **Fix:** at integrate, add a second patch:
  `{"id": "greek_house_27630242_terrace", "note": "Terrace behind the garage court: keep the terrain just under the model's lawn top (23.68); the DEM is smeared up by the shrubs and is coplanar elsewhere.", "mode": "min", "z": 23.55, "polygon": [[358.39, -26.11], [370.07, -31.36], [380.44, -8.28], [368.76, -3.03]]}`
  (u 337.6-350.4, v 123.1-148.4, inside the terrace walls). Leave the model as it is. The lawn slope up to Devon Rd
  outside the polygon is real. Alternative inside the lane: give the top face a separate material and lower it
  2-3 cm. The patch is cleaner.

### LOW

**3. The band's lower edge is about 0.2 m high, so the garage heads sit too far below it.**
- **Where:** `F_BarN_Court_skin` / `F_BarS_Court_skin` band from 22.35 / 22.30 (and `M_Bar_N_Fascia_S`,
  `M_Bar_S_Coping_N` z min), garage doors 2.40 high from about 19.65.
- **Evidence:** in the court-mouth panos (headings 85 and 100), measured against the 2.13 m man-door, the brick over the
  man-door heads is about 0.3 m and the garage heads almost touch the band. That puts the band bottom at about
  22.1-22.15. The model has 0.57 m of brick over the man-doors and 0.30 m over the garages.
- **Fix:** optional. Lower the band bottom on both court faces to about 22.15 and keep the top at the lidar value
  (23.22 / 23.28). Re-run verify: the fascia strips are massing.

**4. The SE brick pier may be too wide.**
- **Where:** `M_Pier_SE`, u 337.00-338.60, v 126.00-127.30, top 26.75 (cap in `F_Roof_detail`).
- **Evidence:** in the lot pano (heading 75) the pier's W face looks narrower than the 1.0 m steel door next to it
  (about 0.85 m). The model's W face spans 1.3 m. The lidar footprint (v 126.0-127.96) includes the cap overhang and
  the smear.
- **Fix:** optional. Trim to about v 126.2-127.1. The height is right.

**5. The terrace-edge fence does not collide.**
- **Where:** `F_Fence_detail` (`cm_collide = 0`), on the court E wall coping at 24.57-25.82.
- **Evidence:** the collider has the terrace and the 0.4 m parapets, but a player on the terrace can step over the
  parapet into a 4.9 m drop to the court. The real picket fence is the barrier.
- **Fix:** optional. Add one plain colliding box per run (0.05 m × 1.2 m) under the fence in `ROOFS`. Or leave it.

**6. Assumed parts (no imagery).** The S bar's W third of the court face (point-symmetric with the N bar; hidden by the
planter shrub), the 5th door of the court E end (behind the dumpster), and the N bar's N face (buried). Nothing to
fix. Keep a manifest note.

**7. Notes for integrate (not model defects).**
- Run `pipeline/tree_hero_clash.py --hero greek_house_27630242 --fix` as the workflow says. Keep the real terrace
  trees and the planter shrubs at the court mouth (u 312-315, v 135.7-137.5). Shrink or remove only crowns whose trunk
  is inside a bar.
- Suggested viewpoints: court mouth on Morewood Pl (x 334.8, y 3.4, heading 114, pitch 4); lot S of the S bar
  (x 349.0, y -28.6, heading about 85, pitch 8).
- Dumpsters, planters and the terrace hedge belong to landscape.

## Defects as JSON (for the export pass)

```json
[
  {"severity": "high", "what": "Sim terrain (same 1 m DEM) buries the bottom 0.3-1.0 m of the N bar's court doors and the court's E corners: DEM smear of the bermed bar, 20.5-20.75 on the N face line vs the 19.65-19.9 asphalt slab", "where": "court u 312.6-340.25, v 134.65-145.90 (world polygon [[338.46,-5.58],[366.05,-17.98],[371.48,-5.90],[343.89,6.50]] incl. 1 m into the bars/terrace)", "fix": "at integrate: data/terrain_patches.json patch greek_house_27630242_court, mode min, z 19.75, that polygon; rebuild terrain; no model change"},
  {"severity": "medium", "what": "Terrace green top (M_Terrace, 23.68) is coplanar with the DEM: 69/336 nodes poke through (up to +1.87 m), 75 within 10 cm (z-fight)", "where": "M_Terrace top face, u 337-351, v 122.45-149 minus court notch", "fix": "at integrate: terrain patch greek_house_27630242_terrace, mode min, z 23.55, polygon [[358.39,-26.11],[370.07,-31.36],[380.44,-8.28],[368.76,-3.03]]; model unchanged"},
  {"severity": "low", "what": "Court-face band bottom ~0.2 m high: real band starts ~0.3 m over the man-door heads with garage heads almost touching it", "where": "F_BarN_Court_skin / F_BarS_Court_skin band 22.35 / 22.30; M_Bar_N_Fascia_S, M_Bar_S_Coping_N z min", "fix": "optional: lower band bottom to ~22.15, keep lidar tops 23.22 / 23.28; re-verify"},
  {"severity": "low", "what": "SE brick pier looks ~0.4 m too wide on its W face (narrower than the 1.0 m door beside it in the lot pano)", "where": "M_Pier_SE u 337.00-338.60, v 126.00-127.30", "fix": "optional: trim to v ~126.2-127.1, keep height 26.75"},
  {"severity": "low", "what": "Fence on the court E wall coping is detail-only; a player can step off the terrace into a 4.9 m drop", "where": "F_Fence_detail (cm_collide 0), z 24.57-25.82", "fix": "optional: thin colliding box under each fence run in ROOFS"},
  {"severity": "low", "what": "Assumed (no imagery): S bar court face W third, 5th door of the court E end, buried N bar N face", "where": "F_BarS_Court_skin u 312.6-321, F_CourtE_skin v ~135.5, F_BarN_N_skin", "fix": "none; keep the manifest note"}
]
```

## Fixes after review (export pass)

Scripted in `src/massing.py` and `src/facades.py` (re-run `facades.py`, which re-runs the massing); renders in
`renders/export/` (court_n_nt, court_s_nt, mouth_nt, lot_s_nt; terrain hidden).

- **HIGH 1 (court buried by the DEM ridge)** and **MEDIUM 2 (terrace lawn z-fights the DEM):** not model defects, and
  `data/terrain_patches.json` is outside this lane. Both patches are in the manifest as `terrainPatchNeeded`
  (`greek_house_27630242_court`, min 19.75, and `greek_house_27630242_terrace`, min 23.55, with the review's polygons,
  checked against grid G: u 311.0-341.25 / v 133.65-146.9 and u 337.6-350.4 / v 123.1-148.4). Integrate copies them into
  `data/terrain_patches.json` and rebuilds the terrain. Model side: door sills are now clamped to at most
  FLOOR + 0.08 + 0.02 = 19.75 (was up to 19.97 where the smeared DEM 1.6 m out is high), so every sill meets the patched
  court (sills 19.67-19.75).
- **LOW 3 (band too high):** the court fascia band's underside is `BAND_Z0` = 22.18 on both bars (was 22.30 / 22.35),
  including the massing coping / fascia rings; tops unchanged (23.22 / 23.28). Garage heads are now at 22.07-22.15 and
  man-door heads at 21.80-21.88, so about 0.3 m of brick over the man-doors and 3-11 cm under the band over the garages. The
  court E end keeps its brick / concrete split at 22.30 (`FASCIA_E`). Two lamps moved off door heads onto brick piers: the
  S bar's E lamp to the 0.34 m pier between its first man-door and garage, and the N bar's E lamp to the 0.40 m pier W of
  the last garage.
- **LOW 4 (pier too wide):** `M_Pier_SE` trimmed to v 126.20-127.10 (0.9 m; cap 1.0 m), height 26.75 unchanged; the terrace
  W face now starts at v 126.20.
- **LOW 5 (fence does not collide):** left open. The kit has no collider-only objects, and a colliding panel under the
  pickets would render as a solid plate. The terrace hedge (landscape) is the better barrier. Noted in the manifest.
- **LOW 6 (assumed parts):** noted in the manifest.
- NOTES.md / script comments: the S neighbour way/27630262 is Alpha Sigma Phi's house (Delta Gamma's until 2021).

After the fixes: `hero.mjs verify` ok with the facade pass's IoU waiver: iou_lidar_tolerant 0.365, roof median 0.03 m,
p95 0.08 m, 5 model-only cells (unchanged). `hero.mjs stats` ok: 4,550 tris, 6 materials, no glass, SHADOW 208 tris,
COLLIDER 3,646 tris (no collapse). Packed glb 160.9 kB, 6 primitives. The hatching at the pier's SW corner in the
workbench lot render was already in the review's `indep/lot_s.png` (shadow / cavity shading, not geometry).
