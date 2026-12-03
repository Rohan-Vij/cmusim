# Donner House: independent fidelity review

Reviewer pass 3, 2026-12-02 (resumed run; the massing and facade passes were done). I reviewed the model only and
changed nothing in it. The .blend was never saved: every probe and render ran from scratch scripts in Blender `-b`
with no `save_mainfile`. The scripts are `renders/review/audit.py` (object audit, buried-glass check, coplanar scan,
lidar-only classification) and `renders/review/multi.py` (renders). Every render and the Chrome session held a
`render-lock.mjs` slot (owner `donner_house`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are grid G from NOTES.md (TH = +28.9°):
`x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`. Model: `DONNER_HOUSE` in `blender/donner_house.blend`
(42 mesh objects, 22,418 tris, 7 materials, 3 signs), built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify donner_house` and `hero.mjs stats donner_house`, re-run by me (numbers below).
- `renders/review/audit.py`:
  - G bounds of all 42 objects, plus their bottom vertices against the DEM
  - massing closure: 4 volumes, 0 non-manifold edges, all with positive volume
  - every vertical `*Glass*` face whose bottom is > 0.15 m below the DEM 0.6 m outside it (buried openings)
  - a coplanar scan across objects (≤ 5 mm, normals within 2.5°)
  - a re-run of verify's two masks that sorts each lidar-only cell by return count, spread and height
    (`renders/review/lidar_only.json`)
- DEM profiles (bilinear, ref.json) along the pavilion fronts, the west stair, the east end and both long faces.
- WORKBENCH renders in `renders/review/` (REF hidden except terrain):
  - `top`, plus 8 obliques `obl000`…`obl315`, 130 m out and 95 m up, looking at G (228, −520); the number is the world
    heading the camera looks toward.
  - Eye-level: `sw_street`, `pav_w`, `pav_s`, `se_street`, `se_stair`, `e_end`, `rear_n`, `rear_col`, `w_stair`,
    `sw_notch`.
- Google Maps, viewed only, nothing saved or traced:
  - satellite top-down at about 180 m (Google 3D tiles loaded only partly again, so no usable 3D obliques)
  - Street View **Nov 2024**: 5115 Margaret Morrison St (G ≈ (228, −552), looking N at the pavilion's south end and
    the step), 5172 (G ≈ (205, −545), looking NE at the pavilion's west front), 5119 (SW corner, looking NE)
  - Street View **Nov 2017**: the SE corner on the walk (G ≈ (286, −536), looking W at the east end and the SE glass
    stair), and the rear parking court (G ≈ (215, −490), looking SSE at the colonnade)

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median \|r\| 0.03 m, p95 0.07, bias −0.03, 0 model-only cells, model max 31.00 against DSM 31.06. Tolerant IoU 0.866 misses the 0.95 gate, but the 253 lidar-only cells are trees, hedges and two small site structures (see Lidar metrics); every bar and pavilion wall sits on the raw points. |
| Massing | 4 | The two offset bars, the 1.9 m step, the L-shaped one-storey pavilion, the SW notch and both RTUs match the satellite top-down and the lidar. Missing: the low glazed-brick entry structure in the SW notch (defect 6). |
| Long faces (S and N) | 4 | One window per ~1.46 m bay per floor with a lower sash and a tall spandrel, white fins, 4 rows on the east bar over its sunken lawn and the teal strip on the step face all match the 2024 and 2017 panos. EB_S_up over the pavilion is blank but carries 2 window bays on floors 2–3 (defect 5). |
| Pavilion | 2 | The south end (pale mint tile, "DONNER HOUSE" letters top-left, 2 lamps at the top corners, plaque low right) is right. But the whole west front, including the entrance doors, is sunk 1.3–1.9 m below the walk (defect 1), and the fascia is much heavier than the real thin coping (defect 10). |
| East end / SE stair | 2 | The SE glass stair is on the S face only; the model also glazes the south 4.3 m of the east face and puts the stair door there, 0.3–0.45 m above grade. The real east face is solid teal brick with one door at the low grade and a lamp (defect 3). |
| West end / west stair | 3 | The glass stair on the N/W/S faces of the notch is right in shape. Its W-face door floats 1.3–1.9 m above grade (defect 2), and the low entry structure in the notch is missing (defect 6). |
| Rear (colonnade) | 3 | Square pale-green columns about every 6 bays, the clerestory band, doors, the slab edge and the glazed lounge stack match the photosphere and the 2017 parking-court pano. The recessed back wall is painted pale green in reality; the model shows the white massing face (defect 7). |
| Roofs | 4 | Flat roof at the lidar level, perimeter coping on the lidar ring, both RTUs and the 3 lidar vents. The membrane is too dark against the satellite (off-white with stains) (defect 9). |
| Ground contact | 2 | Massing and skins are buried 0.3–7.8 m everywhere, and the colonnade doors sit on grade. But the pavilion's west storefront/doors are buried 1.3–1.9 m, the west-stair door floats 1.3–1.9 m, and the east-end door floats 0.3–0.45 m (defects 1–3). |
| Model quality (web) | 4 | 22,418 / 60k tris, 7 materials, all opaque materials back-face culled, `MAT_GlassTeal` double-sided, glass naming ok. `SIGN_1`/`SIGN_2` are 10-tri panels with `text` = "DONNER HOUSE" and `cm_collide = 0`; `SIGN_3` is a `(` note. SHADOW 96 / 3,000, COLLIDER 12,020 / 16,000. Massing closed. One systematic coplanar pair: the sill tops against the reveal bottoms on ~420 windows (defect 8). |

## Lidar metrics

`hero.mjs verify donner_house` (re-run 2026-12-02):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.03 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.07 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.03 m | |
| iou_lidar (raw) | 0.7532 | |
| iou_lidar_tolerant | **0.8657** | ≥ 0.95 gate ✘, needs `--accept-iou` |
| iou_osm | 0.8556 | |
| cells lidar-only > 1 m | 253 | see below |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 31.00 / 31.06 | |

My classification of the 253 lidar-only cells (all in the 6 m ring; none inside OSM; `renders/review/lidar_only.json`):

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 152 | tree crowns at both ends and S of the pavilion |
| DSM > 26.5 m | 9 | tall crowns (u > 274 and u < 182) |
| DSM only, no class-1 points | 16 | interpolation next to crowns |
| solid > 4 m | 54 | 37 are the small round trees between the east bar and the street (u 237.5–267.7, v −526.5…−531.6, 22.3–25.8 m, the crowns in the 5115 pano); 7 are trees past the east end (u 274.7–276.9); 6 are the NE low structure (u 271.6–272.9, v −505.7…−508.8, top 18.2–18.9, 4.3–5.3 m above the falling rear grade); 3 are the SW notch structure (u 180.5–182.9, v −513.1…−519.0, 22.7–25.7, mixed with crowns); 1 is at the pavilion's SW corner (crown) |
| low (2.5–4 m) | 22 | 7 are the clipped hedge S of the west bar (u 213–218, v −521, 21.6–21.8); 4 the NE structure; 2 the SW notch structure; the rest hedges/shrubs S of the east bar |

Defect 6 would cover about 5 cells. The NE structure (u 270–275, v −512…−497) stays unexplained: Street View from the
SE (2017) shows only the sunken lawn's retaining wall and railing; nothing at the NE corner was visible. **The waiver
in NOTES.md is fair.**

Worst roof cells are all ≤ 1.0 m and are vent pipes and coping edges: (424, −347) model 29.42 / lidar 30.42 and
(422, −347) 30.00 are the vent pair at G ≈ (202, −509); (462, −340) 30.28 is the vent at G ≈ (240, −521). Nothing to fix.

## Prioritized defects

### HIGH

**1. The pavilion's west front (with the main entrance doors) is buried 1.3–1.9 m below the walk.**
- **Where:** `F_PV_W_skin` / `F_PV_W_detail` (`DONNER_HOUSE_FACADE_W` / `_ALU_DETAIL`), u 221.1, v −517.85…−535.0.
  Glass bottom 17.97, detail bottom 18.27 (zg = 18.22). Render: `renders/review/pav_w.png`.
- **Cause:** `pav_glazed()` takes `zg = W.ground(s0, s1, w=1.0)` with the default `fn=min`. The minimum comes from
  the west bar's sunken areaway at the front's north end (u 219.5–220.5, v −518…−520: DEM 18.2–19.0). Along the front
  itself (0.6 m out) the DEM is 19.25 (v −519.6), 19.78 (v −523), 19.85–19.89 (v −526…−533).
- **Effect:** the kick panels and small-lite bands of bays 2–5 are entirely underground, and the double door in the
  north bay (18.27–20.57) shows only about 1.0–1.3 m above the walk.
- **Evidence:** Street View Nov 2024 from 5172 Margaret Morrison St: the walk runs level straight into the glass
  doors at the front's north end. The audit flags 5 `MAT_GlassTeal` faces buried 1.28–1.92 m.
- **Fix** (`facades.py`, `pav_glazed`/`pav_bay`):
  - Take the ground per bay: `zg_k = max(W.g(s, 0.6) for s in (s0_k + 0.1, mid, s1_k − 0.1))`, about 19.3 for the
    door bay and 19.8–19.9 for the others. The posts and the glass already start at `zg − 0.3`, so keep that.
  - The door bay's door bottom is at the walk level, `zg_k + 0.02`.
  - Apply the same per-bay ground on `PV_E`. Its south glazed bay is buried 0.27–0.40 m (DEM 17.9–18.7 falling
    north into the sunken lawn).
  - Re-render `pav_w` and check that no `*Glass*` face is below grade (re-run `audit.py`; the BURIED list must be empty).

**2. The west glass stair's door floats 1.3–1.9 m above grade.**
- **Where:** `F_Stair_W_detail` / `F_Stair_W_skin`, u 182.7, door at v −508.3…−510.1 (s 3.13–4.93). The curtain
  bottom is 16.27 (`W.ground(fn=max) + 0.15`, the max is at the face's south end, 16.1). The DEM at the door is
  14.4–15.0. Render: `renders/review/w_stair.png` (the door transom hangs in mid-glass).
- **Evidence:** DEM profile along u 182.1: 14.29 (v −505) … 15.01 (v −510) … 16.25 (v −513). Trees hide the W face in
  every pano, so whether this face has a door at all is unconfirmed. The street entrance to the stair is the low
  structure in the SW notch (defect 6).
- **Fix:**
  - Start each stair face's curtain at `W.ground(fn=min) + 0.15` (14.25 on Stair_W, about 14.5 on Stair_N) and let
    the brick plinth follow the grade. Or keep the curtain bottom and drop only the door: door bottom
    `W.g(mid, 0.6) + 0.02` (about 14.8), with the curtain extended down to it locally.
  - If the export lane cannot confirm a W-face door, drop it. The S face (into the notch structure) is the likelier
    entry.

### MEDIUM

**3. East end: the glass curtain and door on the east face do not exist. The SE stair is glazed on the S face only.**
- **Where:** `F_EB_E_skin` / `F_EB_E_detail`, u 273.6, glass at v −524.85…−520.6 (s 0.1–4.35, 17.71–29.07), door at
  s 1.3–3.1, 0.23–0.58 m above the DEM (17.26–17.40). Renders: `e_end.png`, `se_stair.png`.
- **Evidence:** Street View Nov 2017 from the SE corner walk, looking W:
  - The stair's gridded glass (about 3 columns, full height) is on the S face at its east end, with a white door at
    its base on a landing behind the railing of the sunken lawn's retaining wall.
  - The east face is solid teal glazed brick to the corner. It has one door at the low grade, about mid-face, with a
    wall lamp above it.
- **Fix** (`facades.py`, EAST BAR):
  - Remove `glass_curtain` from `EB_E`; `finish(w, "E", m=BRICK)` only.
  - Add a door at s ≈ 6.0–7.0 (v ≈ −518.9…−517.9): `MAT_GlassTeal` or a metal panel, bottom `W.g(s, 0.6) + 0.02`
    (about 17.0), 2.2 m tall, with an ALU frame and a `MAT_MetalPanel` lamp box 0.6 m above the head. Cut it as a hole
    in the brick skin.
  - Give the `EB_S` stair curtain (u 269.5–273.5) `door=(…)` at its bottom centre. Its bottom (max grade + 0.15,
    about 17.85) is right for the landing.

**4. Two "green" brick colours, and the step faces are white.**
- **Where:**
  - `MAT_GreenGlazedBrick` (0.70, 0.81, 0.75) is used for the bar ends `WB_W` and `EB_E`, the stair plinths
    (`Stair_*`), the step faces `Step_W` and `Step_S`, `EB_W`, and the pavilion.
  - Renders: `fac_sv5120.png`, `pav_s.png`, `e_end.png`.
- **Evidence:**
  - The pavilion's south and east walls are a pale mint tile (5115 pano, Nov 2024), so the current colour fits them.
  - The east end is a clearly darker, saturated **teal** glazed brick (SE pano, Nov 2017), about (0.33, 0.58, 0.56)
    in shade. The SW notch structure's brick is the same teal (5119 pano, 2024).
  - The step faces over the pavilion (`Step_S` u 222.3–231, `EB_W`) are white-painted like the long faces (5115 pano).
- **Fix:**
  - Use `m=STUCCO` for `Step_S`, `Step_W` (its non-glass part) and `EB_W`.
  - Either add `MAT_TealGlazedBrick` (0.33, 0.58, 0.56, rough 0.35) for `EB_E`, `WB_W`, `Stair_*` and the notch
    structure (8 materials, still within the ≤ 8 visual meshes after pack), or, to stay at 7, darken the shared
    `MAT_GreenGlazedBrick` to about (0.52, 0.70, 0.66). That is a compromise between the mint pavilion and the teal
    ends.

**5. EB_S_up (the east bar's south face over the pavilion roof) is blank; it carries 2 window bays on floors 2–3.**
- **Where:** `F_EB_S_up_skin`, u 231.0–234.6, v −524.95, 23.6–29.42, plain `MAT_Stucco`. Render: `pav_s.png`.
- **Evidence:** 5115 pano, Nov 2024. Above the pavilion's east half, the east bar's face (its top in line with the
  rest of EB_S) shows 2 finned bays with teal windows on both upper rows. East of them, the first ~3 bays of EB_S
  over u 234.6–239 are blank white panels on the upper floors.
- **Fix:** build `EB_S_up` with `long_face(w, "S", grid(w, EB["u1"], −1, EB_STEP, EB["u0"], PV["u1"]), ALL, LV[2:],
  ZP)` + `finish(…, z0=ZP)`. Optionally pass a `glazed` that is False for the bays at u 234.6–239.0 on floors 2–3 of
  `EB_S`.

**6. The low entry structure in the SW notch is missing.**
- **Where:** SW of the west stair: u ≈ 180.0–185.25, v ≈ −519.0…−513.2 (world about (409.3, −367.4) to (414.0,
  −361.8)). There is nothing there in the model. Render: `sw_notch.png`.
- **Evidence:**
  - Lidar returns at 19.9–22.8 m, 3.5–5.3 m over the DEM (16.5–18.1): (179.6, −512.6) 19.94, (181.3, −515.8)
    22.69, (182.9, −519.0) 22.84 and (183.0, −516.8) 21.06. NOTES.md calls these "low returns in the SW notch
    (19.5–19.8)".
  - Street View Nov 2024 from 5119 Margaret Morrison St shows a one-storey teal glazed-brick enclosure at the SW
    corner, at street level, with a pipe railing on the landing beside it.
- **Fix:**
  - Add a massing volume `M_SW_Entry`: u 180.3–185.25, v −518.8…−513.2, top ≈ 21.2 (check against the raw points in
    `src/_pts.npy` first), brick skin all round.
  - Add a door on its S face at walk level (≈ 18.0–18.5, DEM at v −519.5), a coping, and a `MAT_MullionSilver` pipe
    rail (`cm_collide = 0`) along the landing edge on its W side.
  - It feeds the shadow proxy. Re-run verify: `cells_model_only_beyond_1m` must stay 0.

**7. The colonnade's recessed back wall is white; in reality it is painted the same pale green as the columns.**
- **Where:** behind the columns on `WB_N` (u 185.25–233.4, v −505.15) and `EB_N` (u 233.4–273.6, v −512.2),
  z grade → 17.15. The massing face (`MAT_Stucco`) shows there. Render: `rear_col.png`.
- **Evidence:** Street View Nov 2017, rear parking court: the ground storey under the slab is a pale green wall with
  the clerestory band near the soffit and pale-green metal double doors. The columns are the same green.
- **Fix:** in `colonnade()`, add `W.mb.rect_w(s0, s1, zg, Z_BEAM − 0.90, 0.01, 1, GREEN)` (and the 0.10 strip above
  the clerestory) as a skin 1 cm proud of the massing. Use the same skin on the colonnade part of `WB_E`. Doors stay
  in front at w 0.03.

### LOW

**8. Coplanar sill tops and reveal bottoms on every long-face window (about 420).**
- **Where:**
  - `F_{WB_N,WB_S,EB_N,EB_S,WB_E}_detail` against `_skin`: 108 / 104 / 96 / 96 / 20 hits, at z = L + 1.10
    (e.g. 18.70 on floor G).
  - The sill box top (`MAT_MullionSilver`, w G_W…OFF+0.06) coincides with the skin hole's reveal bottom
    (`MAT_Stucco`, w G_W…OFF). That makes an 8 cm × 1.1 m z-fighting strip per window, seen from above.
- **Fix:** in `long_face`, make the sill `za − 0.05 … za + 0.01`, or start it at `w = OFF`.
- The other coplanar pairs are hidden or same-material: the coping bottoms at 29.32 inside the roof, the RTU bottoms,
  and the slab tops at 17.6.

**9. The roof membrane is too dark.** `MAT_RoofMembrane` is (0.55, 0.55, 0.53). The satellite shows both bars'
roofs off-white / light grey with brown staining, and the pavilion roof darker brown-grey. Set it to about
(0.74, 0.72, 0.68). One shared roof material is fine; do not add one for the pavilion.

**10. The pavilion fascia is too heavy.**
- **Where:** `pav_fascia` makes a 0.78 m band (23.20–23.98) that projects 0.45 m on all three sides.
- **Evidence:** in the 5115 pano the south and east walls end in a thin white coping, about 0.3 m. In the 5172 pano
  the west front has a thin canopy slab that projects about 1 m over the doors.
- **Fix:** on S and E use 23.62–23.98 with 0.08 projection. On W use a 0.30 m slab, 23.65–23.95, projecting 1.0 m,
  that keeps `MAT_Stucco` on its soffit.

**11. Pavilion west storefront pattern (uncertain).** The model follows the 1950s archive: a tall pane over a band
of 3 small lites over a kick panel. In the 2024 pano (5172) the bays read as a clear glazed upper zone over a lighter
lower zone. That could be blinds or opaque panels; reflections make it hard to judge. Re-check after defect 1, when
the bays have their true 3.4 m height (≈19.85–23.2). If it is still unclear, keep the archive pattern but lift it
with the bays.

**12. Sign style for integrate.** `SIGN_1` / `SIGN_2` "DONNER HOUSE" are spaced, silver-grey metal capitals on the
mint tile (5115 pano). Add a `data/signs.json` style: light metal, wide letter-spacing, no panel colour. `SIGN_3` is a
dark red CMU sign about 1.3–1.9 m above the walk near the SE corner. Its wording is not legible in any pano, so keep
the `(` note.

**13. Site items (landscape, not this hero).** These go to the landscape spec:
- the sunken lawn along EB_S with its concrete retaining wall and pipe railing
- the exterior steps with railing down along EB_S at the pavilion's east side (u ≈ 235–238)
- the clipped hedges along both long street faces

## Notes for the export lane

- The verify gate needs the waiver. Suggested wording: `--accept-iou "253 lidar-only cells, none inside OSM: 177 are
  tree crowns at both ends and S of the pavilion, 37 the small trees between the east bar and the street, ~20 the
  clipped hedges, ~10 the NE low site structure (u 270-275, v -512..-497) and ~5 the SW notch entry; no missing Donner
  volume (review: renders/review/lidar_only.json)"`.
- Fix in this order:
  - Defects 1–3 (ground contact and the east end) in `facades.py`.
  - Then 4, 5, 7 and 8.
  - Then 6 (a `massing.py` volume plus its skin in `facades.py`).
  - Then re-run `hero.mjs verify`, `stats`, `export` and `pack`, and re-run `renders/review/audit.py`: BURIED must be
    empty, and there must be no COPLANAR line with `MAT_Stucco` against `MAT_MullionSilver` at a sill height.
- Budgets have plenty of room: about +1.5k tris against 60k, collider 12k / 16k. If you add `MAT_TealGlazedBrick`
  (defect 4), the pack goes to 8 visual meshes, which is the limit.
- Manifest `sources`: the three published links in NOTES.md (Architect magazine, CMU Housing, CMU Archives
  GPC_0000000181).

## Fixes after review

Export pass, 2026-12-02. All fixes are scripted: `src/massing.py` (new volume, roof colour) and `src/facades.py`
(re-run with `blender -b blender/donner_house.blend --python blender/reference/donner_house/src/facades.py`, which
re-execs the massing, rebuilds every facade collection, sets box UVs (1 unit = 1 m) on every mesh, runs the lidar
check and saves). Pre-fix copies of both scripts were kept out of the repo. Check renders (WORKBENCH, `multi.py`
views, under the render lock) are in `renders/fix/`.

| # | Defect | Fix |
|---|---|---|
| 1 | Pavilion west front / doors buried | `pav_glazed` takes the ground per bay: floor = max DEM 0.6 m out at 3 points + 0.05 (door bay + 0.02). Kick panels, thresholds and posts run down to the bay's lowest grade − 0.3; glass starts at the bay floor. Same on `PV_E`. `audit.py`: BURIED list empty. |
| 2 | West-stair door floats | The unconfirmed W-face door is gone. The stair is entered from the SW entry landing: `Stair_S` glass starts at the landing (19.72) with a door pair at its centre. |
| 3 | East end glazing / door | `EB_E` is solid teal brick with one metal door (s 6.0–7.0, v −518.95…−517.95, bottom DEM + 0.02 ≈ 17.0) in a recessed hole, ALU frame, handle and a lamp box over it. The SE stair is glazed on `EB_S` only, now with a door pair at its base. |
| 4 | Colours | New shared `MAT_TealGlazedBrick` (0.28, 0.52, 0.50, rough 0.35) on `WB_W`, `EB_E`, the `Stair_*` plinths and the SW entry. `Step_W`, `Step_S`, `EB_W` are white `MAT_Stucco`. The pavilion keeps the pale mint `MAT_GreenGlazedBrick`. 8 materials = 8 packed meshes (the limit). |
| 5 | `EB_S_up` blank | 2 finned window bays on floors 2–3 (u 231.0–233.94). `long_face` gained a `blank` option: the EB_S bays at u 234.6–239.0 are blank panels on floors 2–3. |
| 6 | SW notch entry missing | `M_SW_Entry` (massing): u 182.45–185.25, v −519.6…−513.2, top **19.70**. The raw points show a flat top at 19.5–19.8 (rising north) over that whole rectangle, not 21.2; the 21–23 m returns at u 180–182 are crowns (multi-return). Teal brick skins on W/S/E, a white coping, a pipe rail (2 rails, posts ~1.5 m) on the W and S edges, and 7 steps down to the street walk on the S side (u 183.35–184.95; position inferred, all `cm_collide = 0`). `cells_model_only_beyond_1m` stays 0. |
| 7 | Colonnade back wall white | `back_wall()` adds a `MAT_PaintPaleGreen` skin 1.5 cm proud of the massing under the clerestory and in the strip above it, on `WB_N`, `EB_N` and `WB_E`. |
| 8 | Sill / reveal z-fight | The sill box now runs `za − 0.05 … za + 0.01`; no sill-height COPLANAR line remains. The colonnade slab edges were lengthened 1 cm so their ends no longer share the `EB_E` skin plane. |
| 9 | Roof too dark | `MAT_RoofMembrane` (0.74, 0.72, 0.68), in both scripts. |
| 10 | Pavilion fascia heavy | S/E: a thin white coping 23.62–23.98 projecting 0.08 m past the brick (the brick runs up to 23.62). W: a 0.30 m canopy slab 23.65–23.95 projecting 1.0 m, with a white head band over the glazing. |
| 11 | Storefront pattern | Kept the archive pattern (kick panel, 3 small lites, tall pane), lifted with each bay. |
| 12 | Sign style | Left to integrate (`data/signs.json` is shared); noted in the manifest. |
| 13 | Site items | Not modelled (landscape spec); noted in the manifest. |

Remaining COPLANAR lines in `audit.py` are same-material overlaps: coping bottoms at 29.32 inside the roof, the
corner overlaps of the pavilion copings and of `EB_S` / `EB_S_up`, slab tops at 17.6 and the SW entry coping corners.

Checks after the fixes:
- `hero.mjs verify` (with `--accept-iou`): roof median 0.03 m, p95 0.07, bias −0.03, iou_lidar_tolerant 0.8679
  (was 0.8657), lidar-only 250 (was 253), model-only 0, model max 31.00 vs DSM 31.06. Gate ok with the waiver;
  `targets_missed`: only the IoU target, for the trees and hedges explained above.
- `hero.mjs stats`: 22,462 triangles, 8 materials, glass naming ok, 3 signs ok, SHADOW 108 / 3,000,
  COLLIDER 12,194 / 16,000 (not collapsed).
- `hero.mjs export` + `pack --glass-id`: `public/models/donner_house.glb`, 645.5 kB, 8 meshes / 8 primitives,
  22,432 tris, `pack.json` ok.
- `tree_hero_clash.py --hero donner_house` (report only, nothing fixed: the fixes go in shared files at integrate):
  5 unresolved, t1727 (403, −366) crown-graze, t1740 (462, −361) crown-graze, t1749 (428, −356) crown-deep,
  t1799 (476, −339) crown-deep, t1814 (486, −333) crown-deep.
