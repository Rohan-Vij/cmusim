# Craig Hall (`craig_hall`, OSM way/154387896): independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model and changed nothing in it. The .blend was never saved: every
check ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`, `os._exit`). Every render
batch and the Chrome session held a `render-lock.mjs` slot (`craig_hall`), released after each one.
Model: `CRAIG_HALL` in `blender/craig_hall.blend` (29 mesh objects, 5,988 tris, 20 materials), built by `src/massing.py` +
`src/facades.py`. Pitt building (HR / University Communications), not CMU: the manifest needs `cmu:false`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me. The numbers match NOTES exactly.
- An audit of all 29 objects:
  - world and (u, v) bounds, materials, `cm_collide`, `text`;
  - zero-area faces (none), massing closure (all 10 `M_*` closed with positive volume);
  - a cross-object coplanar same-facing scan (no hits);
  - object feet against the bilinear DEM, and DEM / DSM samples at every entrance.
- WORKBENCH renders in `renders/review/`, with render_view.py's settings and REF hidden except `REF_terrain`:
  - `top` and 8 obliques (`obl_000`…`obl_315`; the number is the camera's view heading);
  - 12 eye-level views: `st_E`, `st_steps`, `st_steps_side`, `st_NE`, `st_ramp`, `st_N`, `st_garage`, `st_NW`, `st_W`,
    `st_S`, `st_SW`, `st_under`;
  - backface-culled checks `bf_NE`, `bf_SW` and `bf_under` (no holes, so no flipped skins).
- Street View and Google Maps, viewed only and never saved or traced:
  - S Craig St, E face square on (Sep 2026, pano `B6uiMNLp1wo66XhBBuBy5g`), headings 275 and 265 pitched up 18 so the
    whole elevation is in frame;
  - the Craig / Henry corner (Sep 2026, `fLDdWgq9vNOkQ5aN8HYKsg`, heading 225);
  - Henry St, N face (Nov 2024, `bsnNcrM6up8RYOsW1ENk9g`, heading 165);
  - the Google Maps satellite top-down of the roof.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.02 m, p95 0.09, bias 0.01, 0 model-only cells, model max 34.00 against DSM 34.08, `iou_osm` 0.92. The IoU gate fails (`iou_lidar_tolerant` 0.8472), but every lidar-only sample cell is outside the roof edge. The samples fall on the trees over the south gap (around (−321..−302, 103..109)), the south neighbours and the S Craig St street trees. The roof edges match the lidar within 0.1 m on all four sides. The NOTES waiver is justified. |
| Massing | 5 | The 34.45 × 30.55 m slab, the 3.0 m undercroft on N and E, and all 8 roof boxes plus the stack match the lidar and the satellite top-down: the W plant with three fans at the SW, the W penthouse with its stack, and the light L-shaped middle penthouse. The soffit at 11.45 is EST, but Street View gives about 4.5–5 m from the sidewalk to the soffit, so it is consistent. |
| E face (S Craig St) | 3 | Right: 4 ribbons, red head and sill lines, about 23 panes, staggered light panels on a darker grey field, the dark vertical strip and inset corner bay at the NE, the brick plinth with its white picket railing, and the steps at the north end. Wrong: the **band proportions are inverted**. The ribbons are modelled taller than the panels; in Street View they are about 2/3 of the panel height (defect 1). |
| N face (Henry St) | 3 | The same inverted ribbon/panel proportion applies (defect 1). The columns, the lobby glazing behind the plinth and railing, the garage portal with its cheek walls and yellow header, and the service bay with guarded columns all read right. |
| W / S walls | 4 | Orange-red brick with small punched windows, louvres, the low dark ribbon window, a steel door, the blue generator with its flues on a pad, and the 0.6 m grey strip at the NW. The S wall was not seen (EST); the assumed openings are plausible. |
| Roofs | 4 | Metal coping, penthouse cap flashings, louvre banks, doors, fan shrouds and the brown walkway pads (also visible in the satellite top-down). M_Pent_W's top is bare, but the lidar shows equipment up to 30.2–31.5 on it (defect 4). |
| Entrances & street | 4 | Main lobby on S Craig St: 6 risers × 0.175 from the 6.85 sidewalk to the 7.90 landing (the DEM is 6.77–6.88, so the first riser is ≤ 0.26 m). The doors are at landing level and the handrails are `cm_collide = 0`. The 1:12 ramp starts at 7.06 on DEM 7.05 at the NE corner and reaches the 7.90 N landing. The N lobby doors, garage, service doors on Henry St, W lot door and S gap door are all present. Henry St Street View, though, shows a short **stair** with rails at the east end of the N landing, where the model has only the ramp (defect 2). The garage ramp dips below the DEM (defect 3). |
| Ground contact | 5 | Every skin and massing foot reaches or sinks below the DEM: `M_Base` 0.67–2.56 m down, `F_S_Wall` 1.4–3.3 m and `G_Ground` 0.36–2.3 m, on the sloping site. The only raised feet are rails and posts standing on the plinths and landings (0.15–1.03 m above DEM, as intended). |
| Model quality | 5 | 5,988 tris (≤ 60k), glass naming ok, SHADOW 120 / 3000, COLLIDER 4,228 / 16,000. No zero-area faces, no coplanar same-facing overlaps, and no holes with backface culling. The 20 materials are within the range of committed heroes (13–28). |
| Signs | 4 | `SIGN_1` (lobby) and `SIGN_2` (garage clearance bar) are both `(...)` notes, correctly, because the wording is not legible. No faked lettering. |

## Lidar metrics (re-run, no waiver)

| metric | value |
|---|---|
| `roof_residual_median_abs` | 0.02 |
| `roof_residual_p95_abs` | 0.09 |
| `roof_bias_median` | 0.01 |
| `iou_lidar_tolerant` | 0.8472 |
| `iou_lidar` | 0.7963 |
| `iou_osm` | 0.9216 |
| `cells_lidar_only_beyond_1m` | 207 |
| `cells_model_only_beyond_1m` | 0 |
| `gate_missed` / `targets_missed` | [iou] / [iou] |

Worst cells, converted to (u, v):
- (−307, 125) → about u −291.6, v 157.6: the small rooftop unit at 26.85 against DSM 26.75. It is detail and is not ray-hit
  as massing.
- (−327..−324, 119..125) → about u −311..−315, v 151..158: the top of `M_Pent_W` at 29.43 against DSM 29.7–30.15
  (defect 4).

**The waiver is justified.** Use the `--accept-iou` text from NOTES ("Lidar verify (massing)") unchanged.

## Prioritized defects

### HIGH

**1. Office-floor band proportions are inverted on the E and N faces: the ribbons are too tall and the panels too short.**
- **Where:** `src/facades.py` line 339, `RIB_H, PAN_H = 1.70, 1.50`. This drives `F_E_Field`, `F_E_Panels`, `F_N_Field`,
  `F_N_Panels`, `D_E_Ribbons`, `D_N_Ribbons`, and the 3 m S return (`F_S_Panels`, the ribbon part of `D_S_Detail`).
  Every face from z 11.85 to 25.85.
- **Evidence:** in the square-on S Craig St view (pano `B6uiMNLp1wo66XhBBuBy5g`, heading 265, pitch 18), glass rows and the
  panel bands between them were measured in the same pixel column, top to bottom:
  - ribbon 28 / panel 43 px;
  - ribbon 31 / panel 48 px;
  - ribbon 40 / panel 58 px.
  The ratio is a steady 0.65–0.70, and the Henry St view gives the same. The model's ratio is 1.13
  (`renders/review/st_E.png`, `st_N.png`), so from the street it reads as a glass-dominated curtain wall instead of
  precast bands with ribbon windows.
- **Fix:**
  - Keep the 3.2 m floor-to-floor and set `RIB_H, PAN_H = 1.30, 1.90`. That gives P0 11.85–13.75, R1 13.75–15.05,
    R2 16.95–18.25, R3 20.15–21.45 and R4 23.35–24.65, with the top panel 24.65–25.85 unchanged (1.20 m), so the roof and
    coping do not move.
  - Check that the NE corner-bay inset panels, the staggered joints and the red head/sill lines follow `ROWS_R` / `ROWS_P`
    rather than hard-coded z values.
  - Check that the S return and the W-face 0.6 m grey strip still line up.
  - Re-render `st_E` and `st_N` against Street View.

### MEDIUM

**2. NE corner, Henry St side: Street View shows a short stair, but the model has only the ramp.**
- **Where:**
  - The N landing's east end and the ramp: v 173.15–174.6, u −282.4 to −292.4, z 7.06 → 7.90.
  - `G_Ground` ramp and stepped curb, `D_Rails`.
- **Evidence:**
  - Henry St (Nov 2024, `bsnNcrM6up8RYOsW1ENk9g`, heading 165) shows light treads with a handrail on each side. They go
    down eastward from the landing to the Henry sidewalk, just west of the corner column, with sloped rails beyond.
  - The Craig/Henry corner view (`fLDdWgq9vNOkQ5aN8HYKsg`, heading 225) shows the same pair of rail runs.
  - The two views are consistent with a short stair plus a switchback ramp, as NOTES' first reading put it. The model has a
    single straight 1:12 ramp.
- **Fix:**
  - Re-check these two panos.
  - Most likely reading: add a 4–5 riser flight (risers ≤ 0.175) from the Henry sidewalk (DEM about 7.05–7.2 at u −283..−286,
    v 175.5) up to the N landing at the east end, with pipe rails (`cm_collide = 0`), and keep the ramp as a switchback
    behind it.
  - If the geometry can't be resolved, leave it as it is: it is walkable either way. Record the uncertainty in NOTES.

### LOW

**3. The garage ramp goes below the DEM, so the sim terrain will cover it.**
- **Where:** `G_Ground` ramp, u −303.2..−309.4, v 171.75..174.75. It runs from 7.80 at the sidewalk down to 7.45 at the
  portal, but the DEM under the overhang is 7.78–7.83, interpolated because the lidar can't see there.
- **Effect:** the last ~2 m before the portal sit up to 0.35 m under the terrain mesh, so the "ramp down" reads as a dark
  wall at grade (`st_garage.png`).
- **Fix:** either keep the ramp surface at or above the DEM and suggest the descent only through the portal (a darker,
  taller opening, from 7.80 up to the header at about 10.1), or note it in the manifest for a landscape terrain cut. Do
  not lower the collider below the terrain.

**4. `M_Pent_W` top is bare; the lidar shows rooftop equipment on it.**
- **Where:** `M_Pent_W` top at 29.43, u −316.1..−307.3, v 151.9..160.1. The worst verify cells are around u −311..−315,
  v 151..158, with DSM 29.7–30.15. NOTES itself records "equipment on top to 30.5–31.5".
- **Fix:** optional, since the residual targets are already met. Add 1–2 detail boxes (`cm_collide = 0`, `MAT_MetalPanel`)
  about 2 × 2 m, top about 30.2, centred near u −313, v 155.5. Re-run verify and watch p95.

**5. Ribbon glass tone (nit).**
- **Where:** `MAT_Glass` on `F_E_Field` / `F_N_Field`.
- **Evidence:** in Street View the ribbons are light, sky-reflecting, slightly blue glass. The 2nd-floor ribbon in the NE
  corner bay on the E face is noticeably darker (tinted or interior). The model's glass is uniformly dark.
- **Fix:** optional. Lighten or blue-tint `MAT_Glass` slightly. Night glazing picks by name, so keep `Glass` in the name.
  Optionally use `MAT_GlassDark` for the R1 corner-bay segment on the E face (v about 168.7..174.75).

**6. Small single-use materials (nit).**
- **Where:** `MAT_GeneratorBlue`, `MAT_RoofPad`, `MAT_SignPanel` and `MAT_SafetyYellow` each carry only a few dozen tris.
- **Fix:** optional. 20 materials are within the committed range, but if the packer's draw count matters, `MAT_RoofPad`
  could reuse `MAT_MetalPanelDark`. Keep `MAT_SafetyYellow` and `MAT_GeneratorBlue`: they are true colours seen in Street
  View.

## Not defects (checked)

- **Entrance levels:** the lobby landing is at 7.90, about 1.05 m above the S Craig St sidewalk, matching the "about 1 m"
  in Street View.
- **Steps:** the top step meets the landing exactly (6 × 0.175 from 6.85), there is no lip at the door, and the first riser
  is ≤ 0.26 m where the sidewalk dips to 6.77.
- **Collider:** railings, handrails and ribbon detail are `cm_collide = 0`. The plinths, steps, ramp, landings, columns and
  lobby glass collide, so a walk from the Craig St sidewalk climbs the flight and stops at the doors.
- **Generator:** it sits at the SW corner, outside the WALL line (u −319..−315.4, v 141.2..143.0). Its lidar cells
  (2.6–3.8 m) support it, and it stays 3.6 m clear of UTDC's east wall (u −322.7).
- **NE corner bay:** the dark vertical strip at v 167.6–168.7 (E) and u −287.7..−288.8 (N), with inset panels, matches
  Street View.
- **Pane count:** about 23 panes per ribbon on the E face, as in Street View.
- **Roof layout:** the walkway pads, three-fan plant and penthouse layout match the satellite top-down.
- **Neighbours:** no overlap with UTDC (way/29094259) or the south neighbours (way/543159675, way/543159677).
- **Hiding:** the hero is the only building on way/154387896, so no `--hide` is needed.

## Fixes after review (pass 4, export)

All fixes are in `src/facades.py` (re-runnable; pre-fix copy in `src/facades_preexport.py.bak`). Check renders in
`renders/export/` (st_E, st_N, st_stair, st_stair2, st_garage, roof_W).

1. **Band proportions (high): fixed.** `RIB_H, PAN_H = 1.30, 1.90`. Levels are now P0 11.85-13.75, R1 13.75-15.05,
   R2 16.95-18.25, R3 20.15-21.45, R4 23.35-24.65, top panel 24.65-25.85, coping unchanged. The corner-bay insets,
   staggered joints and red lines follow ROWS_R / ROWS_P. In st_E the E face now reads as precast bands with narrower
   ribbons, as in Street View.
2. **Henry St stair (medium): fixed.** The two panos were re-checked in Chrome (render lock held, nothing saved),
   plus bsnNcrM6up8RYOsW1ENk9g at heading 130. They show a ~4 m wide flight of 5 light treads that descends north
   from the landing to the Henry sidewalk just W of the corner column. It has a pipe rail on each side and one down
   the middle, and the grey-brick plinth with the picket railing starts at its W edge. There is **no ramp** at the
   corner: the "sloped rails beyond" are the handrails of the main S Craig St flight. So the 1:12 ramp, its stepped
   curb and its rails are gone. They are replaced by a 5-riser stair (0.156 m risers, 0.30 m treads) at
   u -286.4..-282.4, from the sidewalk (7.12) at v 174.8 up to the landing (7.90) at v 173.6, plus 3 white pipe
   handrails (`cm_collide = 0`). The N landing now runs W of the stair to u -300 behind the plinth (u -286.4..-300).
   Its W end is only ~0.15 m above the Henry sidewalk (DEM 7.75), which is the easy approach.
3. **Garage ramp below DEM (low): fixed.** The ramp is now a 4 x 4 grid whose vertices sit 3 cm above the highest
   DEM cell round them (7.78-8.18; the DEM rises W). The portal sill is 7.82, the head is raised to 10.15, and the
   interior is darker (`MAT_SignPanel`). The clearance bar and SIGN_2 moved up with it. The collider never goes below
   the terrain.
4. **M_Pent_W equipment (low): fixed.** There are 2 detail boxes (`cm_collide = 0`, MAT_MetalPanel with dark tops),
   placed from the lidar points. One is a narrow unit u -315.0..-313.9, v 154.6..158.2, top 31.00. The other is a fan
   box u -312.0..-310.7, v 155.5..156.7, top 30.35. Verify is unchanged: median 0.02, p95 0.09.
5. **Glass tone (nit): fixed.** MAT_Glass is lightened to a blue-grey (0.20, 0.27, 0.34). The E-face R1 corner-bay
   segment uses MAT_GlassDark.
6. **Single-use materials (nit): fixed.** The walkway pads reuse MAT_MetalPanelDark, so MAT_RoofPad is gone
   (19 materials). Safety yellow and generator blue are kept.

Re-verify (`hero.mjs verify --accept-iou ...`): `iou_lidar_tolerant` 0.8472 (waived, same reason as before),
roof median 0.02, p95 0.09, 0 model-only cells, model max 34.00 against DSM 34.08. Stats: 6,330 tris,
SHADOW 120/3000, COLLIDER 4,596/16,000 (no collapse), glass naming ok. Pack: 218.7 kB, 8 meshes,
19 primitives, 6,306 tris, ok.
