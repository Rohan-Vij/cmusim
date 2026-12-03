# West Wing: independent fidelity review

Reviewer pass 3, 2026-12-02 (resumed run; the massing and facade passes were done). I reviewed the model only and
changed nothing in it. The .blend was never saved: every probe and render ran from scratch scripts in Blender `-b`
with no `save_mainfile`. The scripts are `renders/review/audit.py` (object audit, massing closure, coplanar scan,
lidar-only classification), `renders/review/normals.py` (outward-normal check per skin) and `renders/review/multi.py`
(renders). Every render and the Chrome session held a `render-lock.mjs` slot.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are grid G from NOTES.md (TH = −16.1°):
`x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`. Model: `WEST_WING` in `blender/west_wing.blend`
(58 mesh objects, 13,004 tris, 7 materials, no signs), built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify west_wing` and `hero.mjs stats west_wing`, re-run by me. Both are identical to the facade pass.
- `renders/review/audit.py` (output in `renders/review/audit.txt`):
  - G bounds of all 58 objects, plus bottom vertices against the DEM
  - massing closure: 9 volumes, 0 non-manifold edges, all with positive volume
  - a coplanar scan across objects (≤ 5 mm, normals within 2.5°)
  - material culling (6 opaque materials culled, `MAT_Glass` double-sided)
  - a re-run of verify's two masks that sorts each of the 323 lidar-only cells by return count, vertical spread and
    height (`renders/review/lidar_only.json`)
- `renders/review/normals.py`: every skin's large faces point outward (S skins −v, N +v, E +u, W −u).
- DEM / DSM samples in the E gap and at every door threshold (numbers quoted below).
- WORKBENCH renders in `renders/review/` (REF hidden except terrain):
  - `top`, plus 8 obliques `obl000`…`obl315`. Each is 95 m out and 80 m up, looking at G (450, −131); the number is
    the world heading the camera looks toward.
  - Eye-level views (eye 1.6 m over the DEM): `s_walk`, `s_walk_e`, `s_walk_w`, `entry_s` (S walk), `ww_s` (W wing S
    end), `ww_w` (W face), `ww_n` (N gable), `court`, `e_gap`, `ne_pav`, `se_corner`.
- Google Maps, viewed only and nothing saved:
  - 3D obliques from the S (h0) and the N (h180), including the gap to Resnik House.
  - Street View **Nov 2017**: S walk head-on at G ≈ (447, −152) h16; W wing S end at G ≈ (428, −157) h10; E gap at
    G ≈ (481, −140) h250 and h320; N end of the E gap at G ≈ (482, −118) h215.
  - Street View **Jun 2013**: W of the W wing at G ≈ (412, −131) h106 (W face, through the trees).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median \|r\| 0.03 m, p95 0.122, bias −0.03, 0 model-only cells, model max 35.60 against DSM 35.46 (the hip ridge cap). IoU tolerant 0.7828 is below the 0.95 gate, and the waiver is justified: all 323 lidar-only cells are vegetation (see Lidar metrics). |
| Massing | 5 | The top-down render and the h0 / h180 3D obliques agree: long bar, W wing projecting N with a grey gable roof, taller E pavilion with a hip roof projecting N and E, U open to the stadium, flat membrane on the main bar and the E end. The attic setback, the 1 m S bulges at both ends and the pavilion's 1.6 m E projection all show in the 3D view. |
| South facade (S walk) | 4 | Street View, Nov 2017, head-on matches: 9 bays, tall white 2-leaf French windows with transoms between brick pilasters, belt course over the tall ground floor, one 2-leaf window per bay on floors 2–4 with the centre bay a triple (window + two narrow sidelights), string course as the floor-4 sill, cornice, 9 three-lite attic windows, glazed stair bays at both ends over glazed doors. The entrance is dressed up more than the real one (defect 5), the doors sit up to 14 cm under the DEM (defect 4), and the banded ground-floor brick is not modelled (known). |
| North facade (court) | 4 | The 3D h180 view confirms 9 attic windows, the centre triple column and the glazed bays on the W wing N gable and the pavilion N face. The N-gap pano (h215) shows tall French windows on the main N ground floor, as modelled. Trees hide the rest of the ground floor. |
| West facade (W wing W face) | 3 | The upper floors and the central glazed bay match the 3D views. The ground floor is wrong: the model has full-height French windows and a glazed entrance with lamps. The Jun 2013 pano shows ordinary windows with high sills over a brick dado, a brick planter wall along the whole face, a semicircular planter in front of the centre bay and no entrance (defect 1). |
| East facade (gap to Resnik House) | 3 | The E end face is right in outline: door pair recessed behind the SE pier, a second door, a narrow window column, a globe lamp. On the pavilion E face the model misses the tall round engaged column. Its "screen wall" is a straight 0.8 m slab glued to the face; the real one is a curved brick wall standing about 2 m out, with a door and lamps (defect 2). |
| Roofs | 4 | W wing gable (fit \|r\| ≤ 0.02 m), pavilion hip with a deep eave fascia, ridge and hip caps, coping on the attic, membrane at 33.21. The 3D S view shows about 6–8 small rooftop units on the main roof; 4 are modelled (defect 8). |
| Ground contact | 4 | Every skin runs 0.5 m below grade and M_Body / M_PavilionEast 1.1–1.3 m below. No floating parts. The S-side doors are buried 3–14 cm (defect 4). |
| Model quality (web) | 4 | 13,004 / 60k tris, 7 materials (pack limit 8 meshes), glass naming ok, no signs (none on the building in any view). SHADOW 156 / 3,000, COLLIDER 7,220 / 16,000. The massing is closed and the normals face outward. Only small coplanar slivers remain (defect 7). |

## Lidar metrics

`hero.mjs verify west_wing` (re-run 2026-12-02, identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.03 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.122 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.03 m | |
| iou_lidar (raw) | 0.6752 | |
| iou_lidar_tolerant | **0.7828** | ≥ 0.95 gate ✘, needs `--accept-iou` |
| iou_osm | 0.8704 | |
| cells lidar-only > 1 m | 323 | all vegetation, see below |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 35.60 / 35.46 | the ridge cap is 0.14 over the DSM, fine |

My classification of the 323 lidar-only cells (`renders/review/lidar_only.json`), all in the 6 m ring, none inside OSM:

| class | cells | where |
|---|---|---|
| multi-return / spread > 1.5 m (trees) | 189 | everywhere around the building |
| dense canopy > 4 m (15–30 returns, spread 0.4–1.4 m) | 88 | W of the W wing, u 418–422, z 23.9–27.8 (the row of trees in front of the W face in the Jun 2013 pano); the court, u 433–466, v −127…−119, z 22.5–27.8 |
| low, 2.5–4 m | 36 | the small trees along the S walk, v −147…−150, z 19.4–20.7 (Nov 2017 pano) |
| DSM only | 10 | edges of the above |

No cell is a flat, low-spread surface that could be structure. The E-gap wing wall cells at u 478–479 (hag 3–4.6)
fall inside the dilation of the model's `F_Screen_E_skin`, so they do not show up, but they show where that wall
really is (defect 2). The builder's tree-masked IoU (0.994) holds.

Worst roof cells:
- G (437.7, −139.1): model 33.21 against lidar 34.02. This is `M_Vent_2`, 0.35 × 0.5 m, too small for the 1 m grid.
- G (470.5, −133.8): model 34.82 against lidar 35.29, on the pavilion's W hip slope. It is a single cell (the
  neighbours fit to 0.15). It could be a small roof vent; it is not worth chasing.

## Prioritized defects

### HIGH

None. The massing, heights and roofs are right, and every face is recognisable from the views a player gets.

### MEDIUM

**1. The W wing W face ground floor is modelled as French windows and an entrance; the real face has raised windows
behind a brick planter wall.**
- **Where:**
  - `F_WWing_W_skin` and `F_WWing_W_detail` (`WEST_WING_FACADE_W` / `_TRIM_DETAIL`), u 422.33…423.67,
    v −146.36…−115.98, z 16.35…20.30.
  - facades.py, W-face block: `french(w, v)` for every `WW_WIN_V`, and `glazed_bay(w, WWV − 1.25, WWV + 1.25, …)`,
    whose `door_below=True` puts a glazed door pair with two lamps at v −131.17.
  - Render: `renders/review/ww_w.png`.
- **Evidence:** Street View, Jun 2013, from G ≈ (412, −131) h106, looking at the face through the tree row:
  - The ground-floor windows are ordinary 2-leaf windows (white frames, stone sills), about the size of the upper
    ones. Their sills are about 1.6 m above grade, with plain brick below.
  - The centre bay has a **triple window** (window plus two narrow sidelights) under the glazed bay, with a blank
    light panel below it. There is no door and no lamp.
  - A **brick planter wall** with a cast-stone cap on a concrete base runs along the whole face, about 1.3–1.5 m
    tall and 1.5 m out from the wall. At the centre it swells into a **semicircular planter**, about 3.5 m across,
    in front of the blank panel. Ivy and grass are planted in front.
- **Fix** (`facades.py`, W-face block):
  - Replace `french(w, v)` with `window(w, v, 1.15, (18.55, 20.30))` (stone sill, head) for the six `WW_WIN_V`.
  - Call `glazed_bay(..., door_below=False)`. Under it add `window(w, WWV, 1.15, (18.55, 20.30))` plus two 0.42 m
    sidelights at ±1.08 (as `upper(..., triple=True)` does), and a flat 1.2 × 1.5 m `MAT_WhiteSteel` panel at
    z 17.0–18.45 on the wall plane, 2 cm proud.
  - Add `F_WWing_W_planter` to `WEST_WING_FACADE_W` (it must collide):
    - A 0.30 m brick wall with its outer face at u ≈ 421.85, from v −145.6 to −117.0, z ZSK → 18.05.
    - A 0.25 m `MAT_CastStone` base band (z ZSK → 17.10) and a cap (z 18.05–18.15, 0.05 proud each side).
    - Return walls to the building face at both ends.
    - At the centre, replace the straight run with a half-cylinder of 12–16 segments, radius 1.75 m, centred at
      (423.35, −131.17). It bulges to u ≈ 421.6.
    - Top the soil inside the planter at 17.9 with a `MAT_BuffBrick`-coloured face, or leave it open over the
      terrain. No new material: the pack budget is 8 meshes.
  - Check the heights against the pano to ±0.2 m. Keep the `pilasters`/bands as they are.

**2. E gap: the pavilion's round engaged column is missing, and the wing wall is a flush slab instead of a curved
freestanding wall with a door.**
- **Where:**
  - `F_Screen_E_skin` (`WEST_WING_FACADE_E`): u 477.0…477.85, v −136.25…−127.75, top 21.42. It is built by
    `Wall("Screen_E", (EP_E − 0.40, −136.20), (EP_E − 0.40, −127.80), "E")` with `box(0, L, 0.40, 1.20, …)`.
  - `F_Pav_E_skin`: face u 477.0, v −136.95…−125.75.
  - Renders: `renders/review/obl270.png`, `ne_pav.png`.
- **Evidence:**
  - Street View, Nov 2017, from the S end of the gap (h320) and the N end (h215):
    - A tall **round brick half-column** stands on the pavilion's E face between its two window columns (so at
      about v −133.0). It rises from the top of the wing wall (≈ 21.4) to just under the pavilion frieze (≈ 33.4)
      and ends in a cast-stone capital block. Its diameter is about 1.0 m. Resnik House has the mirror one.
    - The wing wall **curves out** from a pier at the pavilion's S end and returns to the face toward the N. It has a
      **door opening** with a wall lamp on each side, and a cast-stone cap at belt height.
    - The pavilion's E-face windows look narrower than the 1.15 m `upper()` default, about 0.8 m.
  - Lidar: DSM hag 3.0–4.6 at u 478–479, v −136…−127, and ≈ 0 at u 480. The wall's outer face is therefore at
    u ≈ 479.0–479.5, about 2 m off the pavilion face (u 477.0), not flush with it.
- **Fix** (`facades.py`, E pavilion and screen-wall blocks):
  - Rebuild `Screen_E` as a curved brick wall, 0.35 m thick, z ZSK → 21.25, with the existing cap at 21.25–21.42.
    It starts at the pavilion SE pier (u 477.0, v −136.2), bows out to u 479.2 at v ≈ −132, and returns to the face at
    v −127.8. Use 10–12 segments. Add a door opening 1.0 × 2.3 m (z 16.95–19.25) at v ≈ −130.5, a `MAT_WhiteSteel`
    frame on `MAT_Glass` set 0.15 m into the opening, and two `lamp()`s.
  - Close the space between the wall and the face at 21.25 with a `MAT_CastStone` top. The lidar sees hag 3.5–4.6 at
    u 478, so treat it as an enclosed vestibule/areaway.
  - Add `F_Pav_E_column` (brick, it must collide): a half-cylinder of 12 segments, r 0.50, centred at (477.0, −133.0),
    z 21.42 → 33.0. Add a cast-stone capital box 1.2 × 0.7 m at z 33.0–33.40, under the frieze band (33.40–33.62).
  - Narrow the pavilion E-face windows: `window(w, v, 0.80, row, mulls=())` for R2–R4, and
    `attic_win(w, v, 0.80, 1)`.
  - Re-run verify. `cells_model_only_beyond_1m` must stay 0: keep the wall's outer face ≤ u 479.5.

### LOW

**3. The glazed stair bays stop at the cornice; the real glazing runs through the cornice line into the attic.**
- **Where:** `glazed_bay(..., BELT[1], ZCB)` for `WWing_S`, `WWing_N`, `WWing_W` and `EEnd_S`
  (`F_*_skin` / `F_*_detail`, e.g. W wing S end u 426.65–428.85, v −146.94). The separate `attic_win(..., 2.2)`
  above each of them is in `F_AtticWW_S/N/W_*` and `F_AtticE_S_*`. Render: `ww_s.png`.
- **Evidence:** Street View, Nov 2017, W wing S end, head-on (h10). The glazing is continuous from the corbelled base
  on the belt, past the cornice line, to a cast-stone cap at about the attic window head (≈ 32.6). The front has 3
  glazed columns between narrow glazed returns. The cornice dies into the sides of the bay instead of crossing over
  it.
- **Fix:** pass `zt = RA[1]` (32.55) to these four bays and drop their `attic_win(..., 2.2)`. Cut the cornice and
  attic-skin bands around the bay (add the bay span to `w.holes` from ZCB to RA[1] on the attic walls). Optionally
  change the mullion fractions from (0, 0.17, 0.5, 0.83, 1) to (0, 0.33, 0.67, 1). The returns are already glass.

**4. The S-side doors are 3–14 cm below the DEM, so the sim terrain covers their bottoms.**
- **Where:** `door()` sets `z0 = ZG = 16.85` for every door. The DEM at the thresholds (bilinear):

  | door | DEM |
  |---|---|
  | main S, u 449.2 | 16.99 |
  | E end E pair, v −144.2 | 16.92 |
  | E end E single, v −141.9 | 16.98 |
  | E end S, u 471.1 | 16.90 |
  | W wing S, u 427.75 | 16.88 |
  | main N | 16.79 |
  | W | 16.78 |
  | W wing N | 16.71 |
  | pavilion N | 16.76 |

  Audit: `F_Main_S_detail` bottom 16.85, gap −0.17…−0.15; `F_EEnd_E_detail` −0.16…−0.08.
- **Fix:** give `door()` a `z0` argument and pass `local DEM + 0.02`: 17.01 (main S), 16.94 / 17.00 (E end E), 16.92
  (E end S), 16.90 (W wing S). Keep 16.85 on the N side. The threshold `rect_z` and frame follow z0. The skin hole
  already runs from ZSK, so nothing else changes.

**5. The main entrances are over-dressed.**
- **Where:** `door(w, u, 1.75)` at `BAY_U[4]` on `Main_S` and `Main_N`, with its cast-stone jambs, 0.40 m lintel
  and two box lamps. Render: `entry_s.png`.
- **Evidence:** Street View, Nov 2017, head-on. The S door is a plain opening between the paired brick pilasters: a
  white-framed door pair with a dark transom panel and a thin head. There is no stone surround and no lamps on that
  face.
- **Fix:** add `surround=False, lamps=False` for the two centre doors. Skip the jamb boxes and use a 0.20 m head.

**6. The second door on the E end E face is a pair, not a single.**
- **Where:** `door(w, −141.90, 1.05, pair=False, lamps=False)` on `EEnd_E`.
- **Evidence:** Street View, Nov 2017, gap h250. It is a 2-leaf French door about 1.6 m wide with a tall glass
  transom. The lamp between the two doors is a globe on a short arm.
- **Fix:** `door(w, −141.90, 1.55, lamps=False)`. Keep one `lamp()` between the doors (v ≈ −143.0) instead of the
  two at −145.45 / −140.95.

**7. Small coplanar slivers.** None is larger than 5 cm across except the last two. Fix each with a 1–2 cm offset:
- The window-head boxes (`window()`, `head=True`, w −0.02…0.03, D face at z1) against the brick reveal soffit at the
  same z. That is a 2 cm strip under every head, e.g. G (433.64, −145.09) z 20.30 on `F_Main_S_skin`. Start the head
  box at w 0.0, or drop its "D" face.
- The string course top (z 28.30, w −0.05…0.05) against the R4 reveal floors (z 28.30), e.g. G (433.64, −144.96).
  Start the band at w 0.0, or set R4's z0 to 28.31.
- `F_Screen_SE_skin` starts at s −0.30 (u 475.07), so its N face lies in the `F_EEnd_S_skin` plane (v −146.15) for
  0.3 m. Start the box at s 0.
- `M_AtticMain` and `M_AtticEast` overlap at u 467.62…469.65 with identical membrane tops (33.21) and bottoms. The
  material is the same, so nothing shows, but trim `M_AtticEast`'s W edge to 469.65 to keep the shadow proxy clean.
- `M_AtticWestWing` roof planes against the `F_Roofs_detail` rib bottoms (both `MAT_MetalRoof`, 17 faces). The same
  material makes it invisible. Leave it.

**8. Optional detail.**
- **Rooftop units:** the 3D S view shows about 6–8 small units on the main roof, mostly over the W half. The model
  has `M_Vent_1..3` and `M_Hatch_E` from the lidar. Add 2–4 boxes of 0.6 × 0.6 × 0.5 m only if the satellite
  top-down confirms them.
- **Brick:** the ground floor's banded brick (alternating darker courses) and the faint horizontal banding on the
  upper floors are not modelled (NOTES.md lists the first). Both are texture work, not geometry.
- **W wing N end:** the curve of the wing wall's N end is known and covered by defect 2.

## Notes for the export lane

- The verify gate needs the waiver. Suggested wording: `--accept-iou "all 323 lidar-only cells are vegetation: dense
  crowns W of the W wing and in the stadium-side court, small trees on the S walk (review: 189 multi-return, 88 dense
  canopy, 36 low, 10 DSM-only; renders/review/lidar_only.json); tree-masked tolerant IoU 0.994"`.
- Defects 1 and 2 add collider geometry (planter, curved wall, column). Re-run `hero.mjs stats`: the collider has
  8.7k tris of headroom.
- Re-check `cells_model_only_beyond_1m = 0` after defect 2.
- Sources for the manifest: CMU News 7 Jan 2002 (East Campus Project, 1990) and the CMU Housing West Wing page, as in
  NOTES.md. No architect was found.

## Fixes after review

All fixes are in `src/facades.py` (re-runnable; it re-execs `massing.py` with the inset cores). The pre-fix script is
kept as `src/facades_prereview.py.bak`. Check renders: `renders/fix/` (ww_w, ww_w_obl, e_gap, e_gap2, ww_s, ee_s,
entry_s), rendered under the render lock.

1. **W wing W face (medium): fixed.** The French windows are now 2-leaf windows with sills at 18.55 over the brick
   dado. The glazed bay has no door under it. The centre is a triple window (1.15 m + two 0.42 m sidelights) over a
   1.2 x 1.5 m MAT_WhiteSteel panel at 17.00-18.45. A new colliding `F_WWing_W_planter_skin` adds a 0.30 m brick wall
   with its outer face 1.5 m out (u 421.85) from v -117.0 to -145.6, returns to the face at both ends, and a half-round
   planter (r 1.75) centred on the bay (u 423.35, v -131.17). It has a cast-stone base to 17.10, brick to 18.05 and a
   cap at 18.05-18.15. No new material.
2. **E gap (medium): fixed.** `Screen_E` is now a curved 0.35 m brick wall (a circular arc of r 5.11, 13 segments plus
   the door breaks) from (477.0, -136.2) out to u 479.2 at v -132 and back to (477.0, -127.8), brick to 21.25 and
   cast-stone cap to 21.42. It has a 1.0 x 2.3 m door (v -131.0..-130.0, metal leaf, jambs and soffit) with a lamp on
   each side. A new colliding `F_Pav_E_column_skin` adds a brick half-column (r 0.50, centre v -133.0) from 21.42 to
   33.00 with a cast-stone corbel base (21.20-21.42) and a 1.2 x 0.7 m capital (33.00-33.40). The pavilion E-face
   windows are now 0.80 m with no mullion (attic windows too). `cells_model_only_beyond_1m` stays 0.
3. **Glazed bays (low): fixed.** The WWing_S, WWing_N, WWing_W and EEnd_S bays now run to RA[1] = 32.55 with the cap
   above it. Above ZCB their glass returns and cap reach back to the attic face (0.35-0.65 m behind the body line). The
   body cornice is cut at each bay and dies into the bay sides, and the four 2.2 m attic windows over the bays are
   gone. The bay front has 3 glazed columns (mullions at 0 / 0.33 / 0.67 / 1). The pavilion N bay keeps its old grid.
4. **Doors buried in the DEM (low): fixed.** `door()` takes `z0`. Main S 17.01, E end E 16.94 / 17.00, E end S 16.92,
   W wing S 16.90; the N side stays at 16.85. A cast-stone riser closes the opening below each threshold.
5. **Main entrances over-dressed (low): fixed.** `door(..., surround=False, lamps=False)` on Main_S and Main_N gives a
   plain opening with a 0.20 m head.
6. **E end E second door (low): fixed.** `door(w, -141.90, 1.55)` is a pair. One lamp sits between the two doors at
   v -143.02. Both E doors are plain openings, so the lamp fits between them.
7. **Coplanar slivers (low): mostly fixed.** Window heads and sills start at w 0.0. R4 starts at 28.31, 1 cm over the
   string-course top. `Screen_SE` starts at s 0 and has no face inside the E end. **Not done:** the reviewer's fix for
   the `M_AtticMain` / `M_AtticEast` overlap (trim M_AtticEast's W edge to 469.65). M_AtticEast also covers the strip
   S of the main attic (v -145.48..-144.37) from 467.62 eastward, so that trim would open a hole in the attic. The two
   volumes have the same material and the same top and bottom, so nothing shows.
8. **Optional detail: not done.** The rooftop units need satellite confirmation, and brick banding is texture work.

Re-run checks:
- `hero.mjs verify west_wing --accept-iou "..."`: ok. Roof median 0.03 m, p95 0.122 m. Tolerant IoU 0.7839 (was
  0.7828). Lidar-only cells 322, all vegetation. Model-only cells 0. The waiver is recorded in verify.json and in the
  manifest.
- `hero.mjs stats west_wing`: ok. 13,434 tris, 7 materials, glass naming ok. SHADOW 156 tris. COLLIDER 7,612 tris,
  no collapse.
- `hero.mjs export` and `pack --glass-id`: ok. `public/models/west_wing.glb` is 389.4 kB with 7 meshes, 7
  primitives and 13,434 tris. `hero/pack.json` reports ok.
- Manifest `data/heroes/west_wing.json`: hideProcedural is []. No other OSM building lies in the footprint, and
  Resnik House (way/27591352) starts at u 488.2, past the wing wall's 479.25. It has 3 viewpoints (s-walk, ww-west,
  east-gap) and the sources.
