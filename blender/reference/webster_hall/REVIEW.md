# Webster Hall (`webster_hall`, OSM way/44157445): independent fidelity review

Reviewer pass 3, 2026-12-06. I did not build this model and I changed nothing in it. The .blend was never saved: every
check ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`, `os._exit`). The renders and
the Chrome session each held a `render-lock.mjs` slot (`webster_hall`), released after each burst.
Model: `WEBSTER_HALL` in `blender/webster_hall.blend` (127 mesh objects, 40,826 tris, 13 materials), built by
`src/massing.py` + `src/facades.py`. Not CMU (`cmu:false`). The Webster Hall Parking Garage (way/103686985) is out of scope.

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run by me into scratch JSON (no waiver, so the gate shows). Same numbers as
  the facade pass.
- A residual map of the whole model against the DSM (1 m cells, coded by sign and size), a flat-cell residual list by
  object, and lidar point grids (`src/grid.py`) in world axes and in the west-wing frame (18.9°) over the court and the
  bar / east-wing junction.
- A world-space audit of all 127 objects: bounds, materials, `cm_collide`, `text`, zero-area faces (none), smooth faces
  (none), massing closure and signed volume (all 25 massing objects closed, all positive = outward normals), a coplanar
  scan (face centre within 3 mm of another object's face, |n·n′| > 0.999), and door / post / skin bottoms against the
  bilinear DEM.
- WORKBENCH renders in `renders/review/` (same camera and shading as `render_view.py`, one Blender session):
  - top-down and 8 obliques (`top`, `obl_000`…`obl_315`; the heading is the camera's view direction);
  - 7 eye-level views (`st_fifth_front`, `st_fifth_ent`, `st_corner_se`, `st_dithridge`, `st_dithridge_n`,
    `st_fifth_west`, `st_west_alley`), one aerial from the north (`air_n`) and 2 close-ups (`cu_attic`, `cu_cornice_se`).
- Google imagery, viewed only and never saved:
  - Google 3D obliques from the SSW (heading 10), SE (315), E (280), N (190) and W (100).
  - Street View Dec 2024 on Fifth Ave in front of the entrance (heading 20) and east of it (heading 290); Dec 2024 on
    Fifth Ave west of the building (heading 30); Nov 2024 on N Dithridge St (heading 215).
  - User pano Apr 2024 (Daniel Klein) frontal on Fifth Ave (heading 355) and at the Fifth / Dithridge corner (heading 325).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median 0.03 m, p95 0.366, bias −0.02; model max 59.45 against DSM max 58.82 in the OSM ring (the flues stand outside it). The IoU gate is missed (`iou_lidar_tolerant` 0.9358) and NOTES' attribution holds: the garage and Bellefield Towers inside the 6 m band, and 16 model-only cells under the glazed Fifth Ave marquee. Two local misfits are real: the court roofs (defect 4, verify's 3 worst cells at +4.2..+4.5 m) and the bar / east-wing junction (defect 5, −2.2..−2.6 m). |
| Massing | 4 | Everything Google 3D shows is there: the U, the bar with its 3-storey attic, the 2-storey east-wing attic ending 25 m up Dithridge, the wing's attic-less north end, the court tower and its flues, the court block with the hipped skylight, the rear block, the red stack and the rounded Fifth / Dithridge corner. Off: the court roof extents (defect 4) and the junction height (defect 5). |
| Fifth Ave front | 3 | 18 stacks, 2-storey rusticated base, piers, the 9th-floor arcade, modillions and the copper cornice all match the Apr 2024 frontal pano. Wrong: the entrance arch sits on a window stack, but in reality it sits on a pier and spans two stacks (defect 1); the west-end ground floor has standard windows where reality has wide openings (defect 3); the marquee's grey slab is missing (defect 7). |
| N Dithridge St | 4 | The red marquee with APARTMENTS / WEBSTER HALL / OFFICES on 5 slim posts, the tall ground-floor windows with eared surrounds, the deep ledge, the arcade and the cornice all match the Nov 2024 Street View. The attic step at the junction is off (defect 5). |
| Rounded corner | 5 | The Apr 2024 corner pano shows a **blank** curved corner from the base to the cornice, with the cornice and the arcade wrapping it. So NOTES' open point ("Street View shows a stack of windows on the curve") is wrong and the model is right. The carved WEBSTER HALL on the base is `SIGN_5`. |
| West face, annex, rear, court | 3 | The court faces, the tower and the stack match Google 3D. The west annex at the alley mouth is limestone in the model, but it is a brown-brick glazed entrance in reality (defect 2). The rear block's north face has 4 window rows that the garage deck hides (defect 8). The west wall's street order is assumed (defect 9). |
| Attic | 3 | The height, the setbacks and the top cornice are right. The street-face windows are evenly spaced, so the "pairs" do not read, and there are no piers between bays (defect 6). |
| Materials & detail | 4 | Shared names and values (`MAT_BuffBrick`, `MAT_Limestone`, `MAT_CopperRoof`, `MAT_GlassDark`, `MAT_DarkBronze`, ...). Detail is dense and well placed. There are 13 materials, so pack must merge opaque materials into one mesh (defect 11). |
| Ground contact | 5 | Every skin starts below grade (Fifth 9.34, Dithridge 9.99 against DEM 10.28+). Doors are at DEM + 0.01..0.08, and the 7 marquee posts stand at DEM ±0.01. |
| Model quality | 5 | 40,826 tris (≤ 60k), SHADOW 640 / 3000, COLLIDER 15,346 / 16,000, glass naming ok. No zero-area or smooth faces, and the massing is closed with outward normals. Only two same-facing coplanar overlaps: the 1.9 m² cornice end caps inside each other at the SW corner (same material, hidden), and 0.6 m² at the corner soffit (defect 10). |
| Signs | 5 | `SIGN_1` "WEBSTER\n^HALL" on the Fifth Ave marquee is right for Dec 2024: the Apr 2024 pano shows an older black fascia with a carriage logo, and the Dec 2024 Street View shows the red one. `SIGN_2..4` APARTMENTS / WEBSTER HALL / OFFICES on Dithridge and `SIGN_5` WEBSTER HALL carved at the corner. All are 12-tri plain panels with the real wording. |

## Lidar metrics (re-run, no waiver)

`roof_residual_median_abs` 0.03, `roof_residual_p95_abs` 0.366, `roof_bias_median` −0.02, `iou_lidar_tolerant` 0.9358,
`iou_lidar` 0.8566, `iou_osm` 0.8815, `cells_lidar_only_beyond_1m` 264, `cells_model_only_beyond_1m` 16,
`gate_missed` [iou], `targets_missed` [iou, model-only cells]. Worst cells (world x, y, model z, lidar z):
- (−481, 239) 20.44 / 15.93, (−484, 248) 20.44 / 15.95, (−486, 224) 20.44 / 16.23, (−488, 224) 18.45 / 16.21 and
  (−487, 224) 18.05 / 16.21: the court strip and the skylight run over low court roof (defect 4).
- (−461, 225) 46.8 / 49.44, (−459, 226) 46.8 / 48.99 and (−457, 225) 48.7 / 50.05: the bar / east-wing junction (defect 5).
- (−501..−499, 244..248) 18.3–19.6 against 19.1–20.4: the skylight's north hip is too long (defect 4).
- (−506..−503, 220) 50.15 / 49.3: parapet-edge cells on the bar's court side, a DSM half-cell effect, accepted.

**The waiver is justified.** The 16 model-only cells are all the west half of `M_CanopyS` (x −483..−480, y 204–207).
The Dec 2024 oblique from the east shows a deep red box running out toward the curb, so the 7.3 m depth from the lidar
front edge is plausible and the cells are a lidar shadow. The lidar-only cells are the garage deck (221) and Bellefield
Towers (41), plus 2 flat cells. The suggested waiver string in NOTES ("Facades" → Result) can go into the manifest as
written. Re-count the cells after defects 4 and 5; neither changes the IoU materially.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The Fifth Ave entrance sits on a window stack. In reality it sits on a pier between two stacks, and the arch spans both.**
- **Where:**
  - `src/facades.py` → `street_face`: for side "S", `cols = columns(W, s_ent, margin=1.0)` puts a stack **on** the
    entrance axis `U_ENT = −458.3` (bar frame).
  - With `BAY = 3.20` that gives 8 stacks west of the axis, 1 on it and 9 east (18 in all).
  - The 2nd storey skips only the axis stack, so it shows 8 windows west of the arch and 9 east.
  - The arch is `ENT_HW = 2.05` (4.1 m opening, about 4.9 m over the archivolt). The world axis is about (−480.1, 210.3).
- **Evidence:**
  - Apr 2024 frontal pano (Fifth Ave, heading 355), zoomed. The shaft has 18 window columns: 8 west of the arch, 2
    directly over it, and 8 east of it. The 2nd storey has 8 windows each side of the arch.
  - So the facade is symmetric about a pier on the axis, with 9 stacks per side. The arch is about as wide as the two
    stacks above it: its outer edges line up with the outer jambs of those two windows.
  - Dec 2024 Street View in front of the entrance (heading 20) shows the same: two window stacks rise over the fanlight,
    one on each side of its centre.
- **Fix:**
  - Anchor the S grid on `s_ent ± BAY/2`, so there is a pier on the axis and 9 stacks per side.
  - With the axis 27.04 m from the SW wall corner, 9 stacks west only fit if `BAY` is about 3.05–3.10 (the west end
    margin is then about 1.1 m).
    - Check the east end against the corner pano: the last stack is followed by a blank band and then the curve.
    - If the band comes out much wider than one bay, re-measure `U_ENT` (the lidar marquee centre is −458.7) rather than
      stretching `BAY`.
  - Widen the arch to span the two central stacks (`ENT_HW` ≈ 2.6, crown still under the 18.7 belt, so `ENT_SPRING`
    ≈ 15.4) and skip both central stacks in the 2nd storey.
  - Keep the five white fanlight mullions centred on the axis.

**2. The west annex is modelled as a limestone block, but it is a brown-brick entrance vestibule with glass doors.**
- **Where:** `M_WestAnnex` (`MAT_Limestone`, roof 15.45, 9.3 × 4.5 m at the Fifth Ave end of the west alley, about
  (−519, 214)), `F_WestAnnex_S2` / `_W1` / `_N0` with a single dark door, and `F_WestAnnex_S2_d`. It is visible in
  `renders/review/st_fifth_west.png`.
- **Evidence:**
  - Dec 2024 Street View on Fifth Ave west of the building (heading 30) shows the low block in the alley mouth as a
    maroon / brown brick vestibule, level with Webster Hall's base ledge.
  - It has a glazed double-door entrance with a stone step flight in front. Its address is 4401 Fifth Ave (the
    Bellefield Towers / Community of Reconciliation entrance).
  - In front of it at the sidewalk stands a lower tan block with a dark tiled pier.
  - Webster Hall's rusticated base stops at its own west corner.
- **Fix:**
  - Give `M_WestAnnex` a brown brick (reuse `MAT_BrickRed` (0.45, 0.20, 0.15), which is close, so no new material is
    needed).
  - Put a glazed double door (`MAT_GlassShopfront` with `MAT_DarkBronze` frames) and 3–4 steps on its south face.
  - Note in NOTES that it belongs to the neighbour and is kept here only to fill the gap.
  - If the integrator prefers, drop it and let the Bellefield Towers procedural parts cover the gap. Do not leave it as
    Webster Hall limestone.

**3. The west end of the Fifth Ave ground floor has wide openings in reality, but the model has the standard tall windows.**
- **Where:** `F_Shaft_S0`, ground storey (`ROW_G` 10.85–13.95) of the westmost 2–3 stacks, bar frame u ≈ −485..−477
  (world about (−505..−497, 208–209)). The model has two tall windows with surrounds and lanterns there, the pale pair
  in `renders/review/st_fifth_west.png`.
- **Evidence:**
  - Apr 2024 frontal pano: the westmost ground-floor bay is a wide dark opening, about 1.5 bays wide.
  - Dec 2024 Street View from the west (heading 30): a dark opening at the west corner, then a 2-bay plate-glass shop
    window, then the standard tall windows.
  - The model already does this at the east end (the two-stack `GLASS_SHOP` shop window).
- **Fix:** use a `shop`-style opening there too: the westmost stack as a dark opening down to the sidewalk, plus a 2-stack
  shopfront in `GLASS_SHOP` with bronze mullions, in a stone surround. Drop the lanterns between those stacks. Take the
  exact widths from the Dec 2024 pano.

### LOW

**4. The court roofs are too large: the strip is 2 m too wide, both volumes run up to the bar face, and the skylight's north hip is too long.**
- **Where:** `M_CourtStrip` (20.44), `M_Skylight` (eave 17.6, ridge 20.35) and `M_RearLink`. In the west-wing frame
  (u = x cos 18.9° + y sin 18.9°, v = −x sin 18.9° + y cos 18.9°; `W_IN` is u −402.6):
  - the model strip spans u −387.1..−377.6 (`SKY_E` = `W_IN` −15.5 to `STRIP_E` = `W_IN` −25.0);
  - the skylight ridge runs v ≈ 377..391.
- **Evidence:** `grid.py 18.9 −405 −364 360 406 1 15 1`.
  - **Strip:** the 20–21 m level occupies u −386..−380 (cols 19–25), with flat court roof (15–16) from u −379 to the
    east wing.
  - **Skylight:** its ridge (20–21) runs v 376..394. Then it falls 19 → 18 → 17 by v 398, with the link (23–24) from
    v 399. So the north hip run is about 3.5 m, not 6.4.
  - **Bar face:** between the bar face and the skylight / strip around world (−489..−485, 222–225) the roof is 16.2.
  - The step map shows a 2-cell `#` (model > lidar + 2 m) column along both strip edges from y 223 to 249.
  - Verify's worst cells (−481, 239), (−484, 248) and (−486, 224) are model 20.44 against lidar 15.9–16.2.
- **Fix:**
  - Set `STRIP_E = shift(W_IN, −22.8)` (about 6.5 m wide).
  - Start the strip, and the east 3 m of the skylight's south end, about 2.5 m north of `N_BAR` (a court-level gutter
    at 15.93).
  - Give `hip()` a separate north run so the ridge ends about 3.5 m from `SKY_N`, or move `SKY_N` 1 m north
    (`along(W_IN, 23)`) and shorten the north hip.
  - Re-run verify. The roof residual p95 should drop.

**5. The bar / east-wing junction is 0.7–2.6 m too low, and the bar attic's full height stops about 1.5–2 m short up the wing.**
- **Where:** `M_Junction` (top 48.70, from `N_BAR_IN` to `JCT_N` = 1 m up the wing) and `M_ParapetE` (46.8) at world
  (−464..−456, 224–228).
- **Evidence:**
  - `grid.py 0 −475 −440 215 240 1 35 1`: the 49–50 level ('e'/'f') runs north of the bar's court face to y ≈ 225 at
    x −464 and to y ≈ 228 at x −458..−456. The east-wing attic (46) starts only after that.
  - Verify cells (−461, 225) 46.8 / 49.44, (−459, 226) 46.8 / 48.99 and (−457, 225) 48.7 / 50.05.
  - From Dithridge the step between the 3-storey and the 2-storey attic is at this point.
- **Fix:**
  - Move `JCT_N` to `along(E_ATT_WING, 2.5)`.
  - Raise `M_Junction` to `Z_BAR` (49.38) and continue `M_ParapetBar`'s 50.15 coping round it, as a step-out of the bar
    attic rather than a separate lower block.
  - Start `M_AtticE` / `M_ParapetE` there.
  - The facade pass's E-face attic rows then need one more 3rd-storey row over the junction.

**6. The attic windows do not read as pairs, and the attic has no piers.**
- **Where:** `F_AtticBar_S0`, `F_AtticBar_E9`, `F_AtticE_E3` and `F_AtticW_W3` (street faces, `ROWS_ATT`). The street
  faces carry 0.92 m windows evenly spaced about 1.6 m apart (`renders/review/cu_attic.png`) on a plain wall.
- **Evidence:** in the Google 3D oblique of the Fifth Ave front (heading 10), the attic's three rows read as close pairs
  of windows separated by wider solid strips that continue the shaft's pier rhythm, under the light top cornice. The
  model's even spacing reads as one long single-window row.
- **Fix:**
  - Per 3.2 m bay (or the new `BAY` from defect 1), centre two 0.92 m windows with a 0.35–0.4 m mullion gap between them.
  - Add shallow brick pilasters (0.5 m wide, 0.08 m proud) on the bay lines from the attic floor (39.95) to the top
    cornice, on the three street faces.
  - Confirm the grouping on a Street View zoom before building it.

**7. The Fifth Ave marquee lacks the thin grey canopy slab, and its two front posts are not seen in Street View.**
- **Where:**
  - `M_CanopyS`: u −461.6..−455.8, out to v 247.1, z 12.25–12.68, red sides, glass top.
  - Two `F_Canopy_detail` posts at (−477.6, 202.7) and (−482.8, 202.2).
  - `SIGN_1` on the front.
- **Evidence:**
  - Dec 2024 Street View (heading 20) shows a slim grey flat canopy about 1.5× the width of the red box, wall-hung on
    tie rods, with the red box ("WEBSTER HALL") hanging under its front.
  - No posts are visible at the red box's front corners in that view or in the oblique from the east (heading 290). Only
    a street pole stands near it.
- **Fix:**
  - Add a 0.15 m grey slab (`MAT_MetalPanel`) about 8.5 m wide over `M_CanopyS` at about 12.68–12.83, with 2–3 thin
    tie rods to the wall above the transom.
  - Remove the two posts unless a closer pano shows them.
  - Keep the depth and `SIGN_1`.

**8. The rear block's north face has 4 window rows down to grade, but the garage deck hides the lower ones.**
- **Where:** `F_Rear_N5` (1,192 tris) and `F_Rear_N5_d` (560 tris), `ROWS_REAR` 12.1 / 15.5 / 18.9 / 22.2 on the `R_NW`
  face, about (−505..−483, 266–275). It is visible in `renders/review/air_n.png` and `obl_180.png`.
- **Evidence:** the garage deck abuts the north lot line at 18–23 m (NOTES, 221 lidar-only cells). The Google 3D view
  from the north (heading 190) shows only the top storey's window row of the rear block above the deck.
- **Fix:** keep only the 22.2 row on `F_Rear_N5` and make the face below it plain brick. This also saves about 1,000 tris
  that the collider no longer has to carry (it is at 15,346 / 16,000).

**9. The west wall's street order (piers, arcade, 2-storey rustication) is assumed, not observed.**
- **Where:** `F_Shaft_W15` (3,600 tris) and `F_Shaft_W15_d` (1,488 tris), along `W_WALL`.
- **Evidence:** in the Dec 2024 view from Fifth Ave west (heading 30), the visible south part of the west face shows
  regular windows on plain buff brick. The base band wraps the corner, and no piers are visible at that range. The
  9th-floor arcade on that face could not be seen.
- **Fix:** before export, look at the west face from Bellefield Ave or a higher pano. If it is plain, keep the base and
  the cornice and drop the piers and the arch rings. That also frees collider and triangle budget.

**10. Coplanar overlap at the Fifth / Dithridge corner soffit.**
- **Where:** the bottoms of `F_Shaft_S7` / `F_Shaft_S8` (rounded-corner skin, `MAT_Limestone`) at z 14.85 coincide with
  the `M_CanopyE` soffit (`MAT_SoffitDark`) at about (−446.9, 215.2): 0.6 m², different materials, so it will flicker.
- **Fix:** start `M_CanopyE` at the end of the curve (`SE_S` 0.6 m further north) or drop its soffit 1 cm.
- The `M_CorniceSE` / `M_CorniceW` end caps that coincide at the SW cornice corner (1.9 m², both copper, internal) can stay.

**11. 13 materials.**
- **Where:** pack will regroup to 8 meshes (the 7 largest opaque, the rest merged, all glass in one), but that is still 13
  primitives, i.e. draws.
- **Fix (optional):** fold `MAT_SoffitDark` into `MAT_DarkBronze` (0.12, 0.10, 0.08, already near it) and use
  `MAT_GlassDark` for the court skylight instead of `MAT_SkylightGlass`. That gives 11 materials. Many existing heroes
  are at 11–17, so this is not blocking.

### Not defects / accepted

- The IoU gate miss with the waiver from NOTES (garage, Bellefield Towers, the marquee's lidar shadow).
- The blank rounded corner (NOTES open point 1): correct as modelled.
- The marquee depth of 7.3 m (NOTES open point 2): plausible from the Dec 2024 oblique; keep it. (Corrected to 4.0 m in
  Dec 2026: NOTES "Canopy depth, Dec 2026".)
- The 0.6 m cornice projection, assumed on Fifth Ave and the west wall: the Fifth Ave arcade and modillions line up
  with Street View, and the lidar cornice line fits.
- The Apr 2024 pano's black marquee fascia and navy shop awning: they had been replaced by Dec 2024 (red fascia, no
  awning). The model follows Dec 2024.
- `M_WestPassage` (12.75): the lidar strip is real and the passage is hidden from the street. Its owner is unknown, as
  NOTES says.
- OSM's "5 parts" are the pipeline's `#auto0..4` lidar height steps, not OSM `building:part`s (checked in
  `public/data/buildings.json` and `ref.json` tags). NOTES maps them to the massing levels correctly. `building:levels=9`
  is wrong; there are 12 storeys.
- `data/signs.json` styling: `SIGN_5` should get `font: "roman"` and `effect: "carved"` at integration (shared file).

## Notes for the export pass and integration

- The manifest must carry `cmu: false` and the NOTES waiver string. Use Fifth Ave in front of the entrance as the
  first viewpoint.
- If the export pass fixes defect 4, re-check the rooftop unit positions on the court roof against the new strip edge.
- The renders of this pass are in `blender/reference/webster_hall/renders/review/` (absolute output paths were used).

## Fixes after review (export pass)

All fixes are scripted in `src/massing.py` and `src/facades.py` (pre-export copies: `src/*_preexport.py.bak`); one run of
`facades.py` rebuilds everything, adds box UVs (1 unit = 1 m) on every mesh, runs verify and saves. Check renders (WORKBENCH,
under the render lock) are in `renders/export/` (fifth_ent, fifth_west, attic, court, junction).

| # | Defect | Fix |
|---|---|---|
| 1 | Entrance arch on a window stack (medium) | The S grid is anchored at `U_ENT` +- bay/2, so a pier sits on the entrance axis, with exactly 9 stacks each side (18 in all). Bay 3.088 m (s_ent 27.04 m from the SW corner, the outermost west stack 0.8 m from the corner; the last east stack is 5.3 m from the start of the corner curve). The arch is widened to span both central stacks (`ENT_HW` 2.60, `ENT_SPRING` 15.40, crown still 18.0), and both central stacks skip the 2nd storey. `U_ENT` kept at -458.3: the lidar marquee front edge runs u -460.5..-455.5 (centre -458.0), between the two estimates. |
| 2 | West annex limestone (medium) | `M_WestAnnex` and its skin are `MAT_BrickRed` (maroon/brown brick). Its S face has glazed double doors (`MAT_GlassShopfront`, bronze frames and transom, eared surround) 0.54 m up a 3-step flight. NOTES and the manifest note now say it is the neighbour's (4401 Fifth Ave) vestibule. |
| 3 | West end of the ground floor (medium) | Corner bay: a dark opening (`MAT_GlassDark`) down to the sidewalk with a bronze head and stone surround. Stacks 2-3: a 2-bay plate-glass shopfront (bronze mullions and transom bar, stone surround), same code as the east-end shop. No lanterns west of it. |
| 4 | Court strip / skylight oversized (low) | Measured again in the 18.9 deg wing frame (`src/grid.py`): `STRIP_E` = `W_IN` - 23.3 (lidar edge u -379.0); the strip starts at a line square to the wing at u -1.9 (`STRIP_S`), and the widening at u 17.8. New `M_CourtStep` (18.98, zstat n 56, p5-p95 18.93-19.20) between the bar face and the strip behind the tower, with a 1 m gutter to the skylight. The skylight's south eave is square to the wing at u -5.0 (`SKY_S`), so the 16.0-16.2 gutter between it and the oblique bar face is court roof; `hip()` takes separate end runs (south 4.4, north 3.5). The court rooftop unit's west edge moved to x -479.2 to clear the strip. The three worst cells (model 20.44 vs lidar 15.9-16.2) are gone; the worst court cell is now 2.75 m at (-486, 224), on the gutter edge. |
| 5 | Bar / east-wing junction low (low) | `JCT_N` = 2.8 m up the wing attic face and `Z_JCT` 48.97. The lidar (24.6 deg frame grid, zstat p50 48.94-48.96) shows a flat 48.75-49.25 roof there, not the bar's 49.38, so the junction stays a separate block at the measured height rather than continuing the bar roof. It now has the attic treatment (window rows, attic cornice, coping), and `M_ParapetE` starts at the new `JCT_N`. Worst junction cell: 48.97 vs 50.05 at (-457, 225), on the bar parapet edge. |
| 6 | Attic windows not paired (low) | Street attic bays are now projected from the shaft stacks of the same side, so they line up with the shaft rhythm. Each bay has two 0.92 m windows 0.38 m apart, with 0.5 m brick pilasters (0.08 m proud, detail) on the bay lines from 40.20 up to the attic top cornice. |
| 7 | Fifth Ave marquee (low) | A 0.15 m `MAT_MetalPanel` slab, 8.5 m wide on the entrance axis, at 12.68-12.83 from the wall skin out over the red box. It hangs from three bronze tie rods to the wall at 14.70. The two front posts are removed. `SIGN_1` and the 7.3 m depth are kept. |
| 8 | Rear block N face rows (low) | Only the 22.2 row on the N face of `M_Rear`; the rest is plain brick. |
| 9 | West wall order assumed (low) | Not re-checked on Street View in this pass. Following the review's Dec 2024 evidence (plain brick, no piers visible), the piers and pier capitals are dropped on the west face. The base, the belt courses, the cornice bed mould and the 9th-floor arcade stay (the facade pass saw the arcade from the SW). |
| 10 | Corner soffit z-fight (low) | The `M_CanopyE` soffit is now at 14.84, 1 cm under the base ledge's underside. |
| 11 | 13 materials (optional) | `MAT_SoffitDark` is folded into the shared `MAT_DarkBronze` (12 materials). `MAT_SkylightGlass` is kept for the pale ribbed court skylight: `MAT_GlassDark` would make it read as black window glass. |

### Results

`hero.mjs verify` (with the waiver), `stats`, `export` and `pack --glass-id`:

| Metric | Before | After |
|---|---|---|
| `iou_lidar_tolerant` | 0.9358 | 0.9339 (waived) |
| `roof_residual_median_abs` | 0.03 | 0.03 |
| `roof_residual_p95_abs` | 0.366 | 0.35 |
| `cells_lidar_only_beyond_1m` | 264 | 264 (garage 221, Bellefield Towers 41, flat 2) |
| `cells_model_only_beyond_1m` | 16 | 25 (all the Fifth Ave marquee and its slab) |
| Triangles (blend) | 40,826 | 39,588 |
| `SHADOW` | 640 | 652 |
| `COLLIDER` | 15,346 | 15,324 |
| Materials | 13 | 12 |

The 9 extra model-only cells are the canopy slab, which is 2.7 m wider than the red box. The lidar has no returns at all in
front of the base there (lidar shadow of the cornice), so the DSM reads ground under a real canopy. Excluding the two
neighbours, the tolerant IoU is about 0.993.

Waiver: `Webster Hall Parking Garage (221 cells) and Bellefield Towers (41 cells) lie inside verify's 6 m band; excluding
them iou_lidar_tolerant ≈ 0.993; the 25 model-only cells are the glazed Fifth Ave marquee and its wall-hung canopy slab
(lidar front edge 7.3 m out, no returns behind it)`.

Pack: `public/models/webster_hall.glb`, 988.2 kB, 8 meshes, 12 primitives, 39,528 tris, 12 materials, glass ids
(3 glazing primitives), `hero/pack.json` ok. Manifest: `data/heroes/webster_hall.json` (`cmu: false`, no
`hideProcedural`: the OSM "parts" are `#auto` height steps of the same way, and the annex and passage are outside every
OSM outline).

Integration notes: `SIGN_5` should get `font: "roman"`, `effect: "carved"` in `data/signs.json`.
