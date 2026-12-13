# 413 South Craig Street, Union Grill (`craig_413`, OSM way/172662341): independent review

Review pass 3, 2026-12-13. I did not build this model and I changed nothing in it. The .blend was never saved: every
probe and render ran in Blender `-b` from scripts with no `save_mainfile`. Scripts and output are in `renders/review/`:
- `audit.py` → `audit.txt`. It covers:
  - per-object bounds in grid G, materials, `cm_collide`, `text`, and massing closure and volume;
  - coplanar overlaps inside the model, plus same- and opposite-facing overlaps against `CRAIG_411` and `CRAIG_417`, appended in memory;
  - `REF_terrain` along the front, at the door and along the rear;
  - the door sill and threshold, and the awning underside against the sidewalk;
  - rooftop items against the roof plane;
  - horizontal rays along the front and along both party lines, looking for open ends.
- `multi.py` renders in WORKBENCH with back-face culling on. REF is hidden except the terrain, and craig_411 plus craig_417 (massing only, still in progress) are
  appended for context. Views:
  - aerial: `top`, `obl000`–`obl315` (0 = from the north), `air_sw`, `air_nw`;
  - street: `st_front`, `st_front_n`, `st_front_s`, `st_door`, `st_band`, `under_awning`, `s_return`, `n_return`;
  - rear and roof: `rear`, `rear_n`, `roof`, `roof_front`.
- `verify.json`, `stats.json`: `hero.py verify` and `hero.py stats`, re-run. The numbers match NOTES.md.

Every render and the one Chrome session held a `render-lock.mjs` slot (owner `craig_413`), released afterwards.

Frame: grid G from NOTES.md, origin (-266.0, -8.75), TH 5.0°, +u east (away from S Craig St), +v north, front at
u 1.00, h = Z - 5.44. The model `CRAIG_413` has 25 mesh objects, 1,094 tris, 9 materials and signs `SIGN_1`–`SIGN_3`.

Evidence. Google imagery was viewed only; nothing was saved or traced:
- Street View Sep 2026, pano `ApjC4…` (west kerb opposite 411): heading 95 fov 75 (whole front) and heading 118 fov 30
  (band, awning, door, display window, S junction).
- Street View Sep 2026, pano `x5W3…` (S Craig St in front of 416, looking N), heading 20 fov 70: the south bay and the
  junction with Sushi Fuku. The street tree hides the junction itself.
- Google Maps satellite / 3D top-down at 35 m: the roof. I did not take a full set of 8 Google 3D obliques: this is a
  one-storey infill roof between two taller neighbours, and the top-down plus the lidar settle the massing.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median abs 0.026 m, p95 0.161 m, bias -0.022, 0 model-only cells. The footprint sits 2 cm off craig_411's south wall and on the corner block's north wall. The IoU gate miss (0.490) comes from the party-wall ring: `src/_audit.json` puts every lidar-only cell on 411, the corner block, the Joseph Stern Building, Pepper Space or the street trees, and 0 inside our extent. **The waiver is justified.** |
| Massing | 4 | One storey with a flat roof, the navy sign-band parapet, a low rear parapet and the rear curb. The seven units match the Google top-down: a front unit, a middle unit, and a cluster of four plus two small ones at the rear. All 13 massing solids are closed with positive volume. The rear shed and cabinet come from lidar only, with no imagery. |
| West front (S Craig St) | 4 | Matches the Sep 2026 pano bay for bay: the navy band with gold serif "UNION ★ GRILL" and stars at both ends, five gooseneck lamps over the letters, the white foot line, and the black awning with white piping along the slope's lower edge and a valance under it. Below: the slim light post, the navy panelled door, and the narrow display window with the etched logo over the LATE NIGHT / HAPPY HOUR / HALF PRICE poster. Misses: the exposed south return under the band is grey masonry where the photo shows navy (defect 2). The bar front is modelled closed (it is open in the pano), which is an acceptable choice. The south bay is one dark pane where the south pano shows lit glazing (low confidence, see Uncertainties). |
| South / east faces | 3 | Both sides are party walls, correctly left plain. The rear is plain painted masonry with a service door, a lamp, the gabled shed and the metal cabinet. Nobody has seen it, so it is plausible but unverified. |
| Roofs | 4 | The membrane plane follows the lidar, the flashing turns up both party walls, the rear coping is in place, the units have W louvres and top grilles, and `M_RTU_1` is split into two as the top-down suggests. Against it: the black pipe is a straight run across the full width at u 18.5, but the top-down shows a single cable curving from `M_RTU_2` to the south wall (defect 4). The band's back face is navy where NOTES says plain masonry (defect 6). |
| Entrances & street | 4 | The main door is in the right place: the middle of the front, s 3.78..4.56, between the light post and the display window, as in the pano. Sill 4.755 against a sidewalk of 4.72–4.74 across the door, so the riser is 1.5–3.5 cm. The metal threshold is flush, and nothing on the approach collides: the awning, arms and lamps are `cm_collide = 0`, and the valance clears the sidewalk by 2.6 m. The rear service door sill (5.66) is at or above the yard (5.62–5.65). Against it: the rear door's position is an estimate, and a possible second door in the south bay is unconfirmed. |
| Ground contact | 5 | Every skin starts at Z 4.29, below every DEM cell (front 4.60–4.83, rear 5.59–5.77), so nothing floats. The thresholds sit on the terrain, and nothing is buried. |
| Model quality (web) | 4 | 1,094 / 60k tris. SHADOW 160 / 3k, COLLIDER 802 / 16k. 9 materials with shared names, and glass is `MAT_GlassDark`, double-sided. Detail objects are `cm_collide = 0`, there are no zero-area faces, and the only coplanar pairs inside the model are underground bottoms. Against it: the south faces of the band, coping, curb and flashing lie in craig_417's north-wall plane at v -16.79 (defect 3). There is a 2 cm slot at the 411 junction (defect 5). |
| Signs | 4 | `SIGN_1` "★ UNION ★ GRILL ★", `SIGN_2` (happy-hour poster) and `SIGN_3` (etched logo) are all confirmed in the pano and placed right. Each is a 10-tri box with `text`, and the largest face points west. The gold-on-navy and white-on-navy styles need `data/signs.json` entries at integrate (proposed in NOTES). |

## Lidar metrics (re-run)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.026 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.161 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | 0.4897 | ≥ 0.95 gate ✘ (waiver), ≥ 0.97 target ✘ |
| iou_osm | 0.655 | |
| cells_lidar_only_beyond_1m | 395 | explained (411, corner block, Stern Building, Pepper Space, street trees) |
| cells_model_only_beyond_1m | 0 | 0 ✔ |

The worst cell is (-238, -18), where the model is 0.50 m high. It straddles the gap between `M_RTU_3` and `M_RTU_4`, so
it is DSM smear. Every other cell is within 0.5 m. Accepted.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. Integration order: until craig_417 is in, the procedural corner block swallows the south 1.9 m of the front.**
- **Where:** in `public/data/buildings.json`, way/172661493 (procedural, top Z 18.79) has its north edge running from
  (-264.115, -23.559) to (-249.167, -22.948). In grid G that is v -14.92 at u 0.59 and v -15.61 at u 15.5. That is
  1.2–1.9 m north of our south wall (v -16.80), and its west face (u 0.59) stands 0.29 m in front of our skin.
- **What happens:** until a hero replaces that box, it covers s 6.3..8.17 of our front. That is the south half of the
  south window, the south pier, the end of `SIGN_1` ("GRILL ★") and the fifth lamp (s 7.15). The awning (`F_W_awning`,
  out to u -0.70) and the rooftop curb and units near the south wall run into it. The other lane is building
  craig_417 (way/172661493, NORTH = -16.79), and once it is in, the problem goes away.
- **Fix (integrate step, not this lane):** integrate craig_413 in the same batch as craig_417, or after it. If craig_417
  slips, hold craig_413 back. The only other option is a footprint clip for way/172661493, and `data/overrides.json`
  has no such key today. Do not hide way/172661493: it is a real three-storey building.

### LOW

**2. The exposed south return under the band is grey masonry. The photo shows navy.**
- **Where:** `M_Main`'s south face from u 1.00 to 1.40, v -16.80, Z 4.29..8.77. The world strip runs from about
  (-263.54, -25.40) to (-263.14, -25.37). Above it, `M_SignBand` is already navy. craig_417's front is at u 1.40, so
  this 0.40 m strip (0.52 m with the skin) faces south onto the Sushi Fuku sidewalk. `s_return.png` and
  `st_front_s.png` show it as a light grey stripe beside the navy front.
- **Evidence:** pano `ApjC4…`, heading 118, fov 30: the Union Grill front stands proud of the white corner building,
  and its south end return is dark navy all the way down.
- **Fix (`src/facades.py`):** after `W.rect_s(W.mb, L, 0.0, OFF, ...)`, add a navy panel facing south at
  v = SOUTH - 0.005, from u FRONT - OFF to 1.42, Z_BASE..Z_BAND (for example `W.rect_s(W.mb, L, -0.42, OFF, Z_BASE, Z_BAND, 1, NAVY)`,
  which extends the existing return back to u 1.42). If craig_417's final ground-floor front comes forward of u 1.40, cut the panel back to it.

**3. The south faces share craig_417's north-wall plane (v -16.79).**
- **Where:**
  - `M_SignBand`: v0 = SOUTH + 0.01;
  - `F_W_coping`: SOUTH + 0.01;
  - `M_Curb_S`: CURB v0 = SOUTH + 0.01;
  - the south base flashing in `F_Roofs`: the `gprism` from (uF, SOUTH + 0.01) to (cu0_, SOUTH + 0.01).
  All four put a south-facing face at v -16.79, and craig_417's `M_Main` north wall is at NORTH = -16.79.
  `audit.txt` (COPLANAR OPPOSITE-FACING vs CRAIG_417) finds 5.18 m² (flashing), 0.54 m² (band) and 0.03 m² (coping).
- **What happens:** back-face culling hides these faces today, so nothing flickers. But it breaks the rule NOTES
  applied on the 411 side ("2 cm off so the two models never share a plane"), and the two volumes overlap by 1 cm.
  Any double-sided material or shadow pass would z-fight along the whole party wall.
- **Fix:** in `massing.py` / `facades.py`, start those four south faces at SOUTH + 0.03 (v -16.77). Alternatively, ask
  the craig_417 lane to set NORTH = -16.82, which also removes the 1 cm overlap of the main volumes. The verify numbers
  will not change.

**4. The roof pipe is a straight run across the roof. The top-down shows one curved cable.**
- **Where:** `F_Roof_detail`: the pipe at PU = 18.50 (u 18.45..18.55, v -16.55..-8.69, world about (-248.9, -24.0) to
  (-249.6, -15.0)) and its four sleepers at v -15.8 / -13.3 / -10.8 / -9.2.
- **Evidence:** Google satellite top-down at 35 m. A single black cable leaves the east side of the middle unit
  (`M_RTU_2`, about u 17, v -13). It curves south-east across the membrane and reaches the south party wall at about
  u 21–22, v -16.6. It does not cross to the north wall.
- **Fix:** replace it with a 3–4 segment cable lying on the membrane (ZR + 0.02..0.08), for example
  (16.9, -13.0) → (18.8, -14.4) → (20.6, -15.8) → (21.8, -16.55), and drop the sleepers.

**5. A 2 cm slot at the 411 junction shows the light grey `M_Main` north face.**
- **Where:** between our north wall (v -8.63 at the front, `M_Main` / `MAT_PaintedMasonry`) and craig_411's south wall
  (v -8.61), Z 4.29..9.77, starting at the front (u 0.88..1.0). World is about (-264.25, -17.26).
- **What happens:** looking obliquely along the front from the south, you see a hairline of light grey masonry
  between the navy front and 411's buff brick pier (`audit.txt` party-line rays: the slot is open down to M_Main).
- **Fix:** add a 0.03 m navy closer at the north end, from s -0.02 to 0, w -0.30..OFF, Z_BASE..Z_BAND, in `F_W_skin`.
  Or give M_Main's north face a `MAT_PaintNavy` strip over its first 0.3 m.

**6. The sign band's back face is navy. NOTES says plain painted masonry.**
- **Where:** `M_SignBand`'s east face (u 1.95, Z 8.88..9.77) and the coping's back edge. `roof_front.png` shows them.
- **Fix (optional):** give `M_SignBand` a second material slot and set its east face to `MAT_PaintedMasonry`. It is
  seen only from the roof and the neighbours' windows, and I have no photo of it.

**7. Hand-offs (not model defects).**
- `data/signs.json` (shared, integrate step): the `SIGN_1`–`SIGN_3` styles proposed in NOTES ("Sign styles"). Gold
  serif on navy for SIGN_1, white on navy for SIGN_2, cream etched-serif for SIGN_3. Check that the ★ glyph renders, or
  falls back cleanly.
- Integrate: the IoU waiver reason in NOTES stands as written. Integrate after craig_417, or with it (defect 1).
- Trees (integrate acceptance 5): the S Craig street tree at u -3..0, v -9..-10 has a crown that may reach the awning
  (to u -0.70) and the lamps. Run `tree_hero_clash.py --hero craig_413`.
- Landscape: the sidewalk cafe (a black railing with flower boxes about 2–2.5 m out, tables and umbrellas) and the
  parklet in the parking lane (wooden planters, railing, kerb barrier, orange tables). Both are clearly in the pano.

## Uncertainties (not scored as defects)

- The south bay (s 5.62..7.85) is modelled as one dark pane. From the south (pano `x5W3…`, heading 20), it shows lit
  glazing with pendant lamps and an orange poster on the glass, and it may hold a second (patio) door. From the west,
  the umbrella hides it. If the export pass wants it, it could be split into two lights with a mullion and a door leaf
  at the south end, but the evidence is weak.
- The door's octagon reads in the pano as a raised octagonal moulding, possibly with a small lite. The model's
  octagonal glass lite is close enough at sim distance.
- The bar front's folding windows are open in the pano. Closed glazing is a defensible static state.
- The rear: the door position, the lamp, and the shed and cabinet walls have no imagery. They are lidar plus estimates.

## Fixes after review (export pass, 2026-12-13)

All fixes are scripted in `src/massing.py` and `src/facades.py` (backups of the reviewed versions: `src/*_preexport.py.bak`).
`facades.py` was re-run headless and saved the .blend. Then `hero.mjs verify --accept-iou`, `stats`, `export`, `pack --glass-id`
and `manifest` were run. The read-only review audit was re-run as `renders/review/audit_after_fix.txt`.

| # | Severity | Status | What changed |
|---|---|---|---|
| 1 | medium | hand-off (not a model defect) | No model change. **The integrate step must land craig_413 together with or after craig_417 (way/172661493)**, or hold it back if craig_417 slips. Until then, craig_417's procedural box covers the south 1.9 m of our front. |
| 2 | low | fixed | The navy south return now runs back to u 1.42, past craig_417's front at u 1.40. It is a 5 mm box at s L..L+0.005 (v -16.805), with front, south and top faces, so it never shares M_Main's south plane. |
| 3 | low | fixed | Added `SOUTH_IN = SOUTH + 0.03` (v -16.77). `M_SignBand`, `M_Parapet_E`, `M_Curb_S`, `F_W_coping`, the rear coping and the south base flashing now start there. The audit finds 0 coplanar overlaps (same-facing or opposite-facing) against CRAIG_417, and 0 against CRAIG_411. |
| 4 | low | fixed | The straight pipe and its four sleepers are gone. In their place, one black cable (`MAT_MullionDark`, 7 cm wide) lies on the membrane at ZR+0.02..0.08 along (16.9,-13.0) → (18.8,-14.4) → (20.6,-15.8) → (21.8,-16.55). |
| 5 | low | fixed | A navy closer at the north end fills the slot against 411: s -0.015..0 (v -8.629..-8.614, 5 mm short of 411's plane), w -0.30..OFF, Z_BASE..Z_BAND, in `F_W_skin`. |
| 6 | low | fixed | `M_SignBand` has a second slot, `MAT_PaintedMasonry`, on its east (back) face. |

After the fixes:
- Verify: roof median 0.026 m, p95 0.161 m, model-only cells 0, IoU 0.4897, waived with the NOTES reason. Unchanged.
- Stats ok: 1,072 Blender triangles, shadow 160, collider 806, no collapse.
- Pack ok: 59 kB, 8 meshes / 9 primitives, 1,042 triangles, 9 materials, glass id 14 punched triangles.

The internal same-facing overlaps that remain are all hidden: bottom faces at Z_BASE under the terrain, and the parapet / curb bottoms inside the roof.
