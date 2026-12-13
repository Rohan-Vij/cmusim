# S Craig St storefront (Rose Tea Cafe), `craig_414`: independent review

Review pass 3, 2026-12-13. I did not build this model and I changed nothing in it. The .blend was never saved: every
probe and render ran in Blender `-b` from scripts with no `save_mainfile`. Scripts and output are in `renders/review/`:
- `audit.py` → `audit.txt`. It lists per-object bounds in grid G, material slots, massing closure and volume, a scan
  for coplanar same-facing overlaps, `REF_terrain` samples along the front recess, the sidewalk, the sides and the rear,
  a coping-vs-parapet gap probe along the N parapet, glass bottoms and material settings.
- `multi.py` makes WORKBENCH renders with back-face culling on and REF hidden except the terrain:
  - `top`, and 8 obliques `obl000`–`obl315` (0 = from the north);
  - `st_front`, `st_se`, `st_ne` (the facade-pass Street View spots);
  - `st_door414`, `st_door412`, `band_soffit`;
  - `rear`, `rear_sw`, `parapet_n`, `roof_low`.
- `multi.py -- --noter` gives `st_front_noter` and `low_se_noter`, the same kind of view with the terrain hidden too.

Every render and the one Chrome session held a `render-lock.mjs` slot (owner `craig_414`).

Frame: grid G from NOTES.md, origin (-302.996, -26.889), rotated 4.7°. +u = east (toward S Craig St), +v = north
(toward Caliban), h = Z - 6.02. The model is `CRAIG_414`: 20 mesh objects, 764 tris, 13 named materials and
`SIGN_1..5`. It is built by `src/massing.py` and `src/facades.py` (facades re-execs massing).

Evidence:
- `hero.mjs verify craig_414 --accept-iou "..."` and `hero.mjs stats craig_414`, both re-run. The numbers match
  NOTES.md exactly. `hero/verify.json` now carries my placeholder waiver text; the export pass re-runs verify with the
  real reason.
- Google Street View, Sep 2026, 411 S Craig St pano, heading 265, fov 70, with a zoom on the facade. I only viewed it;
  nothing was saved or traced.
- I tried Google 3D obliques but could not frame the building in the time I gave it, so the massing judgement rests on
  the lidar fit plus the facade pass's 3D notes.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | **Roof:** median abs residual 0.045 m and p95 0.408 m over 113 cells, both targets met. The worst cells are sub-cell objects: Vent_2 (model 10.26 against DSM 9.79), and the unit and parapet edges, where the DSM max-surface clips them. 0 model-only cells. **Outline:** u -1.57..21.30, v -0.25..10.00 with the NW notch. `iou_osm` 0.857. **Front height:** band top 10.42, about 5.4 m over the sidewalk, which matches the pano. |
| Massing | 4 | A one-storey slab whose roof falls to the rear, plus the SW wedge, the front band, the N parapet, 3 RTUs, 1 small unit and 3 vents. All 11 massing solids are closed (0 open edges, positive volume). The unit layout in the S half and the clear N half read right in `top.png` and `obl135.png`. Two things are not confirmed by imagery: the wedge (clear in the lidar but unexplained) and the NW notch (inferred from missing returns). |
| East (S Craig St) elevation | 5 | Matches the 411 pano bay for bay, south to north: <br>- red brick pier; <br>- **414:** big white menu board in the S window, mullion, glass door at the N end of the bay with its "414" transom, glass sidelight, dark header, the lit pale-green clerestory; <br>- red brick pier; <br>- **412:** big pane with three kraft-paper sheets, papered door with "412", sidelight boarded with plywood, dark transom; <br>- the full N brick pier and its small black box. <br>The stepped piers stand proud of the recessed storefronts under the overhanging grey lap-siding band (`band_soffit.png`, `st_se.png`). The band is vertical, as in the pano. Proportions in `st_front.png` line up with the pano. |
| S / W / N faces | 3 | **S and N:** party walls in plain painted block. That is correct for the hidden S wall (Subway's roof continues ours). On the N, only a strip shows above Caliban. **W (rear, car park):** plain dark block, 2.7–3.6 m tall above the lot (terrain 6.30–6.35), with a roof-edge flashing. Nobody has seen it from the ground, so it is plausible but unverified. No rear door was invented, which is right given the evidence. |
| Roofs | 3 | Membrane plane, RTU louvres on the N faces, fan grilles, vent rain caps and the band cap are all at the right heights: louvres and grilles use `rz()`, so the craig_410 h-vs-Z bug is not repeated here. **Against it:** <br>- the N parapet coping is a 4-step sawtooth that floats up to 0.11 m above the sloping parapet (defect 1, visible in `parapet_n.png`); <br>- the rear flashing has the wrong height across the wedge junction (defect 3). |
| Entrances & street | 4 | Both public doors are present, in the right place and at grade, as NOTES "Entrances" and the pano show: 414 at v 3.38..4.28 and 412 at v 7.88..8.64. No steps. The doors are 0.37 m deep in the recess, with nothing in the way: the piers stand 0.40 m proud and the thresholds are 1 cm high. Every collider riser is ≤ 0.07 m. **Against it:** the sills are sampled 1.2 m out on the cross-sloped sidewalk, so the thresholds and door-glass bottoms sit 3–5 cm below the ground at the glass line (defect 2). |
| Ground contact | 4 | All skins start at the buried base Z 4.48, 0.4–0.7 m below the sidewalk (4.80–5.22) and 1.8 m below the rear lot, so nothing floats. In the no-terrain views the buried parts are plain kick plates and walls, with no stray detail. The only buried items that should show are the 3–5 cm door bottoms (defect 2). |
| Model quality (web) | 4 | **Budgets:** 764 / 60k tris, SHADOW 140 / 3,000, COLLIDER 520 / 16,000, pack-relevant materials 13. **Checks:** glass names are correct (`MAT_GlassDark` and `MAT_GlassLitGreen`, double-sided), opaque materials are back-face culled, detail objects have `cm_collide = 0`, and there are no zero-area faces or bad slots. **Coplanar overlaps (11):** <br>- M_Wedge/M_Main rear and S walls (0.55 m² each, same `MAT_PaintedMasonry`, invisible); <br>- 0.013 m² where the coping end meets the parapet end, 1 cm from the band (hidden); <br>- 8 frame-corner slivers, same material. <br>One close pair is not caught by the scan: the paper on the 412 door is 2 mm in front of the door glass (defect 4). |
| Signs | 5 | The pano confirms all five. `SIGN_1` "ROSE TEA / CAFE" plus `SIGN_2` "Taiwanese Style Cuisine" on its white strip. `SIGN_3`: the black banner reads "1942" with "TACOS Y TEQUILA" to the right, which confirms the facade pass's correction (it is not "A2"). `SIGN_4` "414" on the transom and `SIGN_5` "412" on the door glass. All are 10-tri boxes with `text` whose largest face is the street face. Styles still need `data/signs.json` entries at integrate. |

## Lidar metrics (re-run)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.045 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.408 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | 0.4624 | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.8565 | |
| cells_lidar_only_beyond_1m | 322 | explained |
| cells_model_only_beyond_1m | 0 | 0 ✔ |

**The waiver reason in NOTES.md is fair.** `src/_audit.json` puts no lidar-only cell inside our outline:
- 137 are on Caliban (way/324870284);
- 73 are on Subway (way/272917029), whose roof continues ours;
- 112 are open-ground trees and poles: on S Craig, at the rear and SW.

The only change that could raise the IoU would be modelling the neighbours, which is not our job.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The N parapet coping is a sawtooth that floats up to 0.11 m above the sloping parapet.**
- **Where:** `F_Roofs` (`CRAIG_414_ROOFS`), u 2.22..20.54, v 9.52..9.99, Z 9.72..10.20. This is the coping loop in
  `src/facades.py` (`for k in range(4): ... gbox(RM, u0, u1, ..., max(pz(u0), pz(u1)) - 0.03, max(pz(u0), pz(u1)) + 0.03, COPING)`).
- **What happens:** the parapet top follows the roof (+0.031 per m of u), so it rises 0.14 m over each 4.58 m
  segment. Each coping box is flat at the segment's high end. In `audit.txt` (N PARAPET COPING GAP):
  - the gap under the coping is **+0.109–0.112 m** at u 2.3, 6.9, 11.5 and 16.0 (the W end of each segment);
  - it falls to **-0.026 / -0.029 m** at the E ends (u 11.3, 15.9, 20.4), where the coping is buried in the parapet.
- **Result:** `parapet_n.png` and `obl000.png` show four stepped coping pieces with daylight slits under them. They can
  be seen from Caliban's lower roof, from the street to the NE, and from every aerial view.
- **Fix:** build the coping as one sloped solid that follows the parapet, for example
  `MS["prism"]("...", MS["rect"](PU0, PU1, PV0 - 0.03, PV1 + 0.005), lambda u, v: roof(u, v) + NPARA_UP - 0.03, lambda u, v: roof(u, v) + NPARA_UP + 0.03, [COPING])`,
  or emit it through the MB builder with per-corner Z = `pz(u) ± 0.03`. Then confirm the gap is 0 ± 0.005 along the
  whole length (re-run `renders/review/audit.py`).

### LOW

**2. The door sills are 3–5 cm below the ground at the glass line.**
- **Where:** `F_E_skin`. These are the thresholds and door-glass bottoms of 414 at (-282.48, -21.36), sill 4.96, and
  412 at (-282.84, -16.94), sill 5.05. The cause is `sill()` / `walk()` in facades.py, which samples the DEM at
  u = UF + 0.40 + 0.80 = 22.10.
- **What happens:** the sidewalk cross-falls toward the kerb about 4 cm per metre. `REF_terrain` at the glass line
  (u 20.95) is **4.999** at the 414 door and **5.102** at the 412 door. At the pier face (u 21.25) it is 4.958 and
  5.074 (`audit.txt` TERRAIN). So:
  - the 414 threshold top (4.97) is buried by up to 3 cm;
  - the 412 threshold top (5.06) and door glass (5.05) are buried by up to 4–5 cm.
  The door bottom rails still show, so this is cosmetic, and walking is not affected.
- **Fix:** take the sill from the terrain inside the recess: `max(dem_at(*G(u, v)) for u in (UF + 0.05, UF + 0.40) for v in (a, b, (a + b) / 2)) + 0.01`.
  Expect about 5.01 for 414 and 5.11 for 412. Raise the 412 kick and sidelight bottoms only if they end up below the
  new sill: they are at 5.32, so no change is needed there.

**3. The rear roof-edge flashing has the wrong height across the wedge junction.**
- **Where:** `F_Roof_detail`, rear wall, the segment k = 3 of the `nseg = 6` loop (v 4.50..2.92).
- **What happens:**
  - its midpoint v 3.71 is north of `WEDGE_V1` (3.35), so the whole segment sits at the main-roof edge (Z ≈ 9.10–9.12);
  - the stretch v 2.92..3.35 is the wedge, whose top is at Z ≈ 9.80;
  - so a 0.43 m piece of flashing hangs 0.7 m below the wedge top on the wedge's rear face, and that stretch of the
    wedge top has no flashing.
  This can be seen in `rear.png` at the step.
- **Fix:** split the segments at `WEDGE_V1`: build the stretch v ≥ 3.35 on `rz` and v < 3.35 on `wedge`. Optionally
  add a short vertical flashing up the wedge's N end at v 3.35.

**4. The paper on the 412 door is only 2 mm in front of the door glass.**
- **Where:** `F_E_detail`, the 4th kraft sheet (v 7.95..8.57, Z 6.42..7.24). Its front face is at w 0.032 (u 20.932).
  The door glass is at w 0.030 (`E.rect_w(E.mb, a, b, zs, Z_TH0, 0.03, GLASS)`). The other sheets are 12 mm in front
  of their glass at w 0.02.
- **What happens:** a 2 mm separation z-fights in the runtime's depth buffer from mid-range (about 20 m and beyond,
  i.e. across S Craig St).
- **Fix:** put the door sheet at w 0.040..0.046, behind the door frame front at 0.08 and clear of `SIGN_5` at
  0.045..0.053 (they do not overlap in Z: 6.42–7.24 against 7.30–7.46).

**5. Hand-offs (not model defects).**
- `data/signs.json` styles:
  - `SIGN_1`: sans-bold, ~#d8452f, background none;
  - `SIGN_2`: serif, ~#8a2a22 on #f2f2f0;
  - `SIGN_3`: serif, ~#e6d6a0 on #0e0e10;
  - `SIGN_4` / `SIGN_5`: white numerals.
- **Subway (way/272917029, procedural):**
  - in reality the siding band runs on across Subway. In the sim it stops at v -0.23, and `M_Fascia`'s S end face
    (u 20.55..21.18, Z 8.75..10.42) will show above Subway's procedural roof;
  - the OSM Subway outline overlaps our S wall in a thin triangle up to 1.1 m wide at the rear, at about the same roof
    height, so it may z-fight.
  The integrator should check both from above and from the SE, and later consider a Subway hero or an override.
- The 0.146 m slot between our N wall (v 10.00) and craig_410's S wall (v 10.146). Check it from the street at an
  angle in the app.
- Landscape, from the pano: the Rose Tea / Subway parklet (wooden planter fence, red and blue tables), the cast-iron
  lamp post with hanging baskets, the big street tree in front of 412, the stone-edged mulch strip in front of the 412
  window, the A-frame sign, and Caliban's iron gate just north.

## Uncertainties (not scored as defects)

- **Rear wall and roof oddities:** the rear wall was never seen from the ground. The SW wedge and NW notch rest on the
  lidar alone. The Google 3D check of the massing could not be completed in this pass.
- **The S party line** (v -0.25) comes from the pier position in Street View; the lidar cannot see it.
- **Small inaccuracies in the pano:** 414's south window also has a lower food poster next to the menu board, and the
  412 bay has a low white board at its lower left. Neither is modelled; both are too small to matter at sim range.

## Fixes after review (export pass, 2026-12-13)

All fixes are in `src/facades.py` (re-runnable; previous version kept as `src/facades_preexport.py.bak`).

1. **N parapet coping (medium): fixed.** The 4 flat segments are replaced by one closed sloped solid
   (`sloped_box`) whose bottom/top are `roof(u, v) + NPARA_UP - 0.03 / + 0.03` at every corner, so it follows the
   parapet top exactly (constant 0.03 m lap everywhere, no daylight slits). The ends are lapped 0.015 / 0.005 m past the
   parapet ends so their end faces are no longer coplanar with the parapet's. 48 -> 12 tris.
   `renders/review/fix_parapet_n.png`, `fix_parapet_close.png`.
2. **Door sills (low): fixed.** `sill()` now takes the highest `REF_terrain` height (raycast; falls back to the DEM)
   at the glass line, u UF+0.05 and UF+0.40, at both jambs and the middle of the doorway, + 0.01. 414: 4.96 -> **5.009**,
   412: 5.05 -> **5.134** (terrain at the 412 doorway's N jamb is 5.124). The 412 kick (5.32) and the 414 sidelight
   kick (5.05) stay above the new sills. `fix_door414.png`, `fix_door412.png`.
3. **Rear flashing (low): fixed.** The 6 flat segments are replaced by two sloped strips split at `WEDGE_V1`: NV..3.35 on
   the main roof edge and 3.35..S on the wedge top (both linear along the straight rear wall, so exact), plus a
   vertical flashing up the wedge's N end on the rear face. `fix_rear.png`, `fix_rear_wedge.png`.
4. **412 door paper (low): fixed.** The door sheet is at w 0.040..0.046 (10 mm off the door glass at 0.030), behind the
   frame front (0.08) and clear of SIGN_5 in Z.
5. **Hand-offs: not model work**, left for the integrator (signs.json styles, the Subway band end / outline overlap,
   the 0.146 m Caliban slot, landscape items), as listed above.

`renders/review/audit_after_fix.txt`: coplanar same-facing overlaps 11 -> 10 (the remaining ones are same-material
wedge/main walls and mullion/frame touches that render identically).

Verify (`hero/verify.json`, re-run with the real waiver): roof median 0.045, p95 0.408, model-only 0,
iou_lidar_tolerant 0.4624 (waived: party-wall neighbours and street trees, none inside the outline), gate ok.
Stats: 720 tris in Blender (670 visual in the glb + 50 sign tris), 13 materials, shadow 140, collider 484.
Pack: 55.5 kB, 8 meshes / 12 primitives, ok.
