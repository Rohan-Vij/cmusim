# Fifth Neville Apartments (`fifth_neville`, OSM way/545283450): independent fidelity review

Reviewer pass 3, 2026-12-04. I did not build this model and I changed nothing in it. The .blend was never saved: every
check ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`, `os._exit`). The renders and
the Chrome session each held a `render-lock.mjs` slot (`fifth_neville`), released after each burst.
Plan numbers are in grid G from NOTES.md (TH = 5.70 deg, u east along Fifth Ave, v north up N Neville St):
`x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`. Model: `FIFTH_NEVILLE` in `blender/fifth_neville.blend`
(32 mesh objects, 13,250 tris, 6 materials), built by `src/massing.py` + `src/facades.py`.

**CMU status:** CMU housing. OSM tags `operator=Carnegie Mellon University`, `amenity=student_accommodation`, and
CMU Housing runs it as an upper-class residence. Keep `cmu` at its default (true). Do not set `cmu:false`.

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run by me into scratch, without the waiver so that the gate shows. The numbers
  match `hero/verify.json` and `hero/stats.json` exactly.
- My own classification of the 64 lidar-only cells against the raw points (`src/_pts.npy`): p90-p10 > 1 m means
  vegetation, then flat cells N of v 303.2 (neighbour), then no returns.
- A world-space audit of all 32 objects: G bounds, materials, `cm_collide`, `text`, zero-area and smooth faces (none),
  and lowest vertices against the bilinear DEM. Also a coplanar scan of every face pair from different objects or
  materials (plane within 4 mm, |n.n'| > 0.999, overlap > 1 cm on both axes).
- DEM profiles along the entrance stairs, the ramp and around the parking deck, and raw-point slices over the ramp strip.
- WORKBENCH renders in `renders/review/`: top-down, 8 obliques (`obl000`-`obl315`: heading, 75 m out, 55 m up), and
  close views `ramp_ne`, `balc`, `entrance`, `deck_nw`, `rear` and `roof`. I also checked the builder's four Street View
  matches in `renders/facades/`.
- Google imagery, viewed only and never saved:
  - satellite top-down
  - 3D obliques from the S (heading 0), the N (heading 180) and the W (heading 90), zoomed on the roof, the deck, the
    rear faces and the W face

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.02 m, p95 0.13, bias -0.02, **0 model-only cells**, model max 30.53 (chimney cap) vs DSM 30.47. The IoU gate is missed (0.9463) and I checked the explanation myself (Lidar metrics): no lidar-only cell is building. |
| Massing | 4 | Google 3D from S, N and W and the top-down agree on the L. The S bar runs along Fifth Ave with the E wing running N, and there are 6 storeys over a lower level. The roof fixtures sit where Google shows them: the W bulkhead (u -85.5..-82.5), the penthouse + chimney at the wing junction (u -71..-65.6), and the E-wing bulkhead. The parking deck fills the inside of the L, with stalls along its W and E edges and its W side against 617 N Neville. |
| S facade (Fifth Ave) | 4 | Column rhythm (single/double), 6 rows plus the lower-level row, the vents under the parapet, the balcony stack at the E end with white columns and the porch: all match the Apr 2023 square-on match render and the Google S oblique. Off: the balcony slab edges z-fight with the brick upstands (defect 1). |
| E facade | 4 | 10 single columns plus a lower-level row, as in the Sep 2026 pano match. Plain brick. |
| Hidden faces (W, rear, E-wing N) | 3 | These are assumed in NOTES. Google 3D does show them from above. The S bar's rear face has about 7 columns (the model has 7). The W face looks like **2** columns, not 3 (defect 6). The E-wing N face reads as 3 or 4 columns (the model has 3). |
| Entrance (stairs, ramp, sign wall) | 3 | Stairs, handrails, sign wall and porch read well in `entrance.png`. The 17.4 m ramp E of the SE corner is a sloped single-sided sheet with no N side and no foot. From the CDFD lawn you see the inside of the stepped curb wall through it (defects 2, 3). |
| Parking deck | 3 | Its extent, height and stall layout match the lidar and Google. Its top is the dark roof membrane, but Google shows light-grey concrete. It is also a closed box with no opening or vehicle access (defect 4, plus an open question). |
| Roofs | 4 | Membrane, copings, bulkheads, penthouse with louvre and door, chimney cap, hatch and vents. These match the Google S and N obliques. |
| Ground contact | 4 | All massing reaches 1.0-2.4 m below the DEM, and the skins 0.39-0.70 m below. Stairs, sign wall and rails sit on grade (-0.34 ... +0.03). The exception is the ramp foot, which ends about 0.2 m above grade (defect 3). |
| Model quality (web) | 4 | 13,250 / 60k tris and 6 materials. `MAT_GlassDark` is the only glass and is double-sided; the others are culled. No zero-area or smooth faces. SHADOW 196 / 3,000, COLLIDER 8,705 / 16,000, and `stats` ok. **Lettering rule: compliant.** `SIGN_1` is a 12-tri box with a `(...)` note (wording not legible), `cm_collide = 0`, and no modelled letters anywhere. The coplanar scan finds two real z-fights between different materials (defects 1 and 5). The rest are same-material or hidden (listed under "Not defects"). |

## Lidar metrics

`hero.py verify fifth_neville` (re-run 2026-12-04 into scratch, without the waiver):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.02 m | <= 0.15, met |
| roof_residual_p95_abs | 0.13 m | <= 1.0, met |
| roof_bias_median | -0.02 m | |
| iou_lidar (raw) | 0.8287 | |
| iou_lidar_tolerant | 0.9463 | gate 0.95 missed, target 0.97 missed (not building, see below) |
| iou_osm | 0.7172 | OSM outline is ~1.8 m N / ~1 m inside the lidar roof (NOTES) |
| cells lidar-only > 1 m | 64 | |
| cells model-only > 1 m | **0** | 0, met |
| model_max_z / dsm_max | 30.53 / 30.47 | |

Independent check of the IoU explanation (64 lidar-only cells):
- 38 are rough cells (p90-p10 > 1 m), which means vegetation:
  - the crown over the walk N of the E wing (u -75..-73, v 303-306, z 8.8-12.2)
  - the driveway tree (u -95..-94, v 278-279, z 8.7-9.9)
  - the street trees at the SE corner
- 11 are flat cells N of v 303.2. These are the neighbour roofs behind the deck and the wing: flat 7.2-7.3 at
  u -63..-57, v 305.5 and 10.4 at u -69..-68, v 305.4.
- 4 cells have no raw returns (DSM smear).
- The other 11 are "flat" only because they hold 1-9 returns at z 8-10.4. They are sparse crown edges: the driveway tree
  at u -94..-93, v 277.6-278.6, the SE-corner tree over the ramp at u -60.5..-55.3, v 258-262, and the crown NE of the
  E wing.
- None of the 64 lies inside the model footprint, and none sits at roof height on the building.
- **The waiver text in `hero/verify.json` (`iou_waiver`) is accurate.** The export must pass it to `--accept-iou`
  unchanged.

The lidar cannot see under the SE-corner tree (returns over the ramp strip u -60..-44 are all at z 7.9-20.4), so it
cannot check the ramp length or height.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The balcony slab edges z-fight with the brick upstands on floors 2-6.**
- **Where:** `F_Balconies` (`FACADE_S`). Slab `gbox(bal, bu0, bu1, bv0, VF, F - 0.20, F, CONC, "xXyzZ")` and front
  upstand `gbox(bal, bu0, bu1, bv0, bv0 + UP_T, F - 0.20, F + 0.80, BRICK, "xXyYZ")` in `facades.py` (lines ~374-375).
  - The front faces share the plane v = 259.05, over u -69.38..-61.88 and z F-0.20..F.
  - F = 8.80 / 11.55 / 14.30 / 17.05 / 19.80; world around (-91.0, 251.5).
  - The end faces share u = -69.38 and u = -61.88 over v 259.05..259.27.
- **Evidence:**
  - The coplanar scan finds 5 hits, concrete vs brick, same facing, 7.5 m² in total, on the front.
  - It finds 10 more hits on the ends (0.44 m²).
  - That is a 0.20 m flickering band across the whole front of each balcony, on the main Fifth Ave face.
- **Fix:** pick one material for that band.
  - Either build the slab with `sides="zZ"` (soffit and top) and let the upstand carry the front and ends from F-0.20,
    which keeps the brick reading of the Apr 2023 pano.
  - Or start the upstand at F, so the concrete slab edge shows as a 0.20 m band, and keep the slab's `xXy`.
  - No tri change.

**2. Past the SE corner the ramp has no N side, so you can see through it to the back of the curb wall.**
- **Where:** `F_Entrance`, the ramp in `facades.py` (lines ~416-426).
  - The sloped surface is `ent.face(A, EZ, CONC)`, one-sided, and `MAT_Concrete` is back-face culled.
  - The S curb is `gbox(..., RV0 - 0.20, RV0, g_rmp - 0.30, max(za, zb_) + 0.15, CONC, "yYZ")`.
  - The open edge is v = RV1 = 261.30, from u -59.15 (the SE skin corner) to u -44.6 (world (-84.8, 254.1) ... (-70.3,
    255.6)). There the ramp is 1.2 m above grade, falling to about 0.2 m.
- **Evidence:**
  - `renders/review/ramp_ne.png`, from the CDFD lawn NE of the corner: the ramp is a thin sheet, and the curb wall's N
    faces show beneath it as a dark wedge.
  - The curb top is a sawtooth of 8 level steps (each step top is `max(za, zb_) + 0.15`), not a sloped curb.
- **Fix:**
  - For u > U_E + OFF, add a concrete N side wall under the ramp edge: a sloped quad per segment from
    `gzu(u, RV1) - 0.30` up to the ramp surface at v = RV1, facing +v. Add an E end face at RU1.
  - Make the curb top follow the slope: per segment, a sloped top quad at ramp + 0.15 instead of a level box.
  - About +40 tris.

**3. The ramp's foot ends about 0.2 m above grade.**
- **Where:** `F_Entrance` at u ≈ -44.6, v 259.25..261.30 (world ≈ (-70.3, 254.5)). `g_rmp = gzu(bu1 + 10, RV0 - 1.0)`
  is sampled once, 10 m along, at u -51.9.
- **Evidence:**
  - The DEM along v 260.3: 4.54 (u -62), 4.48 (-59), 4.66 (-53), 4.65 (-50), 4.47 (-47), 4.39 (-44).
  - g_rmp ≈ 4.6, so the foot (z ≈ 4.6) stands 0.2 m over the 4.38-4.40 walk.
  - The ramp has no end face, so the lip is open.
- **Fix:**
  - Take g_rmp at the foot: iterate `r_len = (FL[0] - gzu(bu1 + r_len, RV0 + 1.0)) * 12` two or three times.
  - Or run the last segment down to `gzu(RU1, v)` and close the end.
  - Then re-check the 1:12 length (about 19.9 m at 4.39).

**4. The parking deck's top material is wrong, and the deck reads as a solid concrete block.**
- **Where:** `F_Deck`: the top is `gbox(dk, i0, i1, j0, j1, Z_DECK, Z_DECK + 0.03, ROOFM, "Z")` at u -95.3..-76.8,
  v 280.7..302.8, z 7.01. The sides are `M_ParkingDeck` / `M_DeckParapet`, all `MAT_Concrete`, a closed ring from 3.08 to 8.00.
- **Evidence:**
  - Google 3D from the S, N and W (heading 0 / 180 / 90) shows the deck top as light grey concrete with white stall
    lines and a parked car. The model uses the same dark membrane as the main roof, so in the top-down and obliques it
    reads as a second roof.
  - NOTES says a ramp from N Neville St runs down beside the deck to a lower level under it. The model shows 2.4 m of
    blank concrete wall all round, with no opening for that lower level and no way onto the top.
- **Fix:**
  - Change the deck top to `MAT_Concrete`, or a shared `MAT_Asphalt`/`MAT_Paving` if one exists in another hero. The
    stripes stay `MAT_WhiteMetal`.
  - Leave the openings unmodelled until imagery shows them (open question below). At minimum, NOTES must say that the
    lower level is not modelled.

### LOW

**5. The door thresholds of the balcony doors z-fight with the balcony slab tops.**
- **Where:**
  - `F_W0_S_skin`: the reveal bottom faces of `door(WS, WS.sc(k), FL[f], 1.60, 2.20)` at u -67.20 / -63.90, floors 2-6
    (z = FL[f]), over v 261.25..261.36. These are up-facing `MAT_BrickRed`.
  - `F_Balconies`: the slab top (`MAT_Concrete`) on the same plane.
- **Evidence:** the coplanar scan finds 12 hits between brick and concrete, facing the same way.
- **Fix:** in `skin()`, skip the bottom reveal face when the hole starts on a slab (doors at `FL[f]`, f ≥ 1). Or start
  the balcony doors at FL[f] + 0.02.

**6. The W face probably has 2 window columns, not 3.**
- **Where:** `F_W5_W_skin` / `F_W5_W_detail`: `column_stack(WW, [(264.2, W1), (268.2, W1), (272.2, W1)], lower=False)`.
- **Evidence:**
  - The Google 3D oblique from the W (heading 90) shows the upper W face of the S bar over 617 N Neville. It has two
    clear window columns at about v 265.7 and v 270.5, scaled across the 13.6 m face, each with 6 rows.
  - This is low resolution, but there is no sign of a third column.
- **Fix:** optional. Change to `[(265.7, W1), (270.5, W1)]`. It saves 180 tris.

**7. The deck stripes sit only 1 cm above the deck surface.**
- **Where:** `F_Deck_stripes`, at Z_DECK + 0.03..0.04 over the top at Z_DECK + 0.03 (z 7.01 / 7.02).
- **Evidence:** a 1 cm separation flickers at aerial and flight distances, since the sim has a fly mode.
- **Fix:** raise the stripes to Z_DECK + 0.05..0.06. Or cut them into the top mesh as separate quads in the same plane
  with a different material.

### Open questions (not defects)

- **Deck access and the lower level:** Google shows a lane at the N end of the deck along the townhouse rears and a gap
  between the deck and 617 N Neville. Either one could be the drive onto the top or the ramp down to the lower level
  (NOTES). Neither is visible clearly enough to model. A Street View on N Neville St at the deck's NW corner
  (≈ u -100, v 300) would settle it.
- **Ramp length:** the SE-corner tree hides the ramp from the lidar and from the obliques. The 1:12 length is computed,
  not measured.
- **E-wing N face:** the Google N oblique shows 3 or 4 columns. The model's 3 is acceptable at that resolution.

### Not defects / accepted

- The IoU gate miss is vegetation, neighbour roofs and DSM smear, which I verified independently above. Use the
  `hero/verify.json` `iou_waiver` text at export.
- These coplanar pairs are hidden or same-material, so they cause no flicker:
  - parapet / bulkhead / penthouse tops under their copings (back to back)
  - the coping ends at the corners (same `MAT_Concrete`)
  - `M_Penthouse` / `M_PenthouseHigh` / `M_Chimney` shared walls (same brick)
  - window sills on the skin (same brick)
  - the sign wall top under its coping
  - `SIGN_1`'s back on the sign wall
- The porch podium is plain concrete, where NOTES once said "brick-faced". No imagery contradicts concrete.
- `SIGN_1` is a `(...)` note, which is correct for illegible wording. The CMU banner on the street light is not part of
  the building.
- Left out, and acceptable: Fifth Ave street trees, the SE-corner tree, cars on the deck, the townhouse rears, and the
  "Love of Two Oranges" sculpture (landscape).
- For the integrate step: expect `tree_hero_clash.py` hits from the SE-corner tree over the ramp (u -60..-55,
  v 258-262), the driveway tree (u -95..-93, v 278-279) and the crown N of the E wing.

## Fixes after review (export pass, 2026-12-04)

All fixes are in `src/facades.py` (re-runnable; the pre-fix copy is `src/facades_prefix.py.bak`). Checked in
`renders/export/` (ramp_ne, ramp_foot, balc, deck; WORKBENCH).

| # | Defect | Fix |
|---|---|---|
| 1 (medium) | Balcony slab edges z-fight with the brick upstands | The front upstand now starts on the slab (F, not F-0.20), so the slab edge reads as a 0.20 m concrete band and no faces share a plane. |
| 2 (medium) | Ramp past the SE corner is a one-sided sheet; sawtooth curb | Per segment past u = U_E + OFF: a concrete N side wall from 0.30 under grade up to the ramp surface. The S curb is now sloped (top 0.15 over the ramp, S and N faces down to 0.30 under the local grade), and the foot has end faces. |
| 3 (medium) | Ramp foot 0.2 m above the walk | The 1:12 length is iterated against the DEM at the foot (converges in 3 steps): foot grade 4.31 (DEM 4.29-4.34 there), length 20.88 m, foot at u -41.0. |
| 4 (medium) | Deck top dark membrane | Deck top is `MAT_Concrete` (light grey, as in Google 3D); white stripes kept. The lower level and car access stay unmodelled (NOTES). |
| 5 (low) | Door thresholds z-fight with slab / podium tops | Balcony sliders and the porch door pair + sidelight start at floor + 0.02 (porch leaves 2.38 m, so the head is unchanged). |
| 6 (low) | W face 3 columns | Now 2 columns at v 265.7 / 270.5. |
| 7 (low) | Deck stripes 1 cm over the deck | Stripes at Z_DECK + 0.05..0.06 (3 cm over the top). |

After the fixes: 13,032 tris in Blender (13,020 packed), 6 materials, SHADOW 196, COLLIDER 8,531 (not collapsed).
`hero.mjs verify --accept-iou` (same waiver text): roof median 0.02 m, p95 0.13 m, `iou_lidar_tolerant` 0.9463,
64 lidar-only / 0 model-only cells, unchanged. Pack: 384.5 kB, 6 primitives, ok.
