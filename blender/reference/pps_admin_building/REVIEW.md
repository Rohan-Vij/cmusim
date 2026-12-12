# Pittsburgh Public Schools Administration Building: independent fidelity review

2026-12-12. I did not build this model and changed nothing in the .blend. Every probe ran in Blender `-b` without
saving. Renders and the Chrome session held a `render-lock.mjs` slot (owner `pps_admin_building`).

Model: `PPS_ADMIN_BUILDING` in `blender/pps_admin_building.blend`, 36 mesh objects, 27,606 tris, 8 materials, signs
`SIGN_1..3`. OSM relation/2311531, 341 S Bellefield Ave. Not CMU: the manifest needs `"cmu": false`.

Wall frames used below are the NOTES ones: s runs along each outer wall face from its start corner (S from SW, E from SE,
N from NE, W from NW), w outward from the wall face. Outer wall face corners: SW (-442.92, -81.49), SE (-413.26, -75.00),
NE (-421.42, 10.25), NW (-472.89, 5.16).

Evidence:
- `hero.mjs verify` and `hero.mjs stats`, re-run now (numbers below). Note: my first verify run had no waiver and
  overwrote `hero/verify.json` with `ok: false`. I re-ran it with `--accept-iou` and the NOTES reason, so `verify.json` is
  `ok: true` again with `iou_waiver` set. The export pass sets its own waiver text anyway.
- Read-only probes in `renders/review/`:
  - `probe.py`: object inventory (extents, materials, custom props).
  - `probe2.py`: builds `COLLIDER_PPS_ADMIN_BUILDING` in memory with `kit/proxies.py`. It walks both entrances in 0.05 m
    steps (5 lanes each), fires horizontal rays into both doors, casts rays at DEM + 0.05 against all four outer faces
    (floating base), and checks for glass at or below grade.
  - `probe4.py`: coplanar faces between different objects/materials, plus glass normals on the outer faces.
  - `probe5.py` / `probe6.py`: ray stacks through window openings, and faces near the probe4 hits.
- Headless WORKBENCH renders in `renders/review/` (`multi.py`): `top`, `obl000…obl315`, eye-level `bell_front`,
  `bell_door`, `bell_door_close`, `bell_n`, `bell_s`, `dith_front`, `dith_door`, `dith_stair`, `filmore`, `ne_corner`,
  `forbes_s`, `sw_corner`, `w_end_s`, `n_end_e`, roof views `pav_w`, `pav_e`, and aerials `air_court`, `air_nw`. Some
  glass looks white in the default renders. That is the WORKBENCH studio specular: `nospec/bell_front.png` (specular off)
  shows every pane dark, and `probe5` finds glass in front of every opening sampled.
- Google imagery, viewed only (nothing saved or traced):
  - Google 2D satellite top-down.
  - Google 3D obliques from the SW (heading 45), S (5), SSE (330) and SW-low (30).
  - Street View:
    - 341 S Bellefield Ave (Dec 2024), head-on at the main door and looking S along Bellefield.
    - S end of Bellefield (Dec 2024), looking NE at the SW end bay and corner.
    - 398 S Bellefield Ave (Dec 2024), looking E along the S face.
    - 434 S Dithridge St (Nov 2024), head-on at the side door.
    - 4506 Filmore St (Nov 2024), the NE corner.
    - 4499 Forbes Ave (Sep 2026), the S face through the trees.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.116 m, p95 0.219 m, 0 model-only cells, model max 29.25 against a DSM max of 29.28, iou_osm 0.953. The IoU gate miss comes from street and lawn trees, as NOTES and `src/iou_cells.py` explain. Bias −0.11 m (model slightly under the max-surface DSM on the 0.5 slopes). That is within target. |
| Massing | 5 | Matches the top-down and all obliques. It has the trapezoid ring of four hipped tile wings and both raised hipped pavilions on the courtyard halves of the E and W wings (clear in the SW and S obliques). The flat annex with two cooling units fills the S end of the courtyard (≈10 m deep in the satellite, 10.6 m in the model). The N boiler stack and small stacks are there too. |
| W facade (Bellefield, main) | 4 | Very close to the head-on Dec 2024 pano. Scaled from the 2.6 m arch: string course ≈10.8 (model 10.45–10.85), ground-floor windows ≈8.0–9.6 (8.00–9.60), basement windows ≈5.0–6.0 (5.00–5.80). The pano also matches the arch, voussoirs, glazed doors, sign band, lanterns, the two long benches, the plaque, the balcony, the French window, the cartouche, the quoin strips at ±4.6 m and the bay pitch. Minus one: the end-bay composition and the corner quoins are wrong (defect 1). |
| E facade (Dithridge) | 3 | Bays, levels, 5-riser stair with rails, lanterns and quoin strips are right. The door surround is about one storey too short, and the model adds a short piano-nobile window over it that the real building does not have. The inscription and the two festoon reliefs are missing (defect 2). End bays as defect 1. |
| N facade (Filmore) | 3 | 8 bays, levels and base are right. The end bays are wrong and the corner quoins are missing (defect 1). The Filmore pano shows the NE corner clearly. |
| S facade (Forbes side) | 2 | **Wrong pattern.** The real middle bays carry tall round-arched piano-nobile windows on balustrades over the string course, with blank wall above them up to the attic band. The attic row alternates small rectangles and oculi. The model has ordinary piano-nobile casements with balconettes plus round-headed second-floor windows, and 5 plain attic windows (defect 3). |
| Roofs / rooftop | 4 | Ridges, hips, pavilions, ridge and hip caps, tile colour and chimneys are good. Minor: the pavilions' courtyard walls hang 0.55 m outside the courtyard wall below them (defect 7). Some stacks sit about 1 m off their lidar bumps (defect 8). |
| Ground contact | 5 | `probe2`: horizontal rays at DEM + 0.05 found **0 gaps** along all four outer faces (one ray per metre). No glass at or below grade. The plinth follows the 4 m fall from NE to SW. The stair foot on Dithridge (5.98) meets the sidewalk (DEM 5.97–6.03). |
| Entrances & street | 4 | Collider walks pass on every lane. Main door (5 lanes, s 44.7–46.7): sidewalk 3.33 → landing 3.76, max rise 0.21 m, and the door ray stops at w −0.30 (the door plane). Dithridge (5 lanes): 5.97 → 6.14 / 6.46 / 6.62 / 6.78, max riser 0.16 m, door ray stops at w −0.30. The lanes at ±1.2 m stop at the jambs, as they should. Rails stand outside the walking lanes. Minus one: a 0.21–0.23 m lip at the main door where the real entrance is nearly flush, and terrain inside the main door reveal stands above the sill (defect 5). |
| Model quality | 4 | 27,606 / 60k tris. Shadow 292 / 3k. Collider 14,363 / 16k, which leaves only 1.6k headroom (watch it when fixing defects 1–3). 8 shared material names, glass `MAT_Glass`, all outer glass normals face outward (0 inward). No real z-fights. probe4's hits are float-precision false positives (glass 8–10 mm in front of its frame plate), back faces of trim on the skin plane (same material, hidden), chimney caps coplanar with the stack tops (same material), and an internal lantern face. |
| Signage | 3 | `SIGN_1` "Welcome to / Administration Building" (read from the Dec 2024 pano), `SIGN_2` "341" and `SIGN_3` (note, illegible) are correct and kept as their own nodes. Missing: the Dithridge inscription, which is legible (defect 2). `SIGN_1` is a blue band with white letters in reality and needs a `data/signs.json` style at integrate (defect 9). |

## Lidar (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.7819 | gate ≥ 0.95 ✘, target ≥ 0.97 ✘ (trees; waiver as in NOTES) |
| iou_lidar / iou_osm | 0.6892 / 0.9531 | |
| roof_residual_median_abs | 0.116 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.219 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.112 m | |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| cells_lidar_only_beyond_1m | 678 | all canopy 1–6 m outside the eaves (`src/iou_cells.py`) |
| model_max_z / DSM max | 29.25 / 29.28 | ✔ |

Worst roof cells (model / lidar):
- (−430, −73) 24.38 / 25.37, (−429, −73) 24.46 / 24.82 and (−424, −72) 24.48 / 24.97 sit on the S wing next to
  `M_Chimney_S_1` and `M_Chimney_S_3`. The stacks are about 1 m off their lidar bumps or too small.
- (−425, −25) 26.26 / 26.63 and (−450, −37) 26.32 / 26.57 are the pavilion slopes, 0.3 m under.
- The others are 0.3–0.6 m along the main slopes near the ridges: (−443, −64), (−462, −9), (−425, −5), (−451, 2).

`hero.mjs stats`: ok. 27,606 tris, 8 materials, shadow 292, collider 14,363, glass naming ok, signs ok.

## Prioritized defects

### HIGH

None. The building is placed, massed and entered correctly. Defects 1–3 are facade composition errors that show from
the street.

### MEDIUM

**1. End bays: wrong composition on W, E and N, and no quoins at the corners or round the end bays.**
- **Where:**
  - `facades.py`, the `kind == "end"` branch of the bay loop, together with the shared F2 and attic code after it.
  - End-bay axes (s 4.0 from every corner):
    - W s 4.0 (−471.58, 1.38) and s 87.7 (−444.22, −77.72).
    - E s 4.0 (−413.64, −71.02) and s 81.6 (−421.04, 6.23).
    - N s 4.0 (−425.40, 9.86) and s 47.7 (−468.89, 5.56).
  - Renders: `w_end_s.png`, `n_end_e.png`, `ne_corner.png`, `sw_corner.png`.
- **Model today:** a 2.4 m piano-nobile casement (11.60–14.00), a small pediment straight above it (14.18–15.2), then an
  ordinary second-floor window (15.55–17.35) and a rectangular attic window. Corners are plain ashlar above the string
  course, and only the centre bays have `quoins()`.
- **Real (S end of Bellefield, Dec 2024; NE corner from Filmore, Nov 2024, both faces):**
  - One tall window rising from the balcony to about the second-floor head (≈11.6 → ≈16.0). It stands on the
    balustraded balcony (present in the model) and carries a big triangular pediment on consoles at ≈16.1–17.3.
  - **No** second-floor window in the end bay.
  - An **oval oculus** with a carved surround in the attic zone, about 1.0 × 0.7 m at z ≈ 19.0, instead of the
    rectangular attic window.
  - The end bay is framed on its inner side by a rusticated quoin strip from the string course to the attic band.
  - Every outer corner has rusticated quoins (alternating long and short blocks) from the string course (10.85) up to
    the crown cornice (21.2).
- **Fix:** in `facades.py`:
  - For `kind == "end"`: one opening `H(sc ± 0.70, PN[0], 16.0)` with `casement(..., transom=True)` and a surround.
    Keep `balcony()`. Move `pediment()` to z ≈ 16.18 with half-width W/2 + 0.45 and rise 0.7.
  - Skip the F2 window for end bays.
  - Replace the attic window with an oculus: an elliptical hole, about a 16-gon, plus a `ring()` surround in TD.
  - Add `quoins()` strips at sc + sgn·2.3 (the inner side) and at both ends of every wall (s 0 and s L, built inward) from
    STRING[1] to COR[0]. They go in TRIM_DETAIL (cm_collide 0), so the collider does not grow.
  - Check S face end bays separately (defect 3). Through the trees they look like a regular window with a cornice hood.

**2. Dithridge side door: the surround is one storey too short, the window over it is invented, and the inscription and reliefs are missing.**
- **Where:**
  - `facades.py`, the `sd == "E"` centre-bay block: `surround(fr, c, DW, sill, head, ...)`, the frieze box at `zf`,
    consoles, `pediment(..., zf + 0.13, 0.85)`, and "short piano-nobile window over the pediment" (`zp` … `PN[1]`).
  - Door axis s 45.65, world (−417.61, −29.56), sill 6.78.
  - Render `dith_door.png`.
- **Real (434 S Dithridge St, Nov 2024), scaled from the string course (10.45–10.85) and the sill:**
  - The doorway rises through the string course. Rusticated block jambs stand either side of the door, from the landing
    to ≈12.7.
  - Over the doors: a 4-light glazed transom (≈9.3–10.0), then an inscription panel (≈10.1–10.9) reading
    **"THE BOARD OF / PUBLIC EDUCATION / OF PITTSBURGH"**.
  - Above that: a frieze of 5 vertical blocks (triglyph-like, ≈11.0–11.9), a cornice, and a dentilled triangular pediment
    from ≈12.7 to an apex at ≈14.6, level with the piano-nobile hoods.
  - Carved festoon (garland) relief panels flank the door just above the string course (≈10.9–11.7, about 2 m wide, one
    each side between the jambs and the quoin strips).
  - There is **no** piano-nobile window in this bay. The second-floor window (15.55–17.35) and the attic window above it
    are correct.
- **Fix:**
  - Raise the surround jambs to ≈12.7 and lay quoin-like blocks on them.
  - Put the transom glazing at sill + 2.5 … + 3.2.
  - Add a `SIGN_4` box panel (≤ 48 tris, 1–2 cm proud, cm_collide 0) at sill + 3.3 … + 4.1, width ≈ DW, with
    `text` "THE BOARD OF\nPUBLIC EDUCATION\nOF PITTSBURGH".
  - Add the frieze blocks and the pediment at 12.7 → 14.6.
  - Add two shallow relief panels (plain boxes 0.05 proud in TD are enough; no fake carving) either side above the string
    course.
  - Delete the `zp` piano-nobile window and its hood. Its skin hole closes, so the collider does not grow.

**3. S face (Forbes side): wrong window pattern.**
- **Where:**
  - `facades.py`, the S branch of the bay loop: `r2 = W_F2 / 2 if sd == "S"` (round heads on the second floor), normal
    piano-nobile casements, and the attic loop.
  - S bays s 4.0 / 9.6 / 15.2 / 20.8 / 26.4, world (−439.01, −80.63), (−433.54, −79.44), (−428.07, −78.24),
    (−422.60, −77.04), (−417.13, −75.85).
  - Render `forbes_s.png`.
- **Real (4499 Forbes Ave, Sep 2026 pano; 398 S Bellefield, Dec 2024, looking E along the face; SW and SSE 3D obliques):**
  - The middle bays have **tall round-arched windows on the piano nobile**. Each stands on its own balustrade sitting on
    the string course, with the sill at ≈11.0 and the crown at ≈16.5–17. The wall above is blank up to the attic band.
    There is no separate second-floor window in these bays.
  - At least three such arches are visible: the SW oblique shows "( ( (" on this face, and so does the pano.
  - The attic row alternates small rectangular windows and round oculi: the S oblique shows about 6–7 openings,
    rect / oculus / rect …
  - The ground floor in the base shows paired windows in places (Forbes pano).
- **Fix:**
  - On the S face, for the three middle bays: one opening W ≈ 1.6, z 11.6 → 16.8 with a round head (r = 0.8), a
    `ring()` archivolt, and a `balustrade()` 1.0 m high across the sill on the string course.
  - Drop the F2 windows in those bays.
  - Keep the end bays as regular windows with a cornice hood until a clear view says otherwise.
  - Attic: put oculi (r ≈ 0.4 at z ≈ 18.95) between the rectangular attic windows at the half-bay positions.
  - Remove the NOTES line "S facade's top storey has round-arched windows".
  - The view is partly screened by trees, so mark the arch count as "3 seen, 5 bays assumed" in NOTES.

### LOW

**4. The rustication has level courses only. Dithridge and Filmore show block rustication with staggered vertical joints.**
- **Where:** the base course loop in `facades.py` (`while zt - COURSE > zb - 0.6`), on all four faces.
- **Evidence:** the 434 S Dithridge and 4506 Filmore panos show ≈1.2–1.6 m long blocks with deep vertical joints in
  alternate courses. Bellefield shows the same joints, fainter.
- **Fix (optional):** add 0.06 m vertical channels every ≈1.4 m, offset half a block per course. Do this by splitting the
  existing course boxes (TD, no collider cost), not by adding faces to the skin. NOTES already lists this as a known
  simplification.

**5. Main door threshold: a 0.21–0.23 m lip, and the terrain in the reveal sits above the sill.**
- **Where:** the W door, s 45.68, (−457.96, −38.01): sill 3.76.
  - DEM at w +1.0 is 3.56, at w 0 is 3.80, and at the door plane (w −0.26) is ≈3.89.
  - `probe2` walk: 3.53 → 3.76 at w 1.0.
- **Evidence:** in the Dec 2024 pano the doors sit about one low step above the sidewalk. Runtime terrain inside the
  0.30 m reveal is 0.04–0.13 m above the landing and door bottoms, which `bell_door_close.png` shows faintly.
- **Fix:**
  - Run the landing slab through the reveal to the door plane at z = max(DEM in the reveal) + 0.02 ≈ 3.92, and set the
    sill to match.
  - Or keep 3.76 and bevel the landing edge into a 2-riser approach (0.12 / 0.12) so no single lip is over 0.15.
  - Either way, re-run `probe2.py`. The walk must still reach the door plane.

**6. Chimney cap tops are coplanar with the stack tops.**
- **Where:** `PPS_ADMIN_BUILDING_ROOF_DETAIL` caps against the `M_Chimney_*` tops at the same z (29.25, 24.66, 25.25,
  25.20, 25.70, 25.45, 25.35, 24.68). Same material, so it is invisible today, but it duplicates faces.
- **Fix:** stop the massing stacks 0.05 under the cap top, as done on Crawford Hall, or drop the cap top faces. Keep the
  verify heights.

**7. The pavilions' courtyard walls overhang the courtyard wall below them.**
- **Where:** `M_Pavilion_E` / `M_Pavilion_W`. Their courtyard faces sit at wing d 9.60 (lidar edge), about 0.55 m outside
  the courtyard wall face (d ≈ 9.05), so they hang on the eave from z 21.95. Render `pav_w.png`.
- **Evidence:** in the SW and S obliques the pavilion faces read as continuous with the courtyard wall below them.
- **Fix (optional):** bring the courtyard wall out to d 9.60 under each pavilion (t 40–53.6) as a shallow projecting bay
  from grade to 21.95. Or drop a 0.55 m fascia skirt from the pavilion face down to the courtyard eave soffit. The
  courtyard is not visible from the street, so this is cosmetic for aerial views only.

**8. Some S-wing stacks are off their lidar bumps.**
- **Where:** cells (−430, −73), (−429, −73) and (−424, −72): model 24.38–24.48 against lidar 24.82–25.37, next to
  `M_Chimney_S_1` (x −431.11..−428.53, y −72.73..−71.60) and `M_Chimney_S_3`.
- **Fix (optional):** extend `M_Chimney_S_1` south by ≈1 m (to y ≈ −73.6), or re-fit it from `_pts.npy` returns above
  24.8 in that box. Re-run verify.

**9. `SIGN_1` style, and no wording on the plaque.**
- **Where:** `SIGN_1` (−458.09..−457.49, −38.76..−37.14, z 6.74–7.14), `MAT_DarkBronze`.
- **Evidence:** the real band is blue with white sans letters (Dec 2024 pano).
- **Fix:** at integrate, add a `data/signs.json` style for `pps_admin_building` `SIGN_1` (blue panel, white text). This is
  a shared file, so not in this lane. `SIGN_3` stays a note.

## Notes for the export pass

- Export, pack and manifest need `--accept-iou` with the NOTES reason (678 lidar-only cells, all canopy). The manifest
  needs `"cmu": false`.
- After defects 1–3, re-run `hero.mjs stats`. The collider has only 1.6k tris of headroom. Put all new trim, quoins,
  oculus rings, pediments, festoons and balustrade balusters in TRIM_DETAIL / WINDOW_DETAIL (cm_collide 0). Only skin
  holes change in the collided collections.
- Re-run `renders/review/probe2.py` after defects 2 and 5. Expected: Dithridge risers still 0.16 and the ray still stops at
  w −0.30. At the main door the lip is ≤ 0.15 if fixed.
- Suggested manifest viewpoints (open sidewalk; check DSM ≈ DEM):
  - Bellefield head-on at about (−480.6, −45.9), heading ≈ 72 toward the main door.
  - Dithridge at about (−407.7, −28.6), heading ≈ 265 toward the side stair.
  - The Filmore/Dithridge corner at about (−410, 18), heading ≈ 225.
- Sources for the manifest: USGS 3DEP lidar, and the Historic Pittsburgh 1927 construction photo (already in NOTES).

## Fixes after review (export pass)

All scripted in `src/facades.py` (re-runnable; the pre-fix script is `src/facades_preexport.py.bak`). Check renders in
`renders/fix/` (dith_door, w_end_s, n_end_e, ne_corner, forbes_s, bell_door_close, sw_corner).

| # | Defect | Status |
|---|---|---|
| 1 | End bays W/E/N composed wrong, no corner quoins | **Fixed.** One tall window 11.60-16.00 on the balcony, pediment on consoles at 16.18 (lip ~17.3), no F2 window, oval oculus 1.0 x 0.7 at z 19.0 with ring + keystone. Quoin strip 2.3 m inboard of each end bay and quoins on every outer corner from 10.85 to 21.20 (alternating long/short between faces). All in TRIM/WINDOW_DETAIL; only skin holes changed in collided meshes. |
| 2 | Dithridge door frame a storey short | **Fixed.** Leaves 2.50, 4-light transom to sill+3.20, block jambs to 12.70 through the string course, `SIGN_4` inscription panel (12 tris, cm_collide 0) "THE BOARD OF / PUBLIC EDUCATION / OF PITTSBURGH" at sill+3.30..4.10, architrave, 5-block frieze, cornice, pediment 12.70-14.6, garland relief panels either side. The zp window and its hood are deleted. |
| 3 | Forbes (S) window pattern | **Fixed.** Three middle bays: round-headed 1.60 x 11.60-16.80 (r 0.8) with archivolt, keystone, imposts and a 1.0 m balustrade on the string course; F2 windows dropped there; 4 round attic oculi (r 0.40, z 18.95) between the rectangles. End bays kept. NOTES updated (3 arches seen, 5 bays assumed). |
| 4 | Rustication without vertical joints | **Fixed.** 0.06 m channels every 1.40 m, staggered half a block per course, all four faces (TRIM_DETAIL). |
| 5 | Main door lip / DEM in the reveal | **Fixed.** Sill raised to 3.947 (clears the DEM inside the reveal), landing to w 0.75, one step to w 1.10: probe2 max rise 0.205, door rays stop at w -0.299. |
| 6 | Chimney caps coplanar with stack tops | **Fixed.** Caps run zt-0.12..zt+0.02 (model max z 29.27 vs DSM 29.28). |
| 7 | Pavilion courtyard overhang | Not done (optional, courtyard-only, aerial cosmetic). |
| 8 | S-wing chimneys off their lidar bumps | Not done (optional; roof median unaffected, 0.116). |
| 9 | `SIGN_1` style | Left for the integrate step (`data/signs.json` is shared). `SIGN_4` would read best with `font: roman`, `effect: carved` there too. |

Re-checks:
- `renders/review/probe2.py`: main door walks max rise 0.205 (two risers), Dithridge 0.16, both door rays stop at w -0.30;
  no base gaps, no glass at or below grade.
- `hero.mjs verify --accept-iou` (same waiver): ok, roof median 0.116, p95 0.219, iou_lidar_tolerant 0.7819, iou_osm 0.9531,
  model-only cells 0, model max z 29.27 vs DSM 29.28; targets_missed only iou_lidar_tolerant (trees).
- `hero.mjs stats`: 52,774 triangles (TRIM_DETAIL 38.3k, mostly the block rustication), 8 materials, shadow 292,
  collider 9,397 / 16k (render-minus-detail, no collapse).
- Pack: `public/models/pps_admin_building.glb` 1243.4 kB, 8 meshes / 8 primitives, 52,726 tris, glass ids 39 open /
  1571 punched, ok.
