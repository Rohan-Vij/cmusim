# 411 South Craig Street (`craig_411`, OSM way/172662340): independent review

Review pass 3, 2026-12-13. I did not build this model and I changed nothing in it. The .blend was never saved: every
probe and render ran in Blender `-b` from scripts with no `save_mainfile`. Scripts and output are in `renders/review/`:
- `audit.py` → `audit.txt`: per-object bounds in grid G, materials, `cm_collide`, `text`, massing closure and volume,
  coplanar same-facing overlaps (inside the model, and against `CRAIG_407` appended in memory from
  `blender/craig_407.blend`), `REF_terrain` along the front, through the passage and along the rear, the passage floor
  against the terrain, the rear cap against the membrane, and horizontal rays along the front from the N and S ends
  to find open box ends.
- `multi.py` (WORKBENCH, back-face culling on, REF hidden except the terrain, craig_407 appended for context):
  `top`, `obl000`–`obl315` (0 = from the north), `st_front`, `st_front_n`, `st_front_s`, `passage`, `passage_low`,
  `cornice_n`, `cornice_s`, `pediment`, `south_wall`, `rear`, `roof_e`, `roof_units`, `air_sw`.
- `verify.json`, `stats.json`: `hero.py verify` and `hero.py stats`, re-run. The numbers match NOTES.md.

Every render and the one Chrome session held a `render-lock.mjs` slot (owner `craig_411`), released afterwards.

Frame: grid G from NOTES.md, origin (-266.0, -8.75), TH 5.0°, +u east (away from S Craig St), +v north, front at
u 1.00, h = Z - 5.44. Model `CRAIG_411`: 33 mesh objects, 1,364 tris, 12 materials, `SIGN_1`–`SIGN_4`.

Evidence (Google imagery viewed only, nothing saved or traced):
- Street View Sep 2026, pano `ApjC4…` (west kerb opposite), heading 85 fov 70 and heading 62 fov 25.
- Street View Sep 2026, pano `7nfrLS…` (in front of 407, looking SE into the passage), heading 130 fov 50.
- Google 3D from the east over the 407 / 411 roofs: teal curb fans in a row along the north half, a light box toward
  the rear, units at the rear end. The rear wall itself never came into frame.
- Web: Phantom of the Attic Comics lists **411 S Craig St, 2nd floor**. The Pitt News describes it as a second-storey
  shop with no ground-level storefront ([timeout.com](https://www.timeout.com/pittsburgh/shopping/phantom-of-the-attic-comics-oakland),
  [pittnews.com](https://pittnews.com/article/118863/featured/comic-culture-finds-home-in-pittsburgh/)).

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median abs 0.068 m, p95 0.526 m, bias -0.057, 0 model-only cells. Footprint u 1.00..38.25 sits on the lidar walls and on 407's S wall line (0 coplanar overlaps with craig_407). The IoU gate miss (0.460) is the party-wall ring: `src/_audit.json` puts every lidar-only cell on 407, Union Grill or the street trees. **The waiver is justified.** |
| Massing | 4 | Flat roof draining south, front parapet with end piers and pediment, five curb fans, duct, three rear units. Google 3D from the east agrees on the fan row and the rear units. All 15 massing solids are closed with positive volume. The rear was not seen. |
| West front (S Craig St) | 4 | Matches the Sep 2026 pano bay for bay. Three upper windows at the right height (photo fit: sill ≈ 9.82, head ≈ 11.50, model 9.85 / 11.50). Grey belt course, bracketed grey cornice and pediment, brick parapet with capped end piers. White surround and fascia with the green-bordered GRAPOW panel, three-light window, noodle-mural bulkhead with the green tag, red "411" on the left jamb, brick pier against Union Grill. Small misses: projecting stone lintels and evenly spaced stone blocks where the photo shows flat brick heads and a stepped corbel band with pendant drops; a square boss where the tympanum has a fan ornament; a meeting rail the photo does not clearly show (defect 6). |
| South / east faces | 3 | The S party wall over Union Grill (brick, mural panel just behind the front, cornice return) reads right in `south_wall.png` and `st_front_s.png`. The rear is plain painted masonry with one door. Nobody has seen it, so it is plausible but unverified. |
| Roofs | 3 | Membrane plane, fans with hoods, duct on legs, unit louvres and grilles are all right, with no h-vs-Z mix-up. **Against it:** the rear edge cap is a flat box on a roof that falls 0.17 m toward the south. It floats 0.08–0.25 m over the membrane, leaving a see-through slot under it (defect 4, `roof_e.png`). |
| Entrances & street | 2 | The passage is open, flush and walkable: floor 5.03 against a sidewalk of 4.97–5.10 at the opening, so the worst riser is 0.06 m and nothing blocks the way to the glass. **Against it:** (a) the passage's layout is wrong. Grapow's glazed entrance is on the passage's **south side wall**, with the mural wrapping in under it, but the model puts a single door on the back wall and leaves the side walls blank (defect 1). (b) The upstairs entrance to Phantom of the Attic Comics, and its sign in the passage, are missing (defect 3). (c) The passage floor and the door bottom sit under the terrain (defect 2). |
| Ground contact | 4 | All skins start at Z 4.49, below every DEM cell, so nothing floats. Faults: the passage floor and back door are 2–10 cm under the terrain (defect 2), and the rear door sill is 2–4 cm under (defect 7). |
| Model quality (web) | 4 | 1,364 / 60k tris. SHADOW 200 / 3k, COLLIDER 879 / 16k. 12 materials with shared names; model-pack regroups them to 8 meshes. Glass is named `*Glass*` and double-sided. Detail objects are `cm_collide = 0`, and there are no zero-area faces. Coplanar pairs are all same-material (crown top / cap lip, parapet / piers inside the roof). **Against it:** the cornice crown, frieze and belt course have no end face at the N end (defect 5). |
| Signs | 3 | `SIGN_1` "GRAPOW / ^^ASIAN STREET FOOD", `SIGN_2` "ASIAN STREET FOOD" and `SIGN_3` "411" are confirmed in the pano and placed right. `SIGN_4` is a correct `(...)` note for the S-wall mural. All are ≤ 10-tri boxes with `text`. Missing: the lit Phantom of the Attic sign in the passage (defect 3). The light-on-white panels need `data/signs.json` styles at integrate. |

## Lidar metrics (re-run)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.068 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.526 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | 0.460 | ≥ 0.95 gate ✘ (waiver), ≥ 0.97 target ✘ |
| iou_osm | 0.701 | |
| cells_lidar_only_beyond_1m | 439 | explained (407, Union Grill, street trees) |
| cells_model_only_beyond_1m | 0 | 0 ✔ |

The worst residual cells (-249/-250, -9..-12, model 0.5–0.9 m low) are DSM smear around the duct and fan row at
u 16–17, as NOTES says. Accepted.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The entrance passage has the wrong layout. Grapow's entrance is on the passage's south side wall, not the back wall.**
- **Where:** `F_PB_skin` / `F_PB_detail` (door, transom, push bar, menu board on the back wall, u 4.00, v -2.17..-3.33,
  world about (-261.8, -11.1)). `M_Base`'s passage side walls are plain `MAT_PaintedMasonry`: north v -1.45, south
  v -4.09 (world (-264.65, -12.74)..(-261.66, -12.48)), u 1.00..4.00. Built in `src/facades.py`, "entrance passage".
- **Evidence:**
  - Pano `7nfrLS…`, heading 130, looks SE into the passage. Its south side wall carries a **glazed shop front in a dark
    frame** (a glass door and fixed light) that runs back from just behind the white "411" jamb. The orange noodle
    mural continues on the bulkhead into the passage.
  - The north side wall is grey-painted brick (the model's dark grey is fine).
  - The passage soffit is light: white or pale grey, not dark.
  - Pano `ApjC4…`, heading 62, fov 25: the same glazing appears edge-on beside the 411 jamb.
  - I could not see the back wall in either pano, but the comics shop upstairs needs a street door, and the passage is
    the only opening (defect 3).
- **Fix (in `src/facades.py`):**
  - Add a second `Wall` on the passage south side, from (FRONT, NV1) to (UB, NV1), outward = north (into the passage).
    On it, build a dark-framed storefront, about u 1.15..3.85, Z 5.03..7.7:
    - a single glazed door at its east end (≈ u 2.9..3.8, head ≈ 7.25 with a transom);
    - fixed glass over a 0.6–0.9 m `MAT_MuralOrange` bulkhead in the west part.
    - Use `MAT_GlassDark` / `MAT_MullionDark`. Keep the glass in the collider so the walk stops at it.
  - Replace the glazed back-wall door with a plain dark stair door (solid or half-lit, `MAT_MullionDark`, about 1.0 ×
    2.2 m) for Phantom of the Attic upstairs. Mark it as an estimate in NOTES.
  - Move or drop the menu board.
  - Put the passage soffit (M_Main's bottom face over u 1..4, v -4.09..-1.45, now `MAT_PaintedMasonry`) and the
    fascia-to-soffit reveal in `MAT_TrimWhite`. M_Main already has its own material slot for that face.
  - Update NOTES "Entrances" (two public doors in the passage).

**2. The passage floor, the back door and its frame sit below the terrain.**
- **Where:** `F_Passage_floor` (top Z 5.03, u 0.88..4.00, v -4.09..-1.45) and the door bottoms on the back wall
  (`Z_FLOOR = 5.03` in `src/facades.py`). Any new south-wall door from defect 1 gets the same problem if it reuses
  `Z_FLOOR`.
- **What happens** (`audit.txt`, PASSAGE FLOOR): the terrain inside the passage rises toward the back and toward the
  north. It is 5.10 at the NW corner of the opening, 5.13 at the NE corner and 5.07–5.11 along the door line
  (u 3.9, v -2.2..-3.4), against a flat floor at 5.03. Over most of the passage the terrain is 1–10 cm above the
  stone slab, and the door bottom rail and frame foot are buried 4–8 cm. The sim draws the same 1 m DEM, so the
  sidewalk surface runs into the passage in patches and cuts the bottom off the door. `passage_low.png` shows the
  patchwork and the buried door foot. Walking still works.
- **Fix:** take the floor from the terrain, as craig_414 / craig_418 did. Build `F_Passage_floor` with per-corner tops
  = max terrain within ±0.3 m of each corner + 0.01:
  - about 5.11 (NW), 5.14 (NE), 5.09 (SE), 5.00 (SW);
  - or one plane through those points; a flat 5.15 would leave a 0.18 m lip at the SW corner of the opening.
  - Set each door sill to the floor at its jamb + 0.01 (back door ≈ 5.12; south-wall door ≈ 5.10).
  - Re-run `renders/review/audit.py`: the floor must be ≥ the terrain at every probe, and the riser at the opening
    edge (u 0.88) must stay ≤ 0.15 m.

**3. Phantom of the Attic Comics (2nd floor) is missing, and NOTES' "tenant correction" is wrong.**
- **Where:** NOTES.md ("Tenant", "Tenant correction": "There is no comics shop in this building"), the passage (no sign),
  the upper floor.
- **Evidence:**
  - Pano `ApjC4…`, heading 62, fov 25: inside the passage, behind and left of the "411" jamb, there is a lit box sign
    about 0.8 × 1.1 m. It reads **"PHANTOM OF THE ATTIC"** (yellow/red letters on cream), with smaller lines under it
    (new comics Wednesdays, "the 411 on Craig"; partly legible). It sits on the passage wall near the back, centre
    about Z 6.3, face toward the street / south.
  - Phantom of the Attic Comics' own listings give 411 S Craig St, 2nd floor, with no street-level storefront.
  - The workflow note was right. The games shop across the street (406 S Craig, in craig_410) is a separate business.
- **Fix:**
  - Add `SIGN_5`: a ≤ 48-tri panel on the passage wall where the pano shows it, `text` `PHANTOM\nOF THE\nATTIC`, in
    `CRAIG_411_SIGN_DETAIL`, `cm_collide = 0`.
  - Correct NOTES: upper floor = Phantom of the Attic Comics, reached by the stair door in the passage (defect 1).
  - Propose a `data/signs.json` style at integrate, e.g. `{ "font": "sans-bold", "colour": "#c0392b",
    "background": "#f3e7c4" }`.
  - Optional: give the manifest name a subtitle such as "Grapow / Phantom of the Attic Comics".

### LOW

**4. The rear roof-edge cap floats 0.08–0.25 m above the membrane, with a see-through slot under it.**
- **Where:** `F_Roofs`, the E-edge `gbox(RM, REAR - FL_W, REAR + OFF + 0.04, vs(REAR) - 0.03, NORTH, z_top_e - 0.02,
  z_top_e + 0.05, METAL)`, u 38.0..38.41, world (-227.2, -13.6)..(-227.8, -6.7). `F_E_skin` rises flat to
  `z_top_e` = 13.114.
- **What happens** (`audit.txt`, EAST CAP): the cap bottom is 13.094 everywhere, and the membrane at u 38.15 falls from
  13.01 (N) to 12.84 (S). Gaps: 0.08 at v -1.35, 0.15 at v -4, 0.20 at v -6, about 0.25 at the S end. The E skin is a
  single quad facing east, so from the roof or the 407 / Union Grill side you look through the slot into the yard. At
  the SE corner the cap sits 0.25 m above the sloped S flashing as a separate plank (`roof_e.png`).
- **Fix:** follow the roof, as the S flashing does. Give the E skin top per-end Z = `ZR(REAR, v) + 0.10`, and build the
  cap with `gprism(..., lambda u, v: ZR(u, v) + 0.07, lambda u, v: ZR(u, v) + 0.14, METAL)`. Or close the slot with an
  inward-facing parapet back face from the membrane up to the cap.

**5. The cornice crown, frieze and belt course have no end face at the north end.**
- **Where:** `F_W_skin`: the crown `W.box(0.0, L + CRN_P, OFF, OFF + CRN_P, *Z_CRN, CORN, "FTDR")`, the cap lip, the
  frieze (`"FTDR"`) and the belt course (`"FTDR"`), all starting at s = 0 (v -1.25), w 0.12..0.45, Z 12.33..12.85 and
  9.55..9.72. World about (-265.2, -9.9).
- **What happens:** horizontal rays from the north at Z 12.7 / 12.8 (`audit.txt`, with and without craig_407 present)
  pass straight through the crown's end. Nothing of 407 covers it: 407's face is flat at u 0.88 there. Seen from the
  407 sidewalk looking south and up, the crown's 0.33 × 0.23 m end is a see-through notch over the N end console. The
  belt course has a 0.07 × 0.17 m notch.
- **Fix:** add `"L"` to those boxes' sides (`"FTDLR"`), or end them with a closing return block at s 0..0.05.

**6. Small front-detail misses (optional).** From pano `ApjC4…`, heading 85:
- **Lintels:** the upper windows have flat brick heads. There are no projecting stone lintels: drop the 0.22 m
  `MAT_Concrete` lintels, or make them flush (0.005 m proud).
- **Corbel band:** under the cornice is a stepped brick dentil band with pendant corbel drops aligned with the piers
  between the windows (about 4: at each end and between the bays). Replace the 8 evenly spaced stone blocks with
  about 4 brick drops at s ≈ 0.6, 2.7, 5.0, 6.8, in `MAT_BrickBuff`.
- **Tympanum:** the pediment shows a semicircular fan / sunburst ornament. A half-disc panel (8-segment fan) would
  replace the square boss.
- **Meeting rail:** the two visible upper windows read as single large panes (modern replacements). Consider dropping
  the meeting rail (`bars_z`). Low confidence: the tree and reflections hide the frame.

**7. The rear service door sill is 2–4 cm under the yard.**
- **Where:** `Z_YARD = 5.80`, door s 2.60..3.60 from the S corner (v -5.6..-4.6), world about (-227.45, -10.5).
- **What happens:** the terrain at the skin is 5.80–5.84 across the door (`audit.txt`, REAR terrain).
- **Fix:** sill = max terrain across the jambs at u 38.37 + 0.01 ≈ 5.85.

**8. Hand-offs (not model defects).**
- `data/signs.json` (shared, integrate step):
  - the `SIGN_1`–`SIGN_3` styles proposed in NOTES (green on white, white on green, red "411");
  - the `SIGN_5` style from defect 3.
- Integrate: the IoU waiver reason in NOTES stands as written.
- Landscape: the street tree in front (v -4.5..-1.75) and the larger SW tree, the lamp post, the pay-parking sign, the
  newspaper box and the A-frames. Union Grill's streetery deck starts just south of our front.

## Uncertainties (not scored as defects)

- The passage depth (3.0 m) and the back wall: dark in every pano, not measurable. The south-wall storefront extent in
  defect 1 is from one oblique pano (±0.4 m).
- The rear elevation, its door and any rear stair: no imagery (Google 3D never framed it, and there is no pano on
  Zebina Way).
- The upper floor's windows facing the street are Phantom of the Attic's shop. Their interiors are not modelled, which
  is fine.

## Fixes after review (export pass, src/facades.py, re-run end to end)

1. **Passage layout (defect 1, medium): fixed.** Grapow's entrance now sits on the passage **south side wall** (wall `PS`,
   v -4.09, facing north). It is a dark-framed storefront from u 1.15 to 3.85, up to Z 7.70. The glazed door (u 2.88..3.78, head 7.25, glazed
   transom, pull handle, stone threshold) is at the east end. To the west is fixed glass over a 0.75 m `MAT_MuralOrange` bulkhead.
   The glass and frame stay in the collider. The back wall now has a plain dark **stair door** (1.0 x 2.2 m, grey metal
   frame, at s 0.25..1.25 from its N end) for the upstairs shop, marked as an estimate. The menu board is gone. The soffit
   (M_Main bottom face) is `MAT_TrimWhite`. Coplanar check: the door backing panels sit 2.5 cm behind the leaf and glass.
   0 new overlaps.
2. **Passage floor under the terrain (defect 2, medium): fixed.** The floor top is a plane fitted to REF_terrain over
   the passage, lifted so it is >= terrain + 0.01 everywhere. The corners are NW 5.114, NE 5.175, SE 5.076 and SW 5.015. Audit, 25 sample
   points: the floor is 0.012..0.05 above the terrain everywhere. The riser at the front edge (u 0.88) is <= 0.05 m. Each door sill =
   the floor at the higher jamb + 0.01, with a stone threshold down to the lower jamb.
3. **Phantom of the Attic Comics (defect 3, medium): fixed.** Added `SIGN_5` (10 tris, `cm_collide 0`, text
   `PHANTOM\nOF THE\nATTIC`): a 0.8 x 1.1 m box sign, 0.10 m deep, at Z 5.75..6.85 on the passage north wall
   (u 3.05..3.85), beside the stair door. NOTES "Tenant" / "Tenant correction" / "Entrances" are corrected. Proposed
   signs.json style: sans-bold #c0392b on #f3e7c4, glow (NOTES "Sign styles").
4. **Rear cap (defect 4, low): fixed.** The E skin top follows ZR + 0.10 (a sloped strip over the flat skin). The cap is a
   gprism from ZR - 0.03 to ZR + 0.12, like the S flashing. Audit: the cap bottom is 0.03 under the membrane at every v (was
   +0.08..+0.25 above it).
5. **Open cornice / belt ends (defect 5, low): fixed.** The crown, cap lip, frieze, belt course and corbel band now have
   the `L` end face. Audit rays from the north at Z 12.7 / 12.8 hit the closed end (F_W_skin, front-facing), with and
   without craig_407.
6. **Front details (defect 6, low): fixed.** The stone lintels are dropped (flat brick heads). The 8 stone blocks are
   replaced by a stepped brick corbel band and 4 pendant brick drops (s 0.60, 2.70, 5.00, 6.95). The square boss is
   replaced by an 8-segment half-disc fan with a hub. The upper windows' meeting rail is dropped.
7. **Rear door sill (defect 7, low): fixed.** Sill = max REF_terrain across the jambs just outside the skin + 0.01 = 5.852.

After the fixes: `hero.mjs verify` gives IoU tolerant 0.460 (waived: the attached neighbours 407 S Craig and Union Grill,
and the street trees), roof median 0.068, p95 0.526, model-only cells 0. `hero.mjs stats`: ok, 1,465 triangles, shadow
200, collider 943. Pack: ok, 75.6 kB, 8 meshes / 11 primitives, 1,415 tris. Check renders: `renders/review/fix_passage_s.png`,
`fix_passage_n.png`, `fix_front.png` (WORKBENCH, inside the render lock).
