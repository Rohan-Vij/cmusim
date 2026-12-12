# Langley Hall: independent fidelity review

**Round 1**, 2026-12-12. I did not build this model and did not change the .blend. Every probe ran in Blender `-b`
without saving. The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `langley_hall`).

Plan frame (NOTES.md, TH 42.9°): `u = x cos + y sin` (+u NE, Ruskin Ave), `v = −x sin + y cos` (+v NW, toward Crawford).
Model: `LANGLEY_HALL` in `blender/langley_hall.blend`, 117 mesh objects, 10,024 tris, 16 materials, no `SIGN_*`.

Evidence:
- `hero.mjs stats` and `hero.mjs verify`, re-run now. I ran verify with the builder's waiver text unchanged, so
  `hero/verify.json` holds the same metrics, with `ok: true` and the waiver.
- `renders/review/audit.py` → `audit.txt`. It checks per-object extents against the DEM, massing manifoldness,
  degenerate faces, buried glass and coplanar faces across objects, and classifies the lidar-only cells
  (`review_lidar_only.json`). It is adapted from the Bellefield Hall review.
- `renders/review/coplanar_detail.py` and `probe.py`: they list the faces behind the coplanar pairs, plus the soffit
  normals, the strip pane z-bands, the canopy column positions and the bridge window positions.
- `renders/review/collider_walk.py` → `collider_walk.txt`. It builds `COLLIDER_LANGLEY_HALL` in memory with
  `kit.proxies.build_all` and profiles floor height and knee-height rays along walk lines to every door.
- Headless WORKBENCH renders in `renders/review/` (`multi.py`): `top`, `obl000…obl315`, `ne_front`, `ne_south`,
  `ne_north`, `bridge`, `svc_drive`, `court`, `canopy`, `w_entrance`, `w_lawn`, `wingA_n`, `sw_bar`, `roof`, `roofw`.
  Under WORKBENCH studio light, downward faces (the bridge soffit and the canopy underside) render near-black. Both
  are `MAT_WhitePanel` with normals facing down (checked), so this is a lighting artifact and not a defect.
- Google Maps 3D, viewed only, nothing saved: top-down, plus obliques looking SW (225h, the Ruskin Ave face), NE (45h,
  the SW face, wings, court and vaults) and NW (315h, the bridge greenhouse, SE penthouse and the original greenhouse).
  I did not take all 8 Google headings; these three plus the top-down cover every face.
- Street View, viewed only: 165 Ruskin Ave (Aug 2021, NE face head-on), 137 Ruskin Ave (Aug 2021, bridge and service
  drive), 142 Tennyson Ave (Sep 2022, wing A W face, mostly hidden by trees), 148 Tennyson Ave (Sep 2022, the court
  walk and the canopy entrance).
- Wikipedia "Clapp/Langley/Crawford Complex": 1959–61, International Style, the 20 Jan 1977 explosion, rebuilt 1982;
  Biological Sciences on floors 1, 2, 3 and 5; the greenhouse on the 6th; the 2011 rooftop greenhouse. These match
  NOTES.md.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.06 m, p95 0.25 m, bias −0.036, 0 model-only cells. Model max 36.8 against DSM max 38.9 (stacks). The tolerant IoU of 0.761 misses the target only because of neighbours and trees. My audit puts all 885 lidar-only cells in the 6 m ring and **0 inside the outline**: Life Science Annex 220, Clapp 95, Crawford 79, multi-return trees 279, crowns >14 m 51, DSM-only 33, low <4 m 71, solid >4 m 57. The "solid" cells are the Ruskin Ave street-tree crowns 1–6 m off the NE wall (5–13 m high) and lawn trees W of wing A. The waiver stands. The worst cells are edge cells of rooftop plant (≤ 1.9 m, e.g. the N penthouse step at v 625.4). |
| Massing | 4 | Google 3D agrees: the 69 m bar with the long original greenhouse (gable, ridge along v), four exhaust stacks on the NE band, the L-shaped SE penthouse, the N penthouse cluster, the 3-storey metal-panel bridge set back from both buildings with its 2011 glass greenhouse on top, wing A with rust AHUs and its W bump, wing B with the white box, and the teal vault. Two simplifications: the canopy roof is a flat mono-pitch slab, but Google shows a second, smaller curved teal roof (defect 4). The exhaust stacks are boxes, but Google shows large white curved hoods (defect 8). |
| NE front (Ruskin Ave) | 3 | Matches SV: buff limestone panels, 1-window strips, aluminium ribbed shafts with joints, 3 / 2 / 3 strip groups around the middle shafts, louvre band over a pink aggregate plinth, dark fascia. But the strip rhythm has one storey too many: 5 × (navy + grey) where SV shows 4 storeys plus a top spandrel (defect 1). The shafts stop under a continuous fascia and run down through the louvre band, where the real ones rise through the fascia and stand on the band (defect 2). The basement band has no windows (defect 5). |
| Bridge | 4 | A grey metal-panel box with 3 window rows, blank panel rows above (with a louvre), the glass greenhouse on top, open underneath with the service drive. It matches 137 Ruskin Ave SV. It has 10 windows per row where SV shows ~12, closer to a ribbon (defect 7). |
| SW face, wings, court | 4 | The SW-face strips (14 at 3.5 m pitch, no shafts) match the Google 45h oblique. Wing A is blank limestone on a pink base, as SV and Google show. The court entrance (white canopy on white posts, dark storefront, set between wing A's blank N face and the bar) matches 148 Tennyson Ave SV. It shares the strip-rhythm defect 1 above the lower roofs. |
| Roofs | 4 | Membrane, light NE band, greenhouse frames, penthouse louvres and roof doors are all present. Fans and canopy are simplified (defects 4 and 8). |
| Entrances & street | 4 | The collider walks pass. Court entrance: level approach (rises ≤ 0.01 m), the 1.5 m off-axis walk stops at the storefront (v 633.41). The W bump entrance: grade 14.05, then 3 risers of 0.24 / 0.24 / 0.24 onto the 15.00 landing, then the door; the rails are `cm_collide = 0`. Wing A N door: 0.19 + 0.28 onto 15.00. Service door: sill 11.86 against grade 11.83, flush. The walk from Tennyson into the court is clear. But the middle canopy column stands right on the door axis, 5 m in front of the doors (defect 3). The W bump entrance itself could not be confirmed: trees hide it in the 142 Tennyson SV. |
| Ground contact | 5 | Every skin runs 0.3–0.4 m under the DEM and the massing 1.0–4.3 m under. No buried glass (audit BURIED: none). Steps and rails meet the grade within 0.05 m. The bridge soffit at 15.0 leaves 3.2–3.8 m clear over the drive. |
| Model quality (web) | 4 | 10,024 / 60k tris. All 50 massing volumes are closed with positive volume. 0 degenerate faces. Glass naming is ok, SHADOW 656 / 3,000, COLLIDER 4,858 / 16,000. Problems: two visible near-coplanar pairs will z-fight at distance (defect 6). The other coplanar hits in the audit are hidden: downward bottom faces at 30.75 inside the deck, false positives of the rotated bbox test, and same-material parapet/wall seams. 16 materials sits in the normal range for heroes (pack regroups to ≤ 8 meshes). |
| Signage | 5 | No legible building lettering on any face in SV, so no `SIGN_*` is correct. The small post sign in the court belongs to the landscape hand-off. |

## Lidar metrics (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.7614 | ≥ 0.97 ✘ (waived; gate passes with `--accept-iou`, 0 lidar-only cells inside the outline) |
| roof_residual_median_abs | 0.06 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.25 m | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| iou_osm | 0.9464 | — |

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The window strips have one storey too many: 5 × (navy + grey) where the real building has 4 storeys plus a top spandrel.**
- **Where:** `F_Bar_NE` (`MAT_SpandrelGlassNavy` at 15.0–16.2, 17.9–19.1, 20.8–22.0, 23.7–24.9, 26.6–27.8;
  `MAT_GlassGrey` at 16.2–17.9 … 27.8–29.5, 14 strips each), its transoms/frames in `D_Bar_NE`, and the same rhythm on
  `F_Bar_SW` / `D_Bar_SW` (u −380.9, v 599–644.5).
- **Evidence:** in SV at 165 Ruskin Ave (Aug 2021), every strip reads bottom to top as **9** alternating panes: dark
  spandrel, vision, dark, vision, dark, vision, dark, vision, dark. The vision panes are the ones with blinds and lights
  behind them. That is 4 storeys of (spandrel + vision) with a dark spandrel under the fascia, and dark at both ends.
  The model has 10 panes, ending in a grey vision pane at 27.8–29.5. Wikipedia's floors fit this: floor 1 is the
  plinth / louvre-band level on Ruskin (≈ 11–14.9), floors 2–5 are the four strip storeys, and the 6th is the
  penthouse / greenhouse. The model reads as 5 storeys over the plinth, 7 levels in all. At the bottom storey the
  spandrel : vision height ratio in SV is about 0.43 : 0.57.
- **Fix:** in `facades.py`, use 4 storeys from 15.0 at ≈ 3.45 m: spandrel 15.00–16.45, vision 16.45–18.45; spandrel
  18.45–19.90, vision 19.90–21.90; spandrel 21.90–23.35, vision 23.35–25.35; spandrel 25.35–26.80, vision 26.80–28.80;
  then a top navy spandrel 28.80–29.50 under the fascia. Move the transoms with them. On the SW face, keep the rule
  "start at the first storey fully above the lower roof" with the new levels. The triangle count goes down slightly.

**2. The NE shafts end at the wrong places: they stop under a continuous fascia and run down through the louvre band.**
- **Where:** `M_Shaft_1..6` (u −363.0..−361.95, z ground→29.8, centres v 579.5 / 593.0 / 606.0 / 616.2 / 629.8 / 643.2),
  `F_Shafts_Base` (dark, z 11.6–14.95), `D_Shafts` (14.95–29.75), and `M_Bar_Fascia` / `F_Fascia` (u to −361.85,
  29.8–32.76), which run unbroken over the shafts.
- **Evidence:** in SV at 165 Ruskin Ave the ribbed aluminium shafts rise **through** the dark fascia band. Their tops are
  flush with the top of the band, so the band reads as dark segments between light shafts. At the base, each shaft's
  dark-grey section is the **first storey above the louvre band**, about one storey tall. The louvre band and the pink
  plinth run unbroken under the shafts. In `ne_front.png` the model shows the reverse: a continuous dark band over
  the shafts, and dark shaft bases cutting through the louvre band down to the grade.
- **Fix:** extend `M_Shaft_*` / `D_Shafts` to 32.70 (the band top) and let them stand 0.02 m proud of `F_Fascia` /
  `M_Bar_Fascia`. Or split the fascia faces at each shaft's v range. Start the shafts at 14.85 on top of the louvre
  band. Let the louvre band and plinth in `F_Bar_NE` run unbroken under them. Move the dark section (`F_Shafts_Base`,
  `MAT_MetalPanelDark`) to 14.85–18.45 (one storey, after defect 1). The massing top-down is unchanged: the shafts sit
  under the roof band's u range, so verify does not move.

### LOW

**3. The middle canopy column stands on the main door axis.**
- **Where:** `F_CanopyColumns`, columns at u −389.15 / −386.45 / −383.75, v 638.4–638.7. The storefront doors are at
  u −386.45 on v 633.40. In `collider_walk.txt` the on-axis walk from the court hits the column at v 638.7, 5.3 m
  before the doors.
- **Evidence:** in SV at 148 Tennyson Ave (Sep 2022) the white canopy reads with posts at its ends, and the doors are
  clear on axis.
- **Fix:** keep two columns at u −389.15 and −383.75. If a third is needed for the span, put it off the door axis.

**4. The canopy roof is flat, but the real one is a small curved teal roof.**
- **Where:** `M_WingB_North` (u −389.6..−383.3, v 633.4..638.9, soffit 19.35, top 19.70→20.75 mono-pitch).
- **Evidence:** the Google 45h oblique and the top-down show two teal curved roofs side by side at the bar's SW foot:
  the vault and, NW of it, a smaller curved one over the entrance canopy. NOTES.md says the same ("teal curved metal
  roof on white columns").
- **Fix:** give the top a 4–6 segment arc in v (eaves ≈ 19.7, crest ≈ 20.75, matching the lidar maximum) in
  `MAT_MetalRoof`. Keep the flat `MAT_WhitePanel` soffit at 19.35.

**5. The basement / louvre band on Ruskin Ave has no windows.**
- **Where:** `F_Bar_NE` `MAT_Louvre` panels, z 13.95–14.8, on a 3 m module (14 panels between v 581.9 and 635.5).
- **Evidence:** in SV at 165 Ruskin Ave the band mixes louvre runs with groups of dark basement windows (for example
  about four dark panes in the bay group just south of the middle shafts, v ≈ 596–602).
- **Fix:** turn 2–4 of the louvre panels into `MAT_GlassDark` panes with `MAT_MullionSilver` frames, 0.05 m recessed.

**6. Two near-coplanar pairs will z-fight in the sim.**
- **Where / evidence** (audit `COPLANAR`, details in `coplanar_detail.py`):
  - The `F_Bar_NE` `MAT_Louvre` panels sit at u −362.995 on the `M_Bar` limestone face at u −363.0: only **5 mm**, same
    facing, 14 panels at z 13.95–14.8. With the runtime camera (near 0.1, 24-bit depth) the depth step is about
    d² / 1.7e6. That reaches 5 mm at about 90 m, so the band shimmers from across Ruskin Ave and from the air.
  - The `F_Bridge_NE` / `F_Bridge_SW` `MAT_GlassDark` windows sit at u −365.98..−365.99 (−375.91..−376.0), 1–2 cm in
    front of the `M_Bridge` `MAT_Limestone` faces at −366.0 / −375.9. They will flicker at a few hundred metres.
- **Fix:** move the louvres to u −362.95 or recess them 0.05 m into a cut-out. Move the bridge glass to
  −365.94 / −375.96 (still behind the panel faces at −365.9 / −375.91), or recess `M_Bridge`'s long faces 0.1 m. The
  bridge is a wall-like volume, so the verify change is negligible.

**7. The bridge has 10 windows per row; the real one has about 12, close to a ribbon.**
- **Where:** `F_Bridge_NE` / `_SW` glass at v 560.0–577.1 (10 × 1.3 m), rows 15.9–17.3, 19.4–20.8, 22.9–24.3.
- **Evidence:** in SV at 137 Ruskin Ave (Aug 2021) each of the 3 rows has ~12 near-square windows separated by narrow
  panel mullions. A panel row runs below the lowest windows, and two blank panel rows with a small louvre sit above
  the top row.
- **Fix:** 12 windows per row at ≈ 1.45 m pitch across v 560.3–577.4. Optionally raise each row by about 0.5 m, so the
  lowest sills sit one panel row (≈ 1.4 m) above the soffit.

**8. The exhaust stacks are plain boxes, but the real ones have big curved white hoods.**
- **Where:** `M_ExhaustFan_1..4` (u −367.3..−365.3, top 35.4) and `F_ExhaustFans` (fan heads to 36.3).
- **Evidence:** the Google 225h and 315h obliques show each stack topped by a large white curved duct or hood next to
  the NE band, which reads clearly in the skyline from Ruskin Ave.
- **Fix:** optional. Add a quarter-round hood (6–8 segments, `MAT_MetalPanel`) on each stack, keeping under the 36.3
  lidar top.

## Notes for the export / landscape passes

- The W bump entrance (u −411.8, v 611.4) is walkable and plausible, but I could not see it: trees block the 142
  Tennyson Ave pano. The stairs with handrails seen running along a wall from that pano lie at v ≈ 571–592, at the
  Life Science Annex junction, not on Langley.
- Lidar flat cells at 17.3–17.7 (≈ 3 m over the lawn) touch wing A's W wall at u −408.6..−413, v 620–628, and continue
  NW as the "pergola" in NOTES.md. They are outside the OSM outline. The landscape pass should check whether this is
  a free-standing pergola or a structure attached to the wall.
- The NW end of the SW face meets a full-height grey curtain-wall connector (Google 45h). By its width (~7–8 m) it is
  the lidar connector at v ≈ 646–655, outside Langley's outline, so it belongs to Crawford / unowned and needs no change
  here.
- Export: keep the IoU waiver text from NOTES.md unchanged. It still holds: 0 lidar-only cells are inside the outline.

## Fixes after review (export pass, 2026-12-12)

All fixes are scripted in `src/massing.py` and `src/facades.py`. To re-run, use
`blender -b blender/langley_hall.blend --python blender/reference/langley_hall/src/facades.py`, which re-execs the
massing. Check renders are in `renders/export/` (ne_front, ne_south, bridge, canopy, roof, obl045), and the re-run
collider walk is in `renders/export/collider_walk.txt`.

1. **Storeys (medium), fixed.** `FLOORS` is now 4 storeys from 15.0 at 3.45 m (15.00 / 18.45 / 21.90 / 25.35). Each
   storey has a 1.45 m navy spandrel and a 2.0 m vision pane, and there is a top navy spandrel at 28.80–29.50. That
   gives 9 panes per strip, dark at both ends. The transoms follow the pane edges. On the SW face each strip still
   starts at the first storey fully above the lower roof.
2. **Shafts (medium), fixed.** `M_Shaft_1..6` now run from 14.85 (standing on the louvre band) to 32.76, flush with
   the coping top. Their faces are at u −361.84, 0.04 m proud of the fascia skin. `F_Fascia` and its coping are split
   at each shaft, and the coping continues behind the shaft. The louvre band, sill course and aggregate plinth run
   unbroken under the shafts. The dark `MAT_MetalPanelDark` section is now 14.85–18.45, the first storey, and the
   shafts have a dark underside. Ribs run 18.45→32.74, with joints at 21.85 and 28.75.
3. **Canopy column on the door axis (low), fixed.** The columns are now at u −389.15 and −383.75 only. The re-run
   collider walk's on-axis ray reaches the doors at (−714.29, 200.96). The review's walk hit the column at v 638.7.
4. **Canopy roof (low), fixed within the lidar.** `M_WingB_North` is now a 6-segment convex arc in v, from 19.70 at the
   vault to 20.75 at the N edge, with a bulge of about 0.12 m over the chord. The lidar vrun (u −389..−384) rises
   19.66 → 20.12 → 20.46 from v 633.5 to 637.5. It is flat across u and has no mid-span crest, so a symmetric vault
   cresting at 20.75 would miss the lidar by up to 1 m at the N edge. The soffit stays flat at 19.35 in
   `MAT_WhitePanel`.
5. **Basement windows (low), fixed.** The two louvre panels centred in v 594.5–603.5 are now dark-glass basement
   windows (`MAT_GlassDark`), each with a centre mullion in a `MAT_MullionSilver` frame. That makes 4 panes, around
   v 596–602.
6. **Z-fighting (low), fixed.** The glass plane `G_W` moved from 0.015 to 0.05 m off the massing for every opening:
   the NE/SW strips, the bridge windows, the storefront and the vents. The bridge glass is now at u −365.95 / −375.95,
   behind the panel skin at ±0.10. The louvre panels are now 0.04 m off the massing (they were 5 mm off), with their
   slats in front. Door leaves moved from 0.006 to 0.04.
7. **Bridge windows (low), fixed.** There are now 12 windows per row on a 1.46 m pitch (1.28 m panes with narrow
   panel mullions). The rows moved up 0.5 m to 16.4–17.8, 19.9–21.3 and 23.4–24.8, so the lowest sills sit 1.4 m above
   the 15.0 soffit.
8. **Exhaust hoods (low), fixed.** Each of the four stacks now carries a 7-segment quarter-round white hood in
   `MAT_WhitePanel`. The hood rises vertically at the stack's W side to 36.3 (the lidar top) and curves down toward the
   NE band. It replaces the flat fan discs.

After the fixes, `hero.mjs verify` (with the unchanged waiver) gives ok:true. Roof residual median is 0.07, p95 0.25,
bias −0.04, with 0 model-only cells. `iou_lidar_tolerant` is 0.7614: all 885 lidar-only cells lie outside the
outline. `hero.mjs stats` gives 10,662 tris, SHADOW 676 and COLLIDER 5,227 (not collapsed), glass naming ok. The pack
result is 325 kB with 8 meshes, 16 primitives and ok:true. hideProcedural is empty: no other OSM way lies under the
model, and the bridge sits in the gap between the Langley and Clapp outlines.
