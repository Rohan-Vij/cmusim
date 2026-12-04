# Carnegie Museum of Art, Scaife Galleries (`carnegie_museum_of_art`, OSM way/31899525): independent fidelity review

Reviewer pass 3, 2026-12-04. I did not build this model and I changed nothing in it. The .blend was never saved: every
check ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`, `os._exit`). All renders and
the Chrome session held a `render-lock.mjs` slot (`carnegie_museum_of_art`), released after each burst.
Plan numbers use the grid from NOTES.md (TH = 18.5°, u ENE along Forbes, v NNW, north = Forbes front):
`x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`. Model: `CARNEGIE_MUSEUM_OF_ART` in `blender/carnegie_museum_of_art.blend`
(32 mesh objects, 4,944 tris, 7 materials), built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run by me into scratch JSON (without the waiver, so the gate shows). Same
  numbers as the facade pass.
- A world-space audit of all 32 objects: bounds, materials, `cm_collide`, `text`, zero-area faces (none), smooth faces
  (none), non-manifold edges, lowest vertex against the bilinear DEM, and a coplanar scan (face centre within 3 mm of
  another object's face, |n·n′| > 0.999).
- A ground-contact scan: the bottom edge of every vertical face of `F_Facade_glazing` and `F_Facade_detail`, sampled at
  5 points, against the DEM 0.3 m outside the face.
- WORKBENCH renders: top-down (ortho 150 m), 8 obliques (headings 0–315°, 95 m out, 60 m up), 8 eye-level views (Forbes
  main block, Forbes wing, Forbes entrance bay, NE corner, east lot, SE corner, south lot, south gallery entrance) and
  4 close-ups (first sawtooth tooth, sawtooth from the NE, Forbes bay low, Sculpture Court).
- Google imagery, viewed only and never saved:
  - Google 3D oblique from the south (heading 0, tilt 55), zoomed on the south face and the copper gallery.
  - Street View Sep 2026 on Forbes Ave opposite the main block (heading 175), zoomed on the stone mass and the wing.
  - User pano Apr 2024 in the south lot (Daniel Klein), turned to the south face and zoomed on the panels.
  - User pano Apr 2024 in the east lot (heading 250).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median 0.08 m, p95 0.24, bias −0.07, 0 model-only cells, model max 19.02. The IoU gate is missed (`iou_lidar_tolerant` 0.8573). NOTES attributes all 1081 lidar-only cells to the abutting Institute (out of scope) and vegetation, and the verify sample cells I spot-checked all lie off the plan (court, Forbes trees, east lot). The waiver is justified. Two worst cells at the Forbes bay show a real misfit (defect 4). |
| Massing | 4 | Google 3D and the panos agree: the main block with 7 solar A-frame monitors, the L-shaped sawtooth wing on Forbes, the copper-gabled gallery at the SW, the Sculpture Court between them, the lower stone corner blocks at NE and SE (top ≈ 9.5, which matches the SE block in the south pano at ≈ 10.9 m above grade), and the glass joints. Off: the below-grade parts show past the sim terrain edge (defect 3). |
| Forbes facade | 4 | Matches the Sep 2026 Street View: a full-height glazed recess under a cantilevered stone mass (soffit 8.0; the pano reads ≈ 7.7), the lower stone block at the NE corner, the glass bay behind Serra's *Carnegie*, and the sawtooth teeth set back over a plain stone ground storey with dark windows in the step faces and sloped glazing at their feet. The doors at the west end of the recess are where people enter in the pano. Off: the panel pattern and colour (defects 1, 2). |
| South facade | 4 | The south pano shows 5 stone bays between deep reveals, a continuous dark ribbon in each bay just under the upper mass (I read z ≈ 5.3–7.8 from proportions, and the model has 5.5–7.8), one square window centred low in each bay, and the gallery cantilevered over a glazed ground storey. The model has all of this, 5 bays, in the right places. |
| East facade | 4 | Cantilevered stone mass over a dark glazed recess, matching the east-lot pano; corner blocks at both ends. One 12 cm gap under the glass (defect 6). |
| Roofs | 4 | 7 monitors with panel rows and RTUs match the Google 3D roof; the copper gable is a pale-green patina with standing seams; there is a 0.30 m parapet on every edge, the sawtooth included (I checked the parapet tops along the wing). |
| Materials & detail | 3 | `MAT_Larvikite` (0.33, 0.30, 0.27) renders as a light grey-beige, but the real cladding is a mid to dark warm brown in both the overcast and the sunlit imagery. The 1.6 × 1.2 m stack-bond joint grid of 3 cm dark strips reads as square tiles. The real panels are long, in running bond, with faint joints. |
| Ground contact | 4 | Inside the sim terrain no glass, door or massing bottom floats more than 6 cm, except one glass panel (12 cm). All doors meet the DEM. Beyond x = −340 there is no sim terrain, and the wing's buried "legs" show (defect 3). |
| Model quality | 4 | 4,944 tris (≤ 60k), 7 materials (≤ 8), SHADOW 456 / 3000, COLLIDER 3206 / 16000, glass naming ok. No zero-area or smooth faces. The coplanar hits are all back-to-back faces between abutting massing volumes, or box backs against walls, except one same-facing overlap that is hidden inside the opaque glass box `M_Bay_N` (M_WingBase / M_Slab at u −355.5, v −6.4, area 46 m²). |
| Signs | 4 | One `SIGN_1` with a `(...)` note for the illegible lettering on the gallery glass, which follows the lettering rule. The note panel itself still renders as a dark plate (defect 5). |

## Lidar metrics (re-run, no waiver)

`roof_residual_median_abs` 0.08, `roof_residual_p95_abs` 0.24, `roof_bias_median` −0.07, `iou_lidar_tolerant` 0.8573,
`iou_lidar` 0.8054, `iou_osm` 0.9013, `cells_model_only_beyond_1m` 0, `cells_lidar_only_beyond_1m` 1081,
`gate_missed` [iou], `targets_missed` [iou]. `dsm_max_in_footprint` 26.16 vs model max 19.02: the excess is the Institute
and court trees inside the OSM ring, as NOTES says. The export pass must re-run verify with the waiver from NOTES.md
("Waiver for the export pass", 1081 cells).

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The Larvikite reads too light and too grey.**
- **Where:** material `MAT_Larvikite`, base colour (0.33, 0.30, 0.27), set in `src/massing.py` (shared by every massing
  object and the parapet).
- **Evidence:**
  - Forbes Street View, Sep 2026, overcast: the stone mass is dark chocolate brown.
  - South pano, Apr 2024: the stone is mid brown, roughly sRGB 120/100/80.
  - In the model renders (st_south, st_forbes_main) the stone is a pale grey-beige, lighter than the concrete-grey of the
    roof membrane next to it in the obliques.
- **Fix:** set the base colour to about (0.16, 0.12, 0.085) linear (sRGB ≈ 0.44 / 0.38 / 0.32), keep the roughness at 0.8,
  and compare one EEVEE render against the south pano.

**2. The panel joint grid is the wrong pattern: dense stack bond instead of long panels in running bond.**
- **Where:** `F_Facade_detail` (`_JOINT_DETAIL`), built by `strip(...)` in `src/facades.py` with a single module of
  1.2 m courses from the roof down and 1.6 m verticals, as 3 cm `MAT_DarkBronze` strips. These are about 3,000 of the
  model's 4,944 tris.
- **Evidence:**
  - Forbes pano: the upper mass shows about 8 courses between the soffit (8.0) and the parapet (16.85), so ≈ 1.1 m. The
    vertical joints are staggered from course to course, with panels about twice the course height long.
  - South pano: the same running bond, 5–6 courses above the ribbon, with faint joints that are not dark lines.
  - The model's continuous straight verticals every 1.6 m make a square tile grid. At a distance in the sim, 3 cm dark
    lines at that pitch will shimmer.
  - NOTES open point 4 already suspected this.
- **Fix:**
  - Keep the 1.1–1.2 m courses. Space the verticals about 2.4 m apart and offset alternate courses by 1.2 m, so the
    vertical strips are one course tall instead of running from top to bottom.
  - Drop the vertical strips on faces that are below grade.
  - Make the joints less contrasty: either 2 cm strips, or a joint colour closer to the new stone, about 0.6× its value.
    The latter can be an eighth material (`MAT_StoneJoint`), since the model is at 7 of 8.
  - The tri count should fall by about 40 %.

**3. Below-grade parts are exposed past the sim terrain edge (x < −340): the wing has "legs" under its base.**
- **Where:**
  - `M_Slab`'s wing part (u −398.6 … −355.5) runs down to z −2.16 with the sawtooth plan. `M_WingBase` (u −398.6 … −355.5,
    v −7.4 … −4.45) is straight and its bottom is at 1.76.
  - Under the wing, the tooth corners stick out of the straight base between z −2.16 and 1.76. This is visible in renders
    obl_180, st_forbes_wing and cu_teeth_ne, at world x −376 … −340, y −133 … −117.
  - `M_Gallery_S` (bottom −2.12) and the wing's west end also hang over the void.
- **Evidence:**
  - `pipeline/config.py` gives AOI_MIN_X = −300, so the terrain plus its 40 m pad ends at x = −340. NOTES says the same.
  - The Carnegie Institute is not in the sim either, so the wing's west end, the gallery's west gable and the undersides
    are visible from Forbes Ave and the court.
- **Fix (model, export pass):**
  - In `massing.py`, start the sawtooth part of `M_Slab` at z 9.6, on top of `M_WingBase`, instead of at −2.16.
  - Set the `M_WingBase` bottom to the DEM minus 0.3 (≈ 2.2), so the wing reads as one straight plinth where there is no
    terrain.
  - Clip `M_Gallery_S` / `M_Gallery_S_Overhang` / `M_Slab` bottoms to the DEM minus 0.3 west of x −340 as well.
  - Roof, plan and verify are unchanged; the shadow and collider proxies only lose hidden volume.
- **Integration:** this is a world-edge limit and no lane can fix it. Flag it to the integrate step: extend the AOI or
  terrain pad west to x ≈ −410, or accept the edge. Choose manifest `viewpoints` east of x −340.

### LOW

**4. `M_Bay_N` (the Forbes glass bay) runs about 1 m too deep into the main block.**
- **Where:** `M_Bay_N`, u −355.5 … −352.0, v −14.5 … −4.1, sloped glass 9.5 → 13.1. The notch it fills in `M_Slab` has the
  same extent.
- **Evidence:** verify's worst cells (−332, −126) and (−331, −126), at u ≈ −354.8, v ≈ −14.2, have the model at 13.02–13.13
  and the lidar at 16.87–16.88, the main roof level.
- **Fix:** end the bay and the `M_Slab` notch at v −13.5. Its sloped roof then reaches about 12.75 at the inner end.

**5. The `SIGN_1` note panel renders as a dark plate on the gallery glass.**
- **Where:** `SIGN_1` (`MAT_DarkBronze`, 10 tris), x −327.66 … −325.95, y −189.03 … −188.43, z 2.20 … 2.75, uv ≈ (−368.9, −75.3),
  visible in st_south_gal as a 1.7 × 0.55 m bronze rectangle on the glazing.
- **Evidence:** a `(` note is never drawn, so nothing but the plate shows, and the real glass has no plate.
- **Fix:** give `SIGN_1` `MAT_Glass` and set it 3–5 mm proud of the pane so it disappears into the glazing, or shrink it
  to 0.3 × 0.1 m. Keep the note text.

**6. One glass panel on the east recess stops 12 cm above grade.**
- **Where:** `F_Facade_glazing`, `MAT_Glass`, bottom at z 0.11, world (−264.23, −149.74), uv (−298.1, −58.2). The DEM
  outside it is −0.01.
- **Fix:** in `curtain(...)` for the east recess, set the panel bottoms to `gz` − 0.15 per panel, as on the other runs.

**7. A same-facing coplanar overlap hidden inside `M_Bay_N`.**
- **Where:** `M_WingBase` east face and an `M_Slab` face, both at u −355.5, v −7.4 … −4.45, z 1.76 … 9.6 (46 m²).
- **Evidence:** it is invisible today because `MAT_Glass` is opaque. It would z-fight if the glass ever became
  transparent, or once defect 4 changes the bay.
- **Fix:** when doing defect 3, end `M_WingBase` at u −355.6.

### Not defects / accepted

- The IoU waiver is accepted. Every lidar-only cell sampled by verify lies off the plan (court trees, Forbes trees, east lot).
- The Forbes entrance at the west end of the recess (NOTES open point 1) matches the pedestrian flow in the Sep 2026 pano.
- The south gallery recess (3.0 m deep, soffit 6.3; NOTES open point 2) matches the south pano within about 0.9 m. That is fine.
- The court walls are plain stone (NOTES open point 3). They were not seen from any street, and Google 3D shows nothing contradicting this.
- The sloped bay roofs use `MAT_Glass`. They are small enough that they do not need `*Atrium*` naming.
- The dark lines on the ground in the renders are REF_terrain triangles, not the model.

## Fixes after review (export pass, 2026-12-04)

All scripted and re-runnable: `src/facades.py` re-execs `src/massing.py` and saves. The pre-fix scripts are
`src/massing_prereview.py.bak` / `src/facades_prereview.py.bak`, the pre-fix .blend `src/_pre_export.blend.bak`.

| # | Defect | Fix | Check |
|---|---|---|---|
| 1 | Larvikite too light / grey | `MAT_Larvikite` base colour (0.16, 0.12, 0.085) linear, roughness 0.8 | EEVEE `renders/export/south_eevee.png`: mid-dark warm brown, joints faint |
| 2 | Stack-bond joint grid | 1.2 m courses from the roof down; vertical joints every 2.4 m on a grid fixed along each wall plane, offset 1.2 m in alternate courses, each one course tall; joints 2 cm (was 3 cm); every strip piece below the ground (DEM 0.45 m outside the wall) is dropped. Kept `MAT_DarkBronze` for the joints instead of an 8th material: against the new stone it is about 0.75x the value, so the joints read faint | Joint tris rose to 7.7k (running bond needs one vertical per panel, not one per column); total 9,058 ≤ 60k |
| 3 | Below-grade "legs" past the terrain edge | The sawtooth is now its own block `M_Slab_Teeth` standing on `M_WingBase` at z 9.6; the slab's wing part ends at v −7.4 (the base's south line). `M_Slab`, `M_WingBase` and the copper gallery (now `M_Gallery_S` + `M_Gallery_S_N`, split at the ridge so each half has a planar copper slope) use `prism_dem`: west of x −340 their ring edges are split into ≤ 2.5 m pieces, with a 2 cm step at x −340, and the bottom there is the local DEM minimum − 0.3; east of it the deep flat base is kept. `M_Gallery_S_Overhang` is a cantilever (soffit 6.3 over the glazed recess) and was left as is | Audit: every massing vertex west of x −340 is 0.39–0.49 m below the DEM at its lowest; `renders/export/wing_nw.png` shows the wing as one straight plinth with no tooth corners below it. **Integration**: the sim terrain still ends at x −340; extend the AOI / terrain pad to about x −410 or accept the edge. Manifest viewpoints are all east of x −340 |
| 4 | `M_Bay_N` 1 m too deep | `BAY_N_IN` −14.5 → −13.5 (bay and slab notch); sloped glass top now 12.79 | Verify's former worst cells (−332, −126) / (−331, −126) are gone from the worst list |
| 5 | `SIGN_1` dark plate | `SIGN_1` is `MAT_Glass`, 3–6 mm proud of the pane, note text kept | Stats sign check ok |
| 6 | East glass panel 12 cm up | `curtain()` panel bottoms = lowest DEM at the panel ends/middle, 0.3–2 m outside, − 0.15 (all runs) | Audit: no glass panel bottom 4–50 cm above the DEM |
| 7 | Coplanar overlap at u −355.5 | Gone with fix 3: the slab's face at u −355.5 now spans v −13.5..−7.4 only, and `M_WingBase` (v −7.4..−4.45) and `M_Slab_Teeth` (z ≥ 9.6) only meet it edge to edge | |

Verify (with the NOTES.md waiver): roof median 0.08, p95 0.24, bias −0.07, `iou_lidar_tolerant` 0.8573, iou_osm 0.9013,
0 model-only cells, 1081 lidar-only cells, `gate_missed` [], ok. Stats: 9,058 tris, 34 objects, 7 materials, SHADOW 624 / 3000,
COLLIDER 2970 (no collapse), ok. Pack (`--glass-id`): 243.2 kB, 7 meshes / 7 primitives, 9,048 tris, ok.
