# Mellon Institute (`mellon_institute`, OSM way/25795368): independent fidelity review

Reviewer pass 3, 2026-12-04. I did not build this model and I changed nothing in it. The .blend was never saved. Every
check ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`, `os._exit`). All renders and
the Chrome session held a `render-lock.mjs` slot (`mellon_institute`), released after each burst. The Chrome tab was
closed as soon as the imagery burst ended.

Plan numbers use the frame from NOTES.md (TH = 12.3°, u ENE along Fifth Ave, v NNW, Fifth Ave front = largest v,
symmetric about u = UC = −434.38): `x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`. Model: `MELLON_INSTITUTE` in
`blender/mellon_institute.blend` (114 mesh objects, 31,952 tris, 13 materials), built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero/verify.json` and `hero/stats.json`, written at 20:25 from the .blend saved at 20:23 (the current file).
- A world-space audit of all 114 objects: bounds, materials, `cm_collide`, `text`, zero-area faces (none), smooth faces
  (none), non-manifold edges, lowest vertices against the DEM, and a coplanar scan (face centre within 4 mm of another
  object's surface, |n·n′| > 0.999). Plus a probe of the loggia glass panes, the step extents and `SIGN_1` against the frieze.
- WORKBENCH renders in `renders/review/`: top-down (ortho 125 m), 8 obliques (headings 0–315°, 110 m out, 75 m up),
  8 eye-level views (Fifth front, NE, Dithridge mid, SE, alley, SW, Bellefield mid, NW), and close-ups (steps, step
  cheek, loggia, capitals, courts with and without shadows, Bellefield doors, NW loggia).
- Google imagery, viewed only and never saved:
  - Google 3D top-down, and obliques from the south (heading 0) and from the NNE (heading 192).
  - Street View, Dec 2024, Fifth Ave frontal pano at the centre of the front (heading 168 and 192), zoomed.
  - Street View, Dec 2024, S Bellefield Ave at the sidewalk doors (heading 78), zoomed.
  - Street View, Nov 2024, S Dithridge St at mid-face (heading 258), zoomed.
  - User pano, Mar/Apr 2024, south alley (the same pano the facade pass used).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | `iou_lidar_tolerant` 0.9827, roof median 0.115, p95 0.99, bias −0.111, model max 40.9 vs DSM 41.81 (fan tops). Only `cells_model_only_beyond_1m` 14 misses a target. NOTES explains it as the platform sitting 2.0–2.5 m above the DEM, between the model (2.0 m) and lidar (2.5 m) coverage thresholds. I checked the sample cells: they are all on the NW platform corner and the Fifth Ave terrace, so the explanation holds. The worst roof cells are all gutter cells (model 31.3), where the 1 m max-surface DSM catches the parapet or the slope. |
| Massing | 4 | Google 3D agrees on the hollow trapezoid, the red entablature roof ring, the attic set back with its beige quarry-tile roof rising toward the courts, the spine with its grey penthouse and plant, the low connecting wings across both courts, the white duct loop over the N attic wing, and the 45° corner chamfers. Off: the ducts are solid boxes and there is no row of attic openings (defect 8). |
| Fifth Ave facade | 3 | Right: 16 columns, corner piers with a clear end bay, the entablature proportions, and the "MELLON INSTITUTE" inscription on the architrave over the centre. Wrong: the loggia back wall. The real wall is dark ashlar with a 3-bay bronze entrance screen and almost no windows; the model has a light wall with a 1.24 m window in every bay and a 1-bay entrance (defects 1, 2). Both flights of steps are too narrow (defect 3). |
| Bellefield facade | 4 | Matches the Dec 2024 pano: the tall rusticated podium, two grey steel doors and a recessed glazed door at the sidewalk, the dark sign panel, and glazing in the middle bays. The other bays' windows look wider than the narrow slits in the pano (defect 10). |
| Dithridge facade | 3 | Checked for the first time (NOTES said it was mirrored without a check). The low podium wall with coping and no doors matches. The back wall is dark ashlar, as on Fifth Ave. I counted 16 visible columns against the model's 17 (defect 9). |
| South (alley) facade | 4 | The user pano matches: 12 columns, the glazed middle bays plus one gridded bay on the W half, and 3 dock openings in the podium. The SE pad reads as the low annex at the right of the pano. |
| Roofs | 4 | The red-brown entablature roof, the gutter, parapet and quarry-tile slope of the attic, the red spine roof, and the grey penthouse with fans all match. The copper (green patina) crown on the cornice is missing, and it is visible all round in Google 3D (defect 6). |
| Materials & detail | 3 | The unfluted Ionic columns, octagonal volutes, astragal and abacus read well at street distance. But the loggia back wall shares `MAT_Limestone` with the columns, while the real wall is much darker than the columns in every pano except Bellefield (defect 2). |
| Ground contact | 4 | Every massing bottom is buried (−1.0). The Bellefield doors bottom out 8 cm above the DEM. The alley dock voids sit 0.67 m above the alley at the east bay, which matches the raised dock floor in the pano. Nothing floats. |
| Model quality | 4 | 31,952 tris (≤ 60k), SHADOW 864 / 3000, COLLIDER 15,091 / 16,000 (tight, see defect 11), glass naming ok, no zero-area or smooth faces. `M_Base_Loggia` has 56 open edges at z 12.78 and 24.2: the ring is uncapped, but those edges sit on `M_Base_Lo` and under `M_Base_Frieze`, so no hole shows. The only same-facing coplanar faces are the step cheeks (defect 5). The diagonal stripes on the slopes in the obliques are WORKBENCH shadow acne: they vanish with shadows off (`cu_courts_ns.png`). |
| Signs | 3 | `SIGN_1` "MELLON INSTITUTE" is in the right place (architrave over the centre bay, 2 cm proud of the frieze face at v 261.65), slightly short (defect 12). `SIGN_2` has guessed wording on a panel that is illegible in the pano, which breaks the lettering rule (defect 4). |

## Lidar metrics (from hero/verify.json, current .blend)

`roof_residual_median_abs` 0.115, `roof_residual_p95_abs` 0.99, `roof_bias_median` −0.111, `iou_lidar_tolerant` 0.9827,
`iou_lidar` 0.9282, `iou_osm` 0.7574 (the OSM ring has court holes and leaves out the platform), `cells_lidar_only_beyond_1m`
104 (Bellefield street trees, the NE corner tree, dock-zone clutter), `cells_model_only_beyond_1m` 14 (platform threshold
artifact), `gate_missed` [], `targets_missed` [model-only 14]. No waiver needed.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The Fifth Ave loggia wall has a window in every bay and a 1-bay entrance. The real wall is near-blank ashlar with a 3-bay entrance.**
- **Where:** `F_LoggiaWindows`, N side: glass panes 1.24 × 9.42 m (z 13.53–22.95) at v 258.31 in every intercolumniation
  from u −463.7 to −405.06, and the centre bronze screen / doors at u −435.73 … −433.03 (z 12.78–23.1). World centre
  of the front ≈ (−479.4, 159.7).
- **Evidence:** In the Dec 2024 frontal pano (heading 168, zoomed):
  - The three middle intercolumniations (between columns 7–8, 8–9 and 9–10 from the west) each hold a tall
    bronze-framed glazed screen. The middle one has the doors and lit lanterns.
  - Every other bay is solid dark ashlar, with only a narrow lit slit in the bays between columns 4–5 and 12–13.
  - The model render `st_n_front.png` shows 14 wide three-tier windows that are not there.
- **Fix:** In `facades.py` (N face only):
  - Drop the per-bay windows.
  - Add the bronze screen (same build as the centre, 12.78–23.1) to the bays at u UC ± 4.1, which are world
    (−483.45, 158.97) and (−475.44, 160.72). Keep the doors in the centre bay only.
  - Optionally add a 0.5 m-wide glazed slit in the bays at u UC ± 16.4.
  - The other faces keep their windows (see defect 10).

**2. The loggia back wall should be a darker stone than the columns.**
- **Where:** `M_Base_Loggia`, its four outward faces (N at v 258.3, 775 m²; W/E slanted, 801 m² each; S at v 181.45,
  573 m²), plus the window surrounds in `F_LoggiaWindows`. All are `MAT_Limestone` (0.80, 0.77, 0.70).
- **Evidence:**
  - Fifth Ave (Dec 2024), Dithridge (Nov 2024, sunlit) and the alley pano all show the wall behind the columns as
    dark brownish-grey ashlar, about half the value of the columns, with clearly visible courses.
  - Only the Bellefield pano reads lighter.
  - In the model renders the wall is the same pale limestone as the columns, so the colonnade loses its depth
    (`st_n_front.png`, `st_e_mid.png`).
- **Fix:**
  - Give those faces and the surrounds a new `MAT_LimestoneDark`, about (0.24, 0.21, 0.17) linear, roughness 0.85.
  - Keep the corner piers, columns, entablature and the loggia ceiling beams on `MAT_Limestone`.
  - This adds a 14th material. Pack regroups to ≤ 8 meshes, and other heroes ship 15–28 materials.

**3. Both Fifth Ave flights of steps are too narrow.**
- **Where:**
  - Upper flight `M_Steps_N_1..8`: u −445.38 … −423.38 (UC ± 11, 22 m), v 261.9 … 266.0.
  - Lower flight `F_GrandStair`: u −461.38 … −407.38 (UC ± 27, 54 m), v 270.95 … 274.2.
- **Evidence:** From the Dec 2024 frontal pano (camera at u ≈ −434.2, v ≈ 289.9; focal length checked against the
  4.1 m column pitch, which it reproduces at 4.2 m):
  - The upper flight runs from the 5th to the 12th column, about UC ± 14.3, so 28–29 m (7 intercolumniations).
  - The lower flight's ends lie at about UC − 32 and UC + 35, so about 66 m, and its east end keeps visible risers past
    the NE corner pier.
  - The lidar cannot see either flight (both are < 1.5 m above the bare earth), so the widths come from imagery only.
- **Fix:**
  - Widen the upper flight to u UC ± 14.3 (it then ends at the 5th / 12th column axes).
  - Widen `F_GrandStair` to about u UC − 32 … UC + 34, letting its lower risers sink into the rising grade at the east
    end as now.
  - Re-run verify (the roof and footprint should not move: the upper steps are under the entablature line and the
    lower flight is below the lidar threshold).

### LOW

**4. `SIGN_2` carries guessed wording.**
- **Where:** `SIGN_2` (`MAT_SignPanel`, 12 tris), x −510.62 … −510.09, y 111.13 … 112.56, z 8.92 … 9.32, beside the
  Bellefield doors. `text` = "Mellon Institute".
- **Evidence:**
  - NOTES says the wording "is assumed from the building name; the panel was not legible".
  - In the Dec 2024 pano, zoomed, it is a small dark panel with an unreadable white mark.
  - SKILL.md: "if the wording is not legible, give the panel a `(...)` note".
- **Fix:** Set `text` to `(Carnegie Mellon sign panel, wording not legible)`.

**5. The upper step boxes share their cheek planes (z-fighting risk).**
- **Where:** `M_Steps_N_1..8` all span exactly u −445.38 … −423.38 and all start at z 10.85. The audit found
  same-facing coplanar faces between every pair (side cheeks at u −445.38 and u −423.38, about 0.5–2 m² each, and
  their bottoms).
- **Evidence:**
  - `cu_step_cheek.png` happens to resolve cleanly in WORKBENCH.
  - In the WebGL runtime, eight overlapping coplanar cheek faces will flicker when seen from the platform.
- **Fix:** Build the flight as one object, a stepped side profile extruded along u, so each cheek is a single polygon.
  Alternatively, start each step box at the top of the one below it (z0 = previous riser top) instead of 10.85.

**6. The copper crown of the cornice is missing.**
- **Where:** The outer top edge of `M_Cornice` (z 28.42–29.03, outer 0.85 m), all round.
- **Evidence:** Both Google 3D obliques show a continuous green-patina line along the cornice crown on every face,
  between the limestone and the red roof.
- **Fix:** Add a 0.25 m wide × 0.15 m high strip on the cornice lip in the existing shared `MAT_CopperPatina`, in
  `_STONE_DETAIL`, with `cm_collide = 0`.

**7. The rooftop ducts are boxes.**
- **Where:** `M_Duct_*` (7 boxes from the roof up to 36.9–37.4).
- **Evidence:**
  - Google 3D shows a round white duct about 1.5–2 m in diameter on low supports, looping from the spine over the N
    attic wing.
  - The boxes are solid to the roof, so they read as walls from the obliques.
  - NOTES already lists this.
- **Fix:** Optional. Keep the boxes in `_MASSING` as the shadow and lidar source. Add 12-sided cylinders along the same
  runs in a detail collection, and hide the boxes from render (`hide_render`).

**8. There is no row of small openings in the attic faces.**
- **Where:** `M_Attic` outer faces (z 28.2–31.3), all four sides.
- **Evidence:** The Google 3D oblique from the NNE shows a regular row of small dark square openings along the N attic
  face. Confidence is moderate: they are small at that zoom.
- **Fix:** Verify on a closer Google 3D view. If confirmed, add about 0.8 × 0.8 m dark insets every 4.1 m (on the
  column rhythm) at z about 29.3, in `MAT_GlassDark`, with `cm_collide = 0`.

**9. Dithridge column count not confirmed (17 modelled).**
- **Where:** `F_Column_E01..E17`, spacing 4.0 m.
- **Evidence:**
  - In the Nov 2024 Dithridge pano I count 16 capitals between the corner piers, with even spacing and a clear end bay
    at each pier. The far (south) end is foreshortened, so one column could hide there.
  - If the E face really has 16, the PSC total of 62 needs W = 18, or the S/N counts are off. Bellefield was also only
    counted partially.
- **Fix:** Count both slanted faces from a single far pano each (Bellefield from the Heinz Chapel lawn, Dithridge from
  the SEI side). Adjust `COLS["E"]` / `COLS["W"]` and the pier widths only if a count differs.

**10. Window slits on the W, E and S faces are wider than in the panos.**
- **Where:** `F_LoggiaWindows`: ordinary bays 1.24 m wide (v 1.23 m on W/E), middle bays 1.98 m.
- **Evidence:** In the Bellefield and Dithridge panos the ordinary bays show at most a narrow slit, about 0.6–0.8 m
  wide, in dark ashlar. The middle glazed bays match.
- **Fix:** Narrow the ordinary-bay glass and surrounds to about 0.7 m. Keep the glazed middle bays.

**11. The collider is close to its budget.**
- **Where:** `COLLIDER_MELLON_INSTITUTE` 15,091 / 16,000. The 62 columns are most of it.
- **Evidence:** `hero/stats.json`.
- **Fix:** Keep every new detail from defects 1, 3, 6 and 8 out of the collider (`cm_collide = 0`, or in a `_DETAIL`
  collection), except the step geometry. Re-check stats after the fixes.

**12. `SIGN_1` is a little short.**
- **Where:** `SIGN_1`, x −484.65 … −475.65 (9.2 m), z 24.88 … 25.32.
- **Evidence:** In the frontal pano the inscription spans about 11 m of the architrave.
- **Fix:** Widen to about 11 m, centred on u = UC. For integration (not a lane file), the NOTES suggestion stands:
  `data/signs.json` style `font: roman, effect: carved`.

### Not defects / accepted

- The 14 model-only cells (platform threshold artifact) and the gutter worst cells are explained in NOTES and confirmed by
  the sample coordinates. No waiver is needed: the gate passes.
- The diagonal stripes on the attic slopes and the red roofs in the obliques are WORKBENCH shadow acne, not geometry
  (`cu_courts.png` vs `cu_courts_ns.png`).
- `M_Base_Loggia` is an uncapped ring (56 open edges at 12.78 / 24.2), but its open edges sit on `M_Base_Lo` and under
  `M_Base_Frieze`, so no hole is visible.
- `F_LoggiaBeams_*`, `F_AlleyDocks`, `F_GrandStair` and the detail objects have open backs against walls or the ground.
  None are visible.
- The loggia depth (3.9 m) and the column axis 1.35 m behind the cornice line look right in every pano.
- The south pads read as the low annex at the SE corner in the alley pano.
- The court walls (`MAT_TerraCotta`, ivory) are lighter than the buff they read as in Google 3D. That is fine at that
  distance.

## Fixes after review

Scripted in `src/massing.py` and `src/facades.py` (backups of the reviewed versions: `src/*_prereview.py.bak`); re-run
`facades.py` (it re-execs massing). Renders: `renders/fix/front.png`, `renders/fix/entrance.png`.

| Defect | Status |
|---|---|
| Fifth Ave loggia wall windows / 1-bay entrance (medium) | Fixed. N face: no per-bay windows; a three-bay bronze screen (12.78-23.1) in the bays between columns 7-8, 8-9, 9-10, doors in the centre bay only, bronze panels under the transom in the side bays; 0.5 m slits in the bays between columns 4-5 and 12-13 (u UC -+ 16.4). |
| Loggia back wall same pale limestone (medium) | Fixed. New `MAT_LimestoneDark` (0.24, 0.21, 0.17), roughness 0.85, on the recessed back-wall faces of `M_Base_Loggia` on all four sides and on every window / screen surround. Piers, chamfers, columns, entablature and beams stay `MAT_Limestone`. |
| Both Fifth Ave stair flights too narrow (medium) | Fixed. Upper flight `ST_HW` 11 -> 14.3 (u UC -+ 14.3, the 5th to the 12th column). `F_GrandStair` now u UC-32 .. UC+34; its lower risers sink into the rising grade at the east end. |
| SIGN_2 guessed wording (low) | Fixed: text is now `(Carnegie Mellon sign panel, wording not legible)`. |
| Upper step boxes share cheek planes (low) | Fixed. The upper flight is one stepped solid `M_Steps_N` (v-z profile extruded along u), replacing `M_Steps_N_1..8`; `F_GrandStair` is likewise one stepped solid. |
| Copper cornice crown missing (low) | Fixed. `F_CopperCrown` (`MAT_CopperPatina`, 0.25 x 0.15 m) on the outer top edge of the cornice, all round, `cm_collide = 0`. |
| Ordinary-bay windows too wide on W/E/S (low) | Fixed: 1.24 m -> 0.7 m glass; glazed middle bays unchanged. |
| SIGN_1 too narrow (low) | Fixed: 11 m centred on the axis. The `data/signs.json` style (font `roman`, effect `carved`) is a shared file: left for the integrate step (noted in the manifest). |
| Collider near budget (low) | Checked: every new part is `cm_collide = 0` except the steps; collider 15,089 / 16,000 (was 15,091), not collapsed. |
| Rooftop ducts are boxes (low, optional) | Not done: boxing them out of the massing would move the lidar fit and the shadow source; left as boxes. |
| Attic openings (low, moderate confidence) | Not done: needs a closer Google 3D confirmation first. |
| Dithridge column count 16 vs 17 (low) | Not changed: unresolved from the panos; 17 kept (PSC total 62). |

After the fixes: `hero.mjs verify` iou_lidar_tolerant 0.9827, roof median 0.115 m, p95 0.99 m, gate passes; the only
missed target is still the 14 model-only cells (platform threshold, explained above). Stats: 31,356 triangles, 15
materials, glass naming ok, SHADOW 836, COLLIDER 15,089. Pack: 777.3 kB, 8 meshes, 14 primitives, 31,332 tris, ok.
