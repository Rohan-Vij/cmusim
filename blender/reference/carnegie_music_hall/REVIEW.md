# Carnegie Music Hall (`carnegie_music_hall`, OSM way/154257484): independent fidelity review

Reviewer pass 3, 2026-12-06. I did not build this model and I changed nothing in it. The .blend was never saved: every
check ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`, `os._exit`). The renders and
the Chrome session held a `render-lock.mjs` slot (`carnegie_music_hall`), released after each burst.
Plan numbers use the Institute grid from NOTES.md (TH = 18.5°, u ENE along Forbes, v NNW, +v = the Forbes front):
`x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`. Model: `CARNEGIE_MUSIC_HALL` in `blender/carnegie_music_hall.blend`
(25 mesh objects, 13,686 tris, 6 materials), built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run by me into scratch JSON without the waiver, so the gate shows. Same
  numbers as the facade pass.
- A world-space audit of all 25 objects: bounds, materials, `cm_collide`, `text`, zero-area faces (none), smooth faces
  (none), massing normals (all outward, all massing closed), a coplanar scan (face centre within 3 mm of another object's
  face, |n·n′| > 0.999), and door / glass / rustication bottoms against the bilinear DEM.
- The neighbour lanes' current .blend files, opened read-only: `carnegie_natural_history` (NH) and
  `carnegie_library_oakland` (Library). I linked them into a throwaway session for the join renders and dumped their
  geometry within 2–6 m of each party line.
- Lidar point grids (`src/lidar_grid.py`) at the four places where verify's worst cells or the joins pointed.
- WORKBENCH renders in `renders/review/`:
  - top-down and 8 obliques (`top`, `obl_000`…`obl_315`; the heading is the camera's view direction);
  - 6 eye-level views (`st_*`) and 3 close-ups (`cu_*`);
  - 6 aerial views and 2 eye-level views with NH and the Library linked in (`j_*`, `je_*`).
- Google imagery, viewed only and never saved:
  - Google 3D oblique from Forbes (heading 161, tilt 50) and near-top-down (heading 341, tilt 0).
  - Street View Sep 2026 on Forbes in front of the pavilion (heading 150), zoomed on the range east of the pavilion.
  - User pano Mar 2024 (Daniel Klein) on the Schenley Dr Ext lawn (heading 60), zoomed on the foyer block's west face.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median 0.196 m, p95 0.46, bias −0.19, 0 model-only cells, model max 29.63 = DSM max in the footprint. The IoU gate is missed (`iou_lidar_tolerant` 0.8395). The NOTES attribution of the lidar-only cells holds except for one band (defect 1). Three local misfits are real, not DSM bias: defects 1, 2 and 3. Together they hold 9 of verify's 15 worst cells. |
| Massing | 3 | Everything Google 3D shows is there: the pavilion with its loggia and corner piers, the pavilion hip, the big foyer hip, the auditorium gable with its ridge monitor, and the foyer block standing 5 m proud of the auditorium on the west. Wrong: the auditorium stops 1.7 m short of the Library, which leaves an open slot (defect 1); the foyer hip's east end is 3.3 m short (defect 2); the attic's north face is 1.2 m too far south (defect 3); the west parapet is missing (defect 5). |
| Forbes front | 5 | Matches the Sep 2026 Street View bay for bay: banded rustication, three arched dark-green doors with grilled fanlights at the top of the stair, two plinths with seated bronzes, four lamp posts on the landing, the balcony string, a loggia of four free columns with three arched windows and panels behind a balustrade, corner piers with paired pilasters and tall panels, the inscribed frieze, the attic balustrade in three bays, and figure groups on the corner dies. |
| West face | 3 | The auditorium is right: 8 bays of two-light arched windows with paired small lights under them, a rusticated base with square windows, the door with lanterns in bay 7, and the cornice at the 17 m eave. The foyer block's three arches are blind in the pano, but the model glazes them (defect 4). The 22.4 m parapet over its cornice is missing (defect 5). |
| Roofs | 3 | The foyer hip glazing, the plain auditorium gable with its seams and the monitor all match. Off: the range stub between the foyer hip and NH is plain metal, but Google shows one continuous glazed roof (defect 6). The pavilion hip has no seams (defect 10). |
| Joins (NH, Library) | 2 | Good: `MAT_Sandstone` and `MAT_MetalRoof` have the same values in all three lanes, the 20.2 cornice matches NH, and NH's new `M_Front_WBay` (u −483.5..−479.0, v −6.65..−4.70, top 20.2) now closes the 1.9 m Forbes-face step from NOTES. Bad: the 1.7 m slot at the Library (defect 1), a 0.2 m attic-top step (defect 3), a ground-storey string course that changes height at the party line (defect 7), and a skylight colour break on one continuous roof (defect 6). |
| Materials & detail | 4 | Six materials, and the stone, metal and skylight values are shared with the siblings. Detail is dense and well placed (dentils, balusters, archivolts, keystones, rustication broken around every opening). The bronzes are stacked boxes (defect 8), and two material names differ from the siblings for the same real material (defect 9). |
| Ground contact | 5 | The pavilion doors sit on the landing at 1.94, the stair foot is buried 0.5 m into the 0.45 sidewalk, and the plinth bases are buried. The auditorium door is at DEM + 0.15 on its own step (DEM − 0.3 .. + 0.15). Every rustication run starts at `gmin − 0.4`. My ground scan's 5–60 cm flags are all second courses above a buried first course, so none is a gap. |
| Model quality | 4 | 13,686 tris (≤ 60k), 6 materials (≤ 8), SHADOW 224 / 3000, COLLIDER 9,710 / 16,000, glass naming ok. No zero-area or smooth faces; every massing object is closed with outward normals. There are a few same-facing coplanar overlaps, all `MAT_Sandstone` on `MAT_Sandstone` (defect 11). |
| Signs | 5 | `SIGN_1` "HANDEL BEETHOVEN MOZART", `SIGN_2` "BACH", `SIGN_3` "WAGNER", `SIGN_4` "BRAHMS". Each is a 10-tri plain panel on the frieze with the real wording, and no letters are faked. |

## Lidar metrics (re-run, no waiver)

`roof_residual_median_abs` 0.196, `roof_residual_p95_abs` 0.46, `roof_bias_median` −0.188, `iou_lidar_tolerant` 0.8395,
`iou_lidar` 0.7877, `iou_osm` 0.8752, `cells_model_only_beyond_1m` 0, `cells_lidar_only_beyond_1m` 537, `gate_missed` [iou],
`targets_missed` [iou, roof median]. Worst cells (world x, y, model z, lidar z):
- 5 cells at (−458 … −463, −169 … −174), model 27.4–28.7 against lidar 28.0–29.6: the foyer hip's east end (defect 2).
- (−460, −160) at 20.2 against 24.71, and (−473 / −470, −165 / −164) at 24.4 against 24.86: the attic's north face and
  top (defect 3).

The waiver is justified in substance: the abutting NH, the abutting Library and trees account for the rest. Two edits are
needed before the export pass uses it:
1. Some of the "171 Library" cells are this building: the band v −62.9..−64.6 is the auditorium's own roof and gable
   coping (defect 1).
2. Dippy the Dinosaur stands at the **NW** corner, not the NE. Google places it at about u −526.5, v 8.4, on the Schenley
   Dr Ext / Forbes corner west of the pavilion. The waiver text that goes into the manifest should say NW.

Re-count the cells after the fixes. The roof median should fall once defects 2 and 3 are fixed. The rest of the bias
is the DSM half-cell slope term on the 0.47 slopes that NOTES explains, which I accept.

## Prioritized defects

### HIGH

**1. Open 1.7 m slot between the auditorium's south gable and the Library, from the ground to the sky.**
- **Where:**
  - `M_Auditorium` and `M_Monitor` end at v **−62.9** (`AUD["v0"]`, `MON["v0"]` in `src/massing.py`). The Library's north
    face (`carnegie_library_oakland` `M_Body_N_E`, up to 19.56) is at v **−64.6** for u −514.7..−450.3, and its
    `M_RangeN_E` / `M_RangeC_N` roofs also start at −64.6.
  - The result is a slot 31.5 m long × 1.7 m wide at u −514.7..−483.2, v −64.6..−62.9. World corners are about
    (−468.1, −223.0) to (−437.7, −214.6).
  - It is visible in `renders/review/j_south_air.png` and `j_sw_air.png` as a dark trench behind the gable. West of
    u −514.7 the Library's `M_Body_N_W` / `M_RangeN_W` reach −63.3 / −62.7, so the slot is only 0.4 m wide there.
- **Evidence:**
  - Lidar rows v −64..−63 and −65..−64 (`lidar_grid.py −520 −482 −67 −60`) show no well and no drop toward the ground.
  - Over u −513..−490 the auditorium roof profile carries on past −62.9 and stands about **1.0–1.4 m above** the
    auditorium planes: at u −510 the planes give 21.1 and the points 22.7; at the ridge, 26.9 against 28.3–28.5. That is
    a raised gable coping / end wall at about v −63.5..−64.6.
  - The Library's roof (20.4 → 22.8, rising south) begins only beside it and beyond −65.
- **Fix (this lane, export pass):**
  - Extend `M_Auditorium`, `M_Monitor`, the seam/rib loops in `_ROOFS` and the west-wall runs (rustication, string,
    architrave, cornice) to **v −64.6**, the Library's face. Over u −518.9..−514.7 the extension runs inside the Library's
    `M_Body_N_W`, which is harmless.
  - Rebuild the south gable as a raised end wall: a sandstone gable parapet whose coping is about 1.2 m above the roof
    planes, over v −64.6..−63.6, for both the main gable and the monitor. Keep the raking copings on top of it.
  - This puts the model 1–2 m past the OSM line (−61.6..−62.6), which is fine: the lidar says it is this building, and
    NOTES already treats the OSM ring as 1.6 m off.
  - **Integration / Library lane:** confirm v −64.6 as the shared line. If the Library lane instead moves its north face
    to −62.9, this fix is not needed, but the gable parapet still is.

### MEDIUM

**2. The foyer hip's east end is 3.3 m short: the real roof runs at full height to u ≈ −487.5 and then steps down to the range.**
- **Where:**
  - `M_FoyerHip` with `FOY_RIDGE_E = −490.8` and an east hip face of slope 0.5832.
  - `M_RangeRoof` (u −492.0..−483.5, ridge 28.42), which takes over along a 45° valley.
  - Around world (−457.4, −169.4).
- **Evidence:**
  - Lidar row v −16..−15: 29.6 from u −496 to −489, then 29.0 at −488 and 28.4 from −487 east.
  - Rows −13 and −12 hold the foyer's north-slope values (28.2 / 27.7) as far as u −487, then drop to the range slope
    (27.1 / 26.5).
  - So the foyer roof ends in a near-vertical step of about 1.2 m at u ≈ −487.5, not in a hip.
  - Verify's worst cells (−458, −170) 28.16 → 29.30, (−459, −169) 28.53 → 29.37, and (−456, −171) 27.37 → 28.42 are all
    on this end.
- **Fix:**
  - Set `FOY_RIDGE_E` to −487.5 and make the east end of `M_FoyerHip` a vertical gable/step at u −487.5, or a
    0.3 m-wide steep face, down onto the range roof.
  - Set `RANGE["u0"]` to −487.5, so the stub runs only u −487.5..−483.5 with the NH section.
  - Move the skylight-pane clip in `facades.py` to the new end.

**3. The attic's north face is 1.2 m too far south and its top 0.2–0.3 m too low (also a 0.2 m step against NH).**
- **Where:**
  - `M_FoyerAttic` north face at v **−6.5** (`FOY_ATTIC["v1"]`), top **24.4** (`FOY_ATTIC["z1"]`, shared with
    `PAV_ATTIC`), on u −521.0..−513.0 and −488.0..−483.5.
  - The attic cap and plinth bands in `facades.py` follow it.
  - World around (−460.0, −160.0).
- **Evidence:**
  - Lidar row v −6..−5 reads 24.7–25.0 across u −516..−480. Row −5..−4 reads 20.2, the cornice ledge. Row −7..−6 is a
    flat 24.5–24.6. The hip starts at about −6.7 (N plane `20.715 − 0.5765 v` = 24.6 at v −6.74).
  - So there is a flat attic walk at about 24.6, with its face at about **v −5.3**.
  - Verify's worst cell (−460, −160) has the model at 20.2 against lidar 24.71. NOTES (open point 3) already suspected it.
  - NH's `M_Front_W` tops out at **24.60** against this model's 24.4, so the attic cap steps 0.2 m at the party line.
- **Fix:**
  - Set `FOY_ATTIC["v1"]` to −5.3 (keep `M_PavAttic` / `M_PavHip`) and `FOY_ATTIC["z1"]` / `PAV_ATTIC["z1"]` to 24.6.
  - Fill the strip between the attic face and the hip eave (v −5.3..−6.4) at 24.6.
  - Re-run verify. Tell the NH lane that its Forbes attic face west of u −479.5 should also move to about −5.3, since the
    lidar row −6..−5 reads 24.6–24.8 out to u −480.

**4. The foyer block's three west arches are blind, but the model glazes them.**
- **Where:** `facades.py`, the `fFW` loop `arched_opening(fFW, fa, fd, c ± 0.85, 10.7, 13.3, …)` for c = WC − 3.3, WC,
  WC + 3.3 (WC = −15.35), on u −523.9, z 10.7–14.15. World centre about (−491.9, −180.8).
- **Evidence:** the user pano of Mar 2024 from the Schenley lawn, zoomed: in sun, the three arches are filled with
  stone the same colour as the wall, with archivolts and imposts. There is no glass, no mullion and no reflection.
  The auditorium's arched windows in the same pano are clearly glazed and dark.
- **Fix:** give these three `arched_opening` calls a recessed stone fill instead of `GLASS` (a `MAT_Sandstone` poly
  about 0.15 m behind the wall face, or `fill=SAND` at `G_W`), with `mull=False`. Keep the surrounds, keystones and sills.

**5. The parapet / balustrade over the foyer's west cornice is missing.**
- **Where:** u ≈ −523.0..−522.0 (just inside the 20.2 cornice at −523.9), v ≈ −24.5..−7.5, top **22.4**. World centre
  about (−490.4, −180.7). The model has only the 20.2 ledge there, and the attic rises from u −521.0.
- **Evidence:**
  - Lidar column u −523..−522 reads a steady 22.3–22.5 on every row from v −24 to −8. The cornice column −524..−523 reads
    20.2, and the attic column −522..−521 reads 23.9.
  - The lawn pano shows a balustrade above the cornice: solid dies at the ends and centre, with two runs of balusters.
- **Fix:** add a balustrade like the pavilion attic's (`ubox` plinth 20.15–20.75, dies, rail at 22.1–22.4, balusters in
  `_ORNAMENT_DETAIL`) along u −523.0..−522.3, v −24.5..−7.5, with solid dies at both ends and the centre. Return it along
  the north (v −4.7 ledge) and south ledges if the lidar shows the same 22.4 there; the south row −25..−24 at u −523
  does read 22.4.

**6. The Forbes range roof is one continuous glazed roof in reality. The model breaks it twice at the party line: by geometry and by colour.**
- **Where:**
  - `M_RangeRoof` (u −492.0..−483.5, or −487.5..−483.5 after defect 2) is plain `MAT_MetalRoof`. World around
    (−457.6, −169.5).
  - Further east, NH's Forbes range roof is glazed with `MAT_SkylightGlassGrey` (0.66, 0.70, 0.73).
  - This model's foyer hip uses `MAT_SkylightGlass` (0.20, 0.26, 0.30), the Library's value.
- **Evidence:** the Google near-top-down (heading 341) shows the panelled glazing running without a break from the foyer
  hip across the stub into the NH range, and the two read as the same colour. In `renders/review/j_ne_air.png` the order
  is dark-blue panes, then the plain stub, then pale panes.
- **Fix:**
  - Add skylight panes to `M_RangeRoof`'s two slopes in `facades.py`, with the same 1.3 m strips and margins as the foyer
    hip.
  - **Integration:** NH and this lane must agree on one skylight material for this roof: one name and one value. The
    Library and this lane already share `MAT_SkylightGlass` (0.20, 0.26, 0.30), so NH should probably switch.

**7. The ground-storey string course changes height at the NH party line.**
- **Where:**
  - This lane: the 2.9 m range strip `fNE` (u −486.4..−483.5, v −4.7) and the 1.7 m rear-block faces carry rustication
    to **8.37** and the string at **8.4–8.8**, the pavilion's balcony level.
  - NH's `M_Front_WBay` face at the party line has rustication (`F_StoneDetail`) only to **7.07**, with window sills at
    7.1–7.26.
  - World around (−458.4, −158.4). It is visible in `renders/review/je_forbes_ne.png`.
- **Evidence:** the geometry dumps of both .blend files. From the Forbes Street View I could not tell which level is
  right: the range face is 13 m behind the pavilion front, so perspective hides it.
- **Fix (integration with NH):**
  - Check Street View or a closer pano for the range east of the pavilion. If the range string is the pavilion's (8.4),
    NH raises its bay's; if it is lower, this lane uses `fNE` / `fn` rustication to NH's level.
  - In both cases the course must run straight across u −483.5.

### LOW

**8. The bronzes are stacked boxes, and they turn white in daylight.**
- **Where:** `F_Bronze_figures` (`_SCULPTURE_DETAIL`, 512 tris). The two seated figures on the stair plinths are at eye
  level from the Forbes sidewalk; the attic groups are at (u −509.6 / −491.6, v 6.8).
- **Evidence:**
  - `renders/review/st_forbes.png` and `cu_attic.png` show stepped block silhouettes.
  - In the facade pass's EEVEE `fac_forbes.png` the east attic figure renders near-white: `MAT_Bronze` has metallic 0.8,
    so it mirrors the sky.
- **Fix:**
  - Build each figure from tapered 8–12-gon prisms (draped body as a frustum, head and shoulders, base) at 150–300 tris
    each, still sized to the lidar.
  - Set `MAT_Bronze` to metallic ≈ 0.4 and roughness ≈ 0.55.

**9. Two material names differ from the sibling lanes for the same real material.**
- **Where:**
  - Windows: this lane's `MAT_Glass` (0.11, 0.14, 0.15) against NH's and the Library's `MAT_GlassDark` (0.09, 0.11, 0.13).
  - Sash bars, grilles, door stiles and lanterns: this lane's `MAT_Bronze` (0.20, 0.17, 0.12, metal 0.8) against their
    `MAT_DarkBronze` (0.12, 0.10, 0.08).
- **Fix:**
  - Use `MAT_GlassDark` with the shared value for the windows.
  - Use `MAT_DarkBronze` for the mullions, grilles, meeting stiles and lanterns (`fd` boxes with `BRONZE`), and keep
    `MAT_Bronze` for the statues only. That makes 7 materials (≤ 8), and the runtime can share them across the three
    Carnegie heroes.

**10. The pavilion hip is plain, but Google shows standing seams.**
- **Where:** `M_PavHip`, ridge 26.53.
- **Fix:** run the same seam ribs as on the auditorium (`seam_rib`, 0.75 m) on its four faces.

**11. Same-facing coplanar overlaps (all sandstone on sandstone).**
- **Where:**
  - `M_PavHip` on `M_PavAttic`: 9 faces, 13.4 m². The hip's base is at 23.9, inside the attic top of 24.4, so the hip's
    lower 0.5 m of sides coincides with the attic sides, e.g. at uv (−488.0, −6.35), z 24.1.
  - `M_FoyerHip` / `M_RangeRoof` / `M_FoyerAttic` end caps at u −483.5: 40 + 11 + 13 m², all on the party line, so NH
    hides them.
  - `F_Facade_detail` on `F_Facade_stone`: 278 faces, 6.9 m², dentil bands on the pier entablature cornices, e.g. uv
    (−506.5, 8.78), z 19.7.
- **Fix:**
  - Start `M_PavHip` / `M_FoyerHip` at the attic top: their z0 should be `z1` of the attic, not `z1` − 0.5.
  - Offset the dentil boxes 2 mm off the corona face.
  - The party-line caps can stay.

**12. Notes and waiver text: Dippy is at the NW corner.** NOTES.md ("North / Forbes" elevation, and the IoU table's 18
cells) and the waiver string put Dippy at the NE corner. Google places it at about u −526.5, v 8.4, west of the pavilion
by Schenley Dr Ext. Fix the wording before the waiver goes into the manifest.

### Not defects / accepted

- The IoU waiver, once edited as described under "Lidar metrics".
- Roof median 0.196 over the 0.15 target: after defects 2 and 3 what remains is the DSM slope term NOTES explains. The
  model follows the point planes on the auditorium.
- "BRAHMS" for the "…AHMS" fragment on the range frieze: no other composer fits, and the facade pass saw the fragment.
- The east wall of the auditorium (u −483.2) is plain: NH's hall wall and `M_WestStrip` hide it.
- The pavilion loggia depth (back wall v 5.5) and the open arcade: they match the Street View (columns free, windows
  behind a balustrade).
- The Forbes-face step at the NH party line from NOTES (v −4.7 against −6.6) is resolved at the 20.2 level by NH's
  `M_Front_WBay`. Defect 3 covers the attic above it.
- `data/signs.json` styling for `SIGN_1..4` (`font: "roman"`, `effect: "carved"`) is for the integrate step, as NOTES says.
- The dark lines on the ground in the renders are REF_terrain triangles, not the model.

## Fixes after review (export pass, 2026-12-06)

All fixes are scripted and re-runnable. `src/facades.py` re-runs `src/massing.py`, rebuilds every other child collection,
adds box UVs to every mesh (1 unit = 1 m) and saves. The pre-fix scripts are kept as `src/massing_prereview.py.bak` and
`src/facades_prereview.py.bak`. Check renders are in `renders/export/` (`x_*.png`).

| # | Sev. | Status | What changed |
|---|---|---|---|
| 1 | high | fixed | `AUD` / `MON` now run to v **−64.6**, the Library's north face, so the slot is closed. New sandstone south gable parapet over v −64.6..−63.4: `M_GableS` stands 1.4 m over the main roof planes; over the monitor, `M_GableS_Mon` (monitor planes + 1.35) and `M_GableS_Shoulder` give flat 27.0 shoulders on u −505..−495, as in lidar row v −65..−63 (peak 28.5). `facades.py` adds a coping (top, outer and inner faces, end caps) along its top. The seams and the ridge cap stop at the parapet. The 8 west bays keep their fitted spacing on v −62.9..−26.0 (`AUD_BAYS`); only the rustication, string, architrave and cornice run on to −64.6, inside the Library's west body. **For the Library lane:** this lane now owns v −64.6..−62.9, so keep the north face at −64.6. |
| 2 | medium | fixed (amended) | The lidar rows show the step is not square to the ridge: the foyer slopes hold their values further east the lower they are (rows v −14..−8 to u −486.5 / −486.0 / −484.5 / −483.3 / −482.5; rows −18..−22 to −486.3 / −485.5 / −484.7 / −483.5). `M_FoyerHip` therefore keeps the N/S/W planes, has no E hip face, and is cut by two vertical plan planes (`FOY_STEP`, new `cuts=` in `convex()`). They run from the ridge end (−487.6, −15.5) to (−483.0, −9.5) and (−483.3, −21.0), so the step is about 1 m all along. `M_RangeRoof` starts at u −487.6. The worst cells moved from 1.1 m to 0.6–1.0 m. |
| 3 | medium | fixed | `FOY_ATTIC` v1 is −5.3; the attic top is **24.6** on both attics. The strip v −5.3..−6.4 is now attic at 24.6, and the attic cap and plinth bands follow the new face. **For the NH lane:** move the Forbes attic face west of u −479.5 to about v −5.3 (the lidar row v −6..−5 reads 24.6–24.8 out to u −480). |
| 4 | medium | fixed | The foyer's three west arches are blind (`fill=SAND`, `mull=False`), with the surrounds, keystones and sills kept. |
| 5 | medium | fixed | New balustrade on the west cornice: u −523.05..−522.3, v −24.3..−7.1, top 22.4, with dies at both ends and the centre, a plinth, a rail and balusters in `_ORNAMENT_DETAIL`. The lidar shows no 22.4 on the north or south ledge rows, so there are no returns. |
| 6 | medium | fixed | The range stub carries the same panes (1.3 m strips, two rows, the same margins) east of the step lines, on both slopes up to the party line. Every skylight now uses NH's **`MAT_SkylightGlassGrey`** (0.66, 0.70, 0.73), so the one continuous glazed roof keeps one colour across u −483.5. **Integration:** the Library's `MAT_SkylightGlass` (dark) is on separate roofs; pick one value if the two should match. |
| 7 | medium | fixed (aligned to NH) | The 2.9 m range strip `fNE` (u −486.4..−483.5) is the west half of NH's projecting end bay (`M_Front_WBay`; NH: "the other [blind arch] is in the Music Hall's half"). It now takes NH's Forbes-range storeys from its current `facades.py`: rustication to 9.6, string course 9.6–10.0, a blind arch (sill 11.2, crown 15.8), architrave band 16.9–17.5 and the 20.2 cornice. The courses now run straight across u −483.5. The pavilion's 8.4–8.8 balcony string stops at the inside corner with the pavilion's rear block (u −486.4). |
| 8 | low | fixed | All six bronzes (two seated on the stair plinths and the attic groups: one standing and one seated figure each) are built from tapered elliptical 6–10-gon prisms, at about 190–240 tris each (`_SCULPTURE_DETAIL` 1,180 tris). They use `MAT_DarkBronze` (metallic 0.4, roughness 0.5), so they no longer go white in EEVEE. |
| 9 | low | fixed | Windows use `MAT_GlassDark` (0.09, 0.11, 0.13), and sash bars, grilles, stiles, lanterns and the statues use `MAT_DarkBronze` (0.12, 0.10, 0.08), with the same names and values as NH and the Library. `MAT_Bronze` is gone, so the model has **6 materials**, not 7. |
| 10 | low | fixed | `M_PavHip` has standing seams every 0.75 m on all four faces (75 ribs), clipped to each face. |
| 11 | low | fixed | `M_PavHip` and `M_FoyerHip` start at the attic top (z0 = attic z1), so their sides no longer overlap the attic. The cornice fillet behind the dentils is now as deep as the bed mould (0.2), so the dentil blocks (0.2–0.38) stand free; before, they sat inside a 0.4 fillet with coplanar bottoms. The party-line end caps stay, hidden by NH. |
| 12 | low | fixed | NOTES.md and the waiver say Dippy is at the NW corner. `src/iou_cells.py` now uses the −64.6 south line, and the cells were re-counted. |

Also: `F_Roof_seams_skylights` is `cm_collide = 0`, because the massing roofs underneath collide.

### Checks after the fixes

- `hero.mjs verify` (with the waiver below): `roof_residual_median_abs` **0.18** (was 0.196), `roof_residual_p95_abs`
  **0.313** (was 0.46), `roof_bias_median` −0.17, `iou_lidar_tolerant` **0.8586** (was 0.8395), `iou_lidar` 0.8051,
  `iou_osm` 0.8568, `cells_lidar_only_beyond_1m` 473 (was 537), `cells_model_only_beyond_1m` **0**, model max 29.63 = DSM
  max. `gate_missed` [], ok. Two targets are still missed: the IoU (the two abutting lanes and trees) and the roof median
  0.18 (the DSM half-cell slope term on the 0.47 slopes; see NOTES).
- `src/iou_cells.py` puts 493 lidar-only cells outside the plan, attributed as follows: 237 NH, 92 Library (south of
  −64.6), 119 Forbes / Schenley street trees and Dippy (NW), 27 Schenley Dr Ext trees, and 18 at the NE corner (a smooth
  ~5 m clipped hedge in front of the Forbes range, plus the edge of NH's end bay). There are 0 model-only cells.
  Without NH and the Library, the tolerant IoU is about 0.945.
- `hero.mjs stats`: **15,374 tris**, 28 objects, 6 materials, glass naming ok, SHADOW 238 / 3000, COLLIDER 11,361 / 16,000
  (render-minus-relief, not collapsed), ok. Note that `passes/export.md` gives the collider as ≤ 8k, but the kit checks
  16k (`kit/proxies.py`).
- Pack (`--glass-id`): `public/models/carnegie_music_hall.glb`, 496.4 kB, 6 meshes / 6 primitives, 15,334 tris, 2 glazing
  primitives (192 open / 196 punched tris), `pack.json` ok.

Waiver passed to verify (now in the manifest):

```
All 493 lidar-only cells (src/iou_cells.py plan count; verify counts 473) lie outside the massing plan and are not Music Hall structure: 237 the abutting Carnegie Museum of Natural History east of the party line u -483.5 (other lane), 92 the abutting Carnegie Library south of the shared face v -64.6 (other lane; the auditorium and its raised south gable now run to that face), 119 Forbes Ave / Schenley Dr Ext street trees and Dippy the Dinosaur at the NW corner (7 cells inside the OSM notch, which is drawn 1.3 deg off the Institute grid and overhangs the real pavilion face by 2 m: points 7-11.6 m, rough), 27 trees along Schenley Dr Ext, 18 the clipped hedge in front of the Forbes range east of the pavilion (about 5 m high) and the edge of NH's end bay. 0 model-only cells. Without the two abutting buildings the tolerant IoU is about 0.945 and the rest is vegetation.
```

### Notes for integration

- `hideProcedural` is empty. Inside the plan there are only this way's own two parts plus slivers of NH (38.7 m²) and the
  Library (87.9 m²), which are their own heroes.
- `data/signs.json`: `SIGN_1..4` should get `font: "roman"` and `effect: "carved"` (shared file, not edited here).
- Cross-lane joins still to confirm: the Library's north face at v −64.6 (defect 1), NH's attic face at v −5.3 (defect 3),
  and one skylight value for the Carnegie roofs (defect 6).
- The renders of this pass were first written to `C:/blender/reference/carnegie_music_hall/renders/export/`, because a
  relative `--out` path is resolved against the drive root. They were moved into `renders/export/` here. Older stray
  renders of this lane (`massing_*.png`, `review/`) are still in `C:/blender/reference/carnegie_music_hall/renders/`, a
  folder outside the repo that other lanes also write to; they were left untouched.
