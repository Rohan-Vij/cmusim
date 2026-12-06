# Carnegie Library of Pittsburgh - Main (Oakland) (`carnegie_library_oakland`, OSM way/31899524): independent fidelity review

Reviewer pass 3, 2026-12-06. I did not build this model and I changed nothing in it. The .blend was never saved: every
check ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`, `os._exit`). Every render and
the Chrome session held a `render-lock.mjs` slot (`carnegie_library_oakland`), released after each burst.
Plan numbers use the NOTES.md grid (TH = 18.5°, u ENE along Forbes, v NNW): `x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`.
Model: `CARNEGIE_LIBRARY_OAKLAND` in `blender/carnegie_library_oakland.blend` (62 mesh objects, 18,835 tris, 7 materials).

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run by me into scratch JSON without the waiver, so the gate shows. The numbers
  match the facade pass.
- A world-space audit of all 62 objects: bounds, materials, `cm_collide`, `text`, zero-area faces (none), smooth faces (none),
  non-manifold edges, and a coplanar scan (a face centre within 4 mm of another object's face, |n·n′| > 0.999).
- A normal check: every facade face ray-cast along its normal against the massing, and the column shaft normals against
  the column axis.
- A ground-contact scan: massing bottoms against the DEM, plus doors and stair against the DEM and terrace.
- **Joins with the sibling heroes.** I took read-only snapshots of `carnegie_music_hall.blend`, `carnegie_natural_history.blend`
  and `carnegie_museum_of_art.blend` from 2026-12-06 03:4x and appended their collections in memory. With them I
  ray-cast roof profiles across both party lines, ran a 0.5 m overlap/gap grid over the outline, and rendered the joins.
- WORKBENCH renders:
  - top-down and 8 obliques (headings 0–315°, 95 m out, 60 m up), with the siblings loaded;
  - 6 eye-level views: west stair, loggia, south turret, south front east, SW corner, NW pavilion;
  - close-ups of the frieze, the court, the stack, the north party line, the east join, the u −514.7 roof join and the
    u −483.5 cornice;
  - the street set again with backface culling on.
- Google imagery, viewed only and never saved:
  - Google 3D oblique from the SW (heading 40, tilt 55) over the library and the Institute;
  - user pano Jun 2014 (Patrick Eckford-Zbašnik) at the foot of the west stair, zoomed at 15–20° FOV on the loggia and the
    court-front tablets;
  - David Sadd pano Dec 2019 on the Schenley Dr lawn (turret and south front);
  - Daniel Klein pano Apr 2024 at the SW pavilion (balcony).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof residual median 0.09, p95 0.40, bias −0.03, 0 model-only cells, model max 30.1 (stack penthouse). The IoU gate is missed: `iou_lidar_tolerant` 0.8421. NOTES attributes the 934 lidar-only cells to the abutting Natural History and Music Hall and to Schenley Dr trees, and verify's lidar-only samples all lie off the plan (east and north-east, in the neighbours). The waiver is justified, but 53 of those cells are the unmodelled party-wall strip of defect 2, which is real structure. Worst roof cell: (−437, −231), u −487.7 v −80.4, model 18.42 vs lidar 20.32, the corner of the north range cornice over the north well; minor. |
| Massing | 4 | Google 3D agrees: the E-plan with hipped NW/SW pavilions, the central range with a flat crest and chimneys, the middle wing's hipped roof between two dark light wells, the flat-roofed stack with its grid west face rising above both ranges, the turret under the main cornice, and the stack strip against the Natural History. Off: the open slot on the north party line (defect 2). |
| West / court front | 3 | Matches the Jun 2014 pano: two pavilions with balconies on brackets, the recessed court front with 4 biforate arched windows and roundels each side, the loggia with three arched doors, lanterns, a colonnade and tall windows behind it, and a stair between cheek walls. Off: the main storey has 3 windows a side where the real front has 4, one under each arched window (defect 4). The eight carved name tablets and the "FREE TO THE PEOPLE" band are missing (defect 1). |
| South front (Schenley Dr) | 4 | Rustication, rectangular main-storey windows, biforate arched windows with roundels, the frieze of sunk panels, modillion cornice and turret (two window tiers, cone under the main cornice, door at grade) all match the Dec 2019 pano. A 12 cm jog in the cornice at u −483.5 (defect 6). |
| Pavilions, north face | 4 | The SW and NW pavilions' west faces (3 bays, balcony slab and balustrade on brackets over the main storey) match the Apr 2024 pano. The north party wall is plain and is hidden by the neighbours except along defect 2. |
| Roofs | 3 | Ridge lines, crest, chimneys, stack roof and penthouse fit the lidar. Problems: roof colour (defect 8), a z-fight seam across the north range at u −514.7 (defect 7), steps against the Natural History roofs at u −450.3 (defect 5), and the 12 cm ridge and cornice step at u −483.5 (defect 6). |
| Ground contact | 4 | The loggia doors stand on the 3.2 terrace and the turret door at grade (bottom 1.79 = DEM). The stair foot is 0.4 below grade and the plinth meets the DEM. No floating massing: the only "gaps" the scan found are the well infills, which stand on the well deck. |
| Model quality | 3 | 18,835 tris (≤ 60k), 7 materials (≤ 8), SHADOW 618 / 3000, COLLIDER 13,441 / 16,000, glass naming ok, no zero-area or smooth faces. But the six loggia column shafts are inside out (defect 3), and there are same-facing coplanar overlaps (defects 5, 7, 9). |
| Signs | 2 | `SIGN_1..3` (RVMFORD, FVLTON, WATT) and the `(...)` notes on `SIGN_4..9` follow the lettering rule. But the most legible carved lettering on the building, at the main entrance, is not modelled at all (defect 1), and the user's brief names exactly this ("names of authors in the frieze"). |
| Joins with the Carnegie siblings | 2 | Materials match (`MAT_Sandstone` (0.62, 0.58, 0.50) and `MAT_MetalRoof` (0.42, 0.42, 0.40) are identical in all three lanes). But there is a 1.6 m open slot to the Music Hall (defect 2), and the roofs step 0.5–0.7 m at the Natural History line with an exposed gable end and a z-fight there (defect 5). The cornice tops agree (≈ 20.1–20.3 on both sides). |

## Lidar metrics (re-run, no waiver)

`roof_residual_median_abs` 0.09, `roof_residual_p95_abs` 0.401, `roof_bias_median` −0.03, `iou_lidar_tolerant` 0.8421, `iou_lidar`
0.7853, `iou_osm` 0.9394, `cells_model_only_beyond_1m` 0, `cells_lidar_only_beyond_1m` 934, `gate_missed` [iou], `targets_missed` [iou].
The export pass must re-run verify with the NOTES waiver, changing its "936" to **934** (the stair covers two cells now).
If defect 2 is fixed in this lane, re-count, because the 53 strip cells inside the OSM outline become model cells.

## Prioritized defects

### HIGH

**1. The carved lettering of the main entrance is missing: "FREE TO THE PEOPLE" and the eight author-name tablets on the court front.**
- **Where:**
  - The loggia front, `Face fL` at u −515.0, v −103.4 … −91.8.
  - The court front, `Face fC` at u −512.2, v −115.4 … −103.4 and −91.8 … −79.5 (`elevation("C", ...)` in `src/facades.py`).
  - Today there is nothing between the band course (8.35–8.7) and the arched windows' sill course (10.45–10.6) on the court front.
    The loggia front is plain between the keystones (top 7.45) and the band course.
- **Evidence:** the Jun 2014 west-stair pano, zoomed to 15–20° FOV, reads clearly:
  - Over the three doors, on the plain band under the podium cornice, one line about 8 m long: **FREE TO THE PEOPLE**.
  - Under each upper arched window, a sunk tablet with three stacked names.
  - North half (left from the stair), from the outer bay inward:
    1. `HOMER / HERODOTUS / CICERO`
    2. `VIRGIL / CHAUCER / TASSO`
    3. `SHAKESPEARE / JONSON / MILTON`
    4. `MOLIERE / POPE / VOLTAIRE`
  - South half, from the loggia outward:
    1. `GOLDSMITH / GOETHE / SCOTT`
    2. `IRVING / MACAULAY / LONGFELLOW`
    3. a third tablet starting `TH…`, hidden by a tree
    4. a fourth tablet, hidden by a tree.
  - These are the "names of authors" the brief asks for. The south frieze's RVMFORD / FVLTON / WATT are scientists and
    inventors.
- **Fix:**
  - Add `SIGN_` box panels (≤ 48 tris, 2–3 cm proud, `MAT_Sandstone`) with the real wording, lines split on `\n`.
  - Tablets: about 2.3 × 0.95 m, centred on the arched windows (`up_s` / `up_n` = 1.8, 4.6, 7.4, 10.2 m from each end), z ≈ 9.0–9.95.
    Give each one a `MAT_SandstoneDark` sunk-panel frame like the frieze panels.
  - The two hidden tablets get `(...)` notes (e.g. "(court-front tablet, south half, 3rd from the loggia: starts TH..., rest hidden by a tree)").
  - Inscription: a panel about 8.4 × 0.5 m on the loggia front at z ≈ 7.6–8.2, text `FREE TO THE PEOPLE`.
  - For the integrate step (signs.json is shared): use the same carved style as SIGN_1..3 (`font: roman`, `effect: carved`,
    `background: none`, `align: center`). The tablets need about 0.22 m letters.

**2. A 1.6 m open slot between the library and the Music Hall along the north party line, u −514.7 … −483.5.**
- **Where:**
  - Library: `M_Body_N_E`, `M_RangeN_E`, `M_RangeC_N` and `M_RoofHouse_NE` stop at v −64.6 (`NR_N_E`).
  - Music Hall: the `carnegie_music_hall` auditorium gable end starts at v −63.0 (their NOTES: "south gable end at v −62.9").
  - Between v −64.6 and −63.0 there is no geometry in either model for 31 m, from the NW pavilion (u −514.7) to the
    Natural History `M_WestStrip` (u −483.8). It is a trench open to the sky, down to the terrain.
  - World centre (−447.0, −220.8), e.g. at u −500, v −63.8.
- **Evidence:**
  - Ray-cast tops with both models loaded: at u −505 / −495 / −485, library 22.0–22.9 at v −64.8, nothing at −64.4 … −63.5,
    Music Hall 23.8 / 23.95 / 19.2 from v −63.0. The overlap/gap grid finds about 190 empty 0.5 m cells inside the OSM ring
    along v −64.
  - Lidar points in the strip are solid structure, not a gap: at u −500, v −64.2 … −63.0, max 28.3–28.5 and median 24.4–28.1;
    at u −490 and −486, median 21.3–22.6.
  - The render `slot_north` shows the dark trench between the north range roof and the Music Hall gable.
  - The two lanes each assumed the other owns the strip: library NOTES says "the Music Hall's roofs / pediment … stand at
    v −64.5..−63.5", and Music Hall NOTES says its gable end is at −62.9.
  - Every same-facing coplanar overlap on the party wall (defect 9) sits in this trench, so it is visible too.
- **Fix (this lane, since the strip is inside this OSM outline):**
  - Between u −514.7 and −483.5, extend the north party wall to v −63.0. Either set `NR_N_E` = −63.0 for that span, or add
    `M_PartyN` (u −514.7 … −483.5 × v −64.6 … −63.0).
  - Give it a flat top at the lidar median, about 21.7 at u −490 … −486 rising to 24.4 at u −500. A stepped or sloped cap
    that follows the north slope is fine.
  - Keep the Music Hall's gable face as the north limit, and tell the Music Hall lane the line is now −63.0, so they do not
    also extend south. East of u −483.5 the Natural History hall wall (v −65.3) already covers the line.
  - Re-run verify: about 53 lidar-only cells become matched, so update the waiver text.

### MEDIUM

**3. The six loggia column shafts are inside out (all shaft normals point at the axis).**
- **Where:** mesh `F_LoggiaColumn`, shared by `F_LoggiaColumn_1..6` (`_FACADE_W`, u ≈ −514.1 … −514.4,
  v −101.9 … −93.3, z 9.0–15.0), built by `column_mesh()` in `src/facades.py`.
- **Evidence:**
  - All 36 shaft faces between z 9.4 and 14.5 have `normal · radial` < 0 (0 face outward).
  - `bmesh.ops.recalc_face_normals` cannot orient an open tube (no caps; 24 boundary edges) that is merged with three
    closed boxes, and it flipped the tube.
  - `MAT_Sandstone` has backface culling on and glTF is single-sided, so in the sim the shafts show their back half lit
    from the wrong side. At the main entrance they read as dark, flat strips.
- **Fix:** build the shaft quads with outward winding, e.g. `(A[k], B[k], B[l], A[l])`, or cap the tube and run recalc on
  the tube alone before adding the boxes. Check that `normal · radial` > 0 for every shaft face.

**4. The court front's main storey has 3 windows a side. The real front has 4, one under each arched window.**
- **Where:** `elevation("C", fC, [2.4, 6.0, 9.6], up_s, ...)` and the mirrored call, in `src/facades.py` at the
  section "2d. pavilion returns, court". Glass at u −512.21, v −113.0 / −109.4 / −105.8 and −89.1 / −85.5 / −81.9.
- **Evidence:** the Jun 2014 pano, both halves: four rectangular eared windows in the rusticated storey, each under an
  arched window and its name tablet. The basement windows follow the same 4-bay rhythm. NOTES flagged this as an
  assumption ("assumes 3 main-storey windows per side").
- **Fix:**
  - Use the arched-window positions for the main storey: `[1.8, 4.6, 7.4, 10.2]` from SR_N, and mirrored from NR_S.
  - Narrow the windows to fit the 2.8 m pitch, with a half-width of about 0.65 and a surround of 0.2.
  - Keep the basement windows on the same centres.

**5. Roof steps, an exposed gable end and a z-fight at the Natural History party line (u −450.3).**
- **Where:**
  - `M_RangeN_E2`, `M_RangeS_E` and `M_XGable_NH` at u −450.3, against NH `M_Cross_A`, `M_Cross_C` and `M_Link_1`.
  - World points: north range (−403.3, −213.9); south range / gable (−386.0, −265.4).
- **Evidence (ray-cast tops 0.5 m either side of the line):**
  - **North range:** the south slopes agree within 0.06 m (v −80 … −72). The ridges differ: library `NR_RV` −71.35 against
    NH −70.88. So the north slopes step by 0.6 m: v −70 lib 24.46 / NH 25.05, v −68 23.24 / 23.85.
  - **South range:** library `SR_RV` −123.4 against NH −122.9. The north slope steps by 0.6–0.7 m: v −116 20.77 / 21.46,
    v −120 23.21 / 23.77.
  - **`M_XGable_NH` (v −132 … −124):** at the line it stands at 24.0. The NH roof just east is `M_Cross_C`'s south slope,
    at 21.4–23.7. So the gable's vertical east end is exposed for up to 2.6 m.
  - That end face is **same-facing coplanar** with `M_RangeS_E`'s east face, over 44 m² (u −450.3, v −129.2, z 19.3–24),
    so the exposed part z-fights.
  - NH `M_Link_1` pokes 0.1–0.5 m through the gable's slopes at u −455.5 … −451, v −132 … −130.5.
- **Fix:**
  - (a) Agree one ridge line per range with the NH lane at the party line. The point fits differ by 0.5 m, and splitting the
    difference (v −71.1 / −123.15) keeps both within their residual. Either lane can then nudge its slope.
  - (b) In this lane, end `M_RangeS_E`'s east face 2 cm short (u −450.32) under the gable, or cut the gable's end face out
    of `M_RangeS_E`, to remove the coplanar pair.
  - (c) Tell the NH lane that the gable's east slope must continue into a valley against `M_Cross_C`, and that `M_Link_1`
    should stop at the library cornice line (v −132.05).

### LOW

**6. 12 cm jog in the eave, corona and modillion row at u −483.5 (south front and north range).**
- **Where:** `RIDGE` 25.40 vs `RIDGE_E` 25.28 (`U_RIDGE_STEP` −483.5) in `src/massing.py`. `ZB_S` / `ZB_N` follow the ridge,
  so the cornice and the modillion row step together. World (−418.4, −273.2), z 18.6–20.1.
- **Evidence:** the close-up render `j_step_s` shows the corona and the modillion row offset by about 0.12 m. The lidar
  ridge step is within the fit noise, and the real cornice is continuous (Dec 2019 pano).
- **Fix:** keep the eave and cornice height constant along each range, so the 0.12 m difference goes into the ridge only
  (east of −483.5, slope 0.61 → 0.603). Or use one ridge, 25.34.

**7. A dark z-fight seam across the north range roof at u −514.7.**
- **Where:** where `M_RangeN_W` meets `M_RangeN_E`, world (−464.5, −233.8) … (−466.0, −229.3), z 19.4–25.4. The coplanar
  scan finds back-to-back faces over 66 m², and same-facing `M_RangeN_W` / `M_Body_N_W` faces at z 19.4.
- **Evidence:** renders `slot_north`, `obl_000` and `j_nw_roof` show a speckled dark line along u −514.7 from eave to ridge.
- **Fix:** build the north range as one roof solid with the hip at the west end, or overlap the two by 5 cm with identical
  slope planes and drop the internal end faces.

**8. The pitched roofs read grey. Google 3D shows warm tan-brown seamed metal.**
- **Where:** `MAT_MetalRoof` (0.42, 0.42, 0.40). It is shared with `carnegie_music_hall` and `carnegie_natural_history`.
- **Evidence:** in the Google 3D SW oblique, every library and Institute pitched roof is a light warm tan-brown with fine
  down-slope seams, not neutral grey.
- **Fix:** change it in all three lanes together, or at integrate, to about (0.36, 0.31, 0.25) linear, so the materials
  still match at the joins.

**9. Same-facing coplanar faces on the north party wall.**
- **Where:**
  - `M_RangeC_N` / `M_RangeN_E` / `M_Body_N_E`: north faces at v −64.6, 111 + 104 + 69 m², z 16.7–24.4.
  - `M_RoofHouse_NE` / `M_RangeN_E2`: 10 m² at v −64.6.
- **Fix:** they disappear behind the new party block of defect 2. Otherwise inset the roof solids' north faces by 2 cm.

**10. The turret wall top and the cone's rim overlap (same-facing).**
- **Where:** `M_Turret` (to 17.15) and `M_Turret_Roof` (from 16.90), 24 faces, 5.2 m², at the turret rim, z 16.9–17.15
  (e.g. world (−436.7, −285.4)). The turret corona (16.75–17.16, 0.42 proud) hides it today.
- **Fix:** end the turret wall at 16.90.

**11. Loggia colonnade rhythm.**
- **Where:** `NCOL = 6`, evenly spaced between the piers.
- **Evidence:** the Jun 2014 pano shows coupled columns at each end and four single columns between them, 8 shafts in all.
- **Fix:** optional. Put two columns against each pier and four between them.

**12. Entrance stair (unconfirmed).**
- **Where:** `F_EntranceStair`, which has one flight of 10 risers from grade to the 3.2 terrace.
- **Evidence:** the Jun 2014 pano suggests a lower flight, a landing, and a short upper flight to the door sills. The lidar
  terrace (3.22–3.26 at u −516) agrees with the model's top.
- **Fix:** none needed unless a better view confirms the landing.

### Not defects / accepted

- The IoU waiver is accepted, apart from the 53 strip cells, which are defect 2.
- The light glass on the court front's main-storey windows in the WORKBENCH renders is studio-light specular. All 163
  `MAT_GlassDark` faces in `F_Windows` face outward, 12 mm proud of the wall.
- The south-frieze names RVMFORD / FVLTON / WATT and the STEP… note are consistent with the Dec 2019 pano, and they are
  carved names of scientists and inventors on that front. Not changed.
- `M_XGable_NH` belongs in this outline (NOTES open point 2). The NH lane stops `M_Link_1` at v −130.4, so it is not
  modelled twice. Only the slope continuation and the small overlap of defect 5 remain.
- `MAT_Sandstone`, `MAT_MetalRoof` and `MAT_SkylightGlass` are identical in value across the three Carnegie lanes.
  `MAT_GlassDark` / `MAT_DarkBronze` match NH. The Music Hall uses `MAT_Glass` (0.11, 0.14, 0.15) for the same punched
  windows: a naming difference for the integrate step, not a library defect.
- `SIGN_1..9` are `MAT_Sandstone` box panels sitting back-to-back on the wall face (opposite-facing coplanar, which is
  intended), with `cm_collide` 0.

## Fixes after review (export pass, 2026-12-06)

All scripted: `src/massing.py` and `src/facades.py` (backups `*_preexport.py.bak`); `facades.py` re-runs the massing,
rebuilds every collection, box-projects UVs (1 unit = 1 m) on all 73 meshes and saves.

| # | Defect | Fix |
|---|---|---|
| 1 | Entrance lettering missing | `SIGN_10` "FREE TO THE PEOPLE" (8.4 x 0.6 m panel on the loggia front, z 7.6-8.2; the channel joints skip the band). `SIGN_11..16` the six legible tablets with the wording on three lines (`\n`): HOMER / HERODOTUS / CICERO, VIRGIL / CHAUCER / TASSO, SHAKESPEARE / JONSON / MILTON, MOLIERE / POPE / VOLTAIRE (north half, outer bay inward), GOLDSMITH / GOETHE / SCOTT, IRVING / MACAULAY / LONGFELLOW (south half, from the loggia). `SIGN_17/18` `(...)` notes for the two tablets hidden by trees. Tablets 2.3 x 0.95 m at z 9.0-9.95, centred on the arched windows, 2.5 cm proud, `MAT_Sandstone`, each in a `MAT_SandstoneDark` sunk frame. 12 tris each. |
| 2 | Open slot on the north party line | `M_PartyN` (u -514.75..-483.5, v -64.65..-63.0): the raised gable end wall between the two roofs, with its coping on the lidar (80th percentile of the points in v -64.3..-63.5 per 1 m: 21.4 at the ends, the Music Hall's ridge monitor end rising to 28.3 at u -499.7). **Music Hall lane / integrate: the shared line is now v -63.0**; their review asks them to extend to -64.6, which would only overlap this block (same material). |
| 3 | Column shafts inside out | `column_mesh()` no longer runs `recalc_face_normals` (it flipped the open tube); the shaft quads and boxes are wound outward. Checked: 0 shaft faces facing the axis. |
| 4 | 3 court-front windows a side | 4 a side, under the arched windows (s 1.8 / 4.6 / 7.4 / 10.2 from each end), half-width 0.65; basement windows on the same centres. |
| 5 | Roof steps / z-fight at the NH line | East of u -483.5 the range roofs (`roof_skew`) keep the west eaves and run the ridge straight to the NH cross wings' sections at the party line, ray-cast from `carnegie_natural_history.blend` (04:05): north ridge v -71.35 / 25.40 -> -70.88 / 25.58 (slope 0.60), south -123.4 / 25.40 -> -122.90 / 25.45 (slope 0.58). `M_RangeS_E` ends at u -450.32, so its end face is no longer coplanar with the gable's. `M_XGable_NH` now uses NH `M_Link_1`'s section (ridge u -452.81, slopes 0.60 / 0.61) with the ridge on the lidar (25.40). **Left to the NH lane:** continue the gable's east slope (u -450.3..) into a valley against `M_Cross_C`, and stop `M_Link_1` at v -132.05 (its ridge 25.52 still stands 0.12 m over this gable's 25.40). |
| 6 | 12 cm cornice jog at u -483.5 | Gone: the eaves are constant along each range (the ridge alone changes east of -483.5). |
| 7 | Seam on the north range at u -514.7 | `M_RangeN_W` is now one solid (L-shaped plan, `roof_env`: prism cut by the two slope planes and the hip plane) from the west hip to u -483.5; its end section is shared vertex-for-vertex with `M_RangeN_E2`. |
| 8 | Roof colour | Not changed here: `MAT_MetalRoof` is shared with the Music Hall and NH lanes, so it should change in all three at integrate (about (0.36, 0.31, 0.25)). |
| 9 | Coplanar faces on the north party wall | West of -483.5 they are inside `M_PartyN`; `M_Body_N_E` and `M_RoofHouse_NE` now stop 2 cm short of v -64.6. |
| 10 | Turret wall / cone rim | `M_Turret` ends at 16.90, the cone's rim. |
| 11 | Colonnade rhythm | 8 shafts: a coupled pair against each pier and four single columns between, five back-wall windows between the pairs. |
| 12 | Stair landing | Not changed (unconfirmed). |

Checks after the fixes (`renders/export/`: `loggia.png`, `court_n.png`, `air_sw.png`, `air_se.png`, WORKBENCH, under the
render lock): the loggia, tablets and 4-bay court read as in the Jun 2014 pano; the north party wall closes the slot.

`hero.mjs verify` (waiver updated to the new count): `roof_residual_median_abs` **0.082** (was 0.09), `roof_residual_p95_abs`
**0.351** (was 0.401), bias -0.019, `iou_lidar_tolerant` **0.8509** (was 0.8421), `iou_osm` 0.9502, lidar-only cells **882**
(was 934; `src/iou_cells.py`: ~640 Natural History, ~186 Music Hall, 58 Schenley Dr trees, 13 inside the outline along the NH
hall wall east of u -483.5), model-only 0, `gate_missed` [], `ok` true. `hero.mjs stats`: 19,393 tris, 7 materials,
SHADOW 654 / 3000, COLLIDER 13,841 / 16,000 (no collapse), signs ok, ok true. Packed glb: 622 kB, 7 primitives, 19,177 tris.
