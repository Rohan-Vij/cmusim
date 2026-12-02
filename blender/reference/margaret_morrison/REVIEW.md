# Margaret Morrison Carnegie Hall: independent fidelity review

Reviewer pass 3, 2026-12-02 (resumed after an interrupted first attempt). I reviewed the model only and changed
nothing. The .blend was never saved. My probes and renders ran from scratch scripts outside the repo, and every render and
the Chrome session went through `render-lock.mjs`.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are the campus grid G from NOTES.md (TH = −15.5°).
Model: `MARGARET_MORRISON` in `blender/margaret_morrison.blend` (384 mesh objects, 45,986 tris, 11 materials), built by
`src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me. The output is identical to the facade pass's numbers.
- A world-space triangle dump of every model object, used for:
  - a coplanar-overlap scan: different objects, different materials, normals within 0.8°, plane offset ≤ 5 mm (and again
    ≤ 4 cm), with the overlap area
  - bottom vertices of every object against the bilinear DEM
  - the sign panels' orientation and fit on the curved frieze
- Raw-point lidar probes (`porter_hall/src/lidar_probe.py grid`, pointed at this ref.json, TH = −15.5) on:
  - the bar's south slope (dormers)
  - the IW fin rows
  - the west pavilion edge
  - the area north of the studio wing
- Blender WORKBENCH renders:
  - top-down (ortho 105 m) and 8 obliques (headings 0–315° every 45°, tilt 38°, 150 m, 35 mm, target G (415, −205), z 22)
  - 11 eye-level views: court axis, inside the court, the ring, west, west studio, east, NE, north, SE, SW, studio east
  - 4 views with backface culling, which show no holes
- Google Maps 3D (viewed only, nothing saved): an oblique from the SSW, plus a zoom onto the rotunda and the bar's roof.
- Google Street View (viewed only):
  - Tech St on the court axis (Nov 2024)
  - a user photosphere inside the court (Aug 2013)
  - the tennis-court walk along the west face (Nov 2017)
  - the north end from the West Wing plaza (Nov 2017)
  - the service lane on the east wing's north side (Jun 2019)

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median \|r\| 0.117 m, p95 0.528 m, bias −0.107, 0 model-only cells, model max 37.74 against DSM 37.7. The top 15 `worst_cells` are the IW fin rows (model 35.3 against 36.8–37.3 at G (405–410, −182/−177): a thin fin over a 35.25 fill, where the lidar shows a ~1 m band near 36.8; defect 12) and the west pavilion's eave edge at G (406.3, −233.9) (34.46 against 35.59, one cell). The IoU gate needs the waiver (see below). |
| Massing | 4 | The plan matches the Google 3D oblique: hipped wings, the lower bar with two square pyramid pavilions, the arcade ring on the court, the west tempietto drum, the east bow, and the long studio wing carrying the Intelligent Workplace with sawtooth rows. Missing: the **three dormers** on the bar's south slope. They are clearly visible in 3D and in the lidar (defect 2). The court's corner walls are straight; in the court photosphere they are concave and banded (defect 9). |
| Court / south facade | 4 | Good: the three-arch arcade with paired columns, the cream/buff banding, the entablature and cornice, the north front (arched door, tripartite windows under pediments with lunettes), the terrace with iron rails, and the wing ends with their attic panels and copper eaves. All match Street View. Problems: the inscription panels are straight chords on a curved frieze, so their ends are buried (defect 3); the inscription order is unconfirmed (defect 4); the balustrade is solid; the main door is glass where the real one is dark wood with the name on the transom (defect 10). |
| West facade | 2 | The drum matches Street View closely: a solid cream base with an arched door, 8 fluted columns, a brick core with windows, and an entablature disc. But the long tennis-court face north of the drum (the west wing's north bay and the whole studio wing, about 50 m) has a **giant order of paired fluted pilasters through the 2nd and 3rd storeys under an entablature**. The model is a plain wall with paired windows (defect 1). This is the façade people see from the tennis courts and the Cut side. |
| East / north facades | 4 | The east bow, the plain paired-window grid on the studio wing's east face, the north end's tall two-storey bays with the central porch and door at grade, and the IW glazing all match Street View and 3D. Two smaller misses: the east wing's lowest storey is a raw concrete base with louvres in the service lane (Jun 2019) but brick in the model, and the `M_Studio_NorthGable` block is a bare massing box (defect 11). |
| Roofs | 4 | Pale grey standing-seam hips, deep bracketed eaves with green copper fascia, pyramid pavilions, the IW glass band with silver mullions, and glazed sawtooth faces all match 3D. Missing: the dormers (defect 2). The IW glass sits 3 cm off brick (defect 5). |
| Ground contact | 4 | Every skin and massing block reaches below the DEM. The north porch door sill is 17.12 against grade 17.05; the court side doors are 16.45 against 16.3–16.43; the entrance door 17.4 is on the 17.4 terrace (DSM 17.1–17.2). The DEM under the terrace (15.3–16.0) is interpolated, and the terrace covers it. The 8 arcade columns float 0.02–0.24 m (defect 7). |
| Model quality (web) | 4 | 45,986 / 60k tris. Glass naming ok (`MAT_Glass`, `MAT_SkylightGlass`). `SIGN_1..5` carry the real wording. No holes with backface culling. Coplanar scan: 11.3 m² of different-material faces within 5 mm, all window-frame jambs flush with the reveal jambs (defect 8). 350 m² within 4 cm, of which about 300 m² is the IW glass 3 cm off the massing brick (defect 5). SHADOW 1,462 / 3,000. **COLLIDER 15,433 / 16,000 is tight**, so every fix below must be `cm_collide = 0` or in a `_DETAIL` collection. |

## Lidar metrics

`hero.mjs verify margaret_morrison` (re-run 2026-12-02; identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.117 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.528 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.107 m | |
| iou_lidar (raw) | 0.755 | |
| iou_lidar_tolerant | **0.8315** | ≥ 0.97 ✘ (gate 0.95 ✘): **needs the waiver** |
| iou_osm | 0.866 | |
| cells lidar-only > 1 m | 555 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 37.74 / 37.7 | |

**IoU waiver: I endorse it, but the reason text needs rewording.**
- The lidar-only cells are outside the outline. Trees hard against the west, north and east faces (Street View shows them
  on all three sides) and a 1 m-cell spread near the walls account for most of them.
- The NOTES call the patch north of the studio wing (G u 388–412, v −162…−140) "the raised tennis-court deck". It is
  not:
  - Street View (Nov 2017, tennis-court walk) puts the CMU tennis courts **west** of the studio wing, at grade.
  - North of the wing is a tree-lined plaza toward West Wing / Gesling Stadium.
  - The probe gives an irregular 22–30 m surface there (3 m grid), which reads as tree canopy.
- Suggested reason: `--accept-iou "trees against the west/north/east faces and the tree canopy over the plaza north of the
  studio wing (not MMCH); 0 model-only cells, residual median 0.12 m"`.

## Prioritized defects

### HIGH

**1. The west (tennis-court) face north of the drum has no giant order. The real face has paired fluted pilasters through
two storeys under an entablature.**
- **Where:**
  - `F_StudioW_Skin` and its window rows `F_StudioW_StudioWL2_*` / `L3_*`: the studio wing's west face at u ≈ 395.75,
    v −211.4…−172.7, world (324.9, −309.4) → (335.2, −272.1)
  - the north bay of the west wing's west face, `F_WestWingW_*`, u 394.85, v −223.7…−213.6, world ≈ (322.1, −316.1)
- **Evidence:** Street View, tennis-court walk (Nov 2017), at headings 105 and 50.
  - The lowest row is arched windows on a plain base (model `L1` arched ✔).
  - Above the water table, a **paired fluted pilaster** stands at every bay division and rises through the `L2` and `L3`
    window rows.
  - The pilasters carry a continuous **entablature** with a projecting cornice under the `L4` row.
  - `L4` is paired windows, then the attic, then the copper eave, then the IW glass.
  - The pilasters start right at the drum and run the full length of the studio wing.
  - South of the drum the wing face is plain (the model is right there).
  - The model shows a flat brick wall with only the 17.1 water table and the 26.45 string course (`sv_west_studio`,
    `obl090`, `obl135`).
- **Fix** (`facades.py`, after the `StudioW` wall; repeat for the west wing's north bay):
  - At each bay boundary `bays(0, w.L, 8)` ± half a bay, i.e. v = −211.4 + k·4.86, k = 0…8, add a **pair** of pilasters:
    - shafts 0.55 m wide, 0.22 m proud, centres ±0.42 m from the boundary
    - from 17.45 (top of the water table) to 25.6
    - simple base and capital blocks 0.15 m deeper
    - `MAT_TerraCotta`, or `MAT_BuffBrick` if the photo reads buff; both read cream in Street View
  - Fluting is optional: 3–4 shallow 0.05 m grooves only if the triangle budget allows, otherwise a flat shaft.
  - Add an entablature band `MAT_TerraCotta`, 25.6–26.45, 0.25 m proud, merged into the existing 26.45–26.7 string
    course, which becomes the cornice (0.45 m proud).
  - Put all of it in a new `MARGARET_MORRISON_PILASTER_DETAIL` collection or set `cm_collide = 0`, because the collider
    has 567 tris of headroom.
  - Budget: about 18 shafts on the studio wing + 2–4 on the west wing ≈ 22 × 24 tris ≈ 0.6k tris, plus the band.
  - Re-render `sv_west_studio` and `sv_west`.

### MEDIUM

**2. The three dormers on the bar's south slope are missing.**
- **Where:** `M_CentralBar` south slope behind the court, v −233.9…−231.0, around world (342.2, −336.7).
- **Evidence:**
  - Google 3D shows three dormers with arched windows between the pavilions, above the court's north front.
  - The lidar (1 m grid, p90) has three bumps:
    - u 414–415: 32.4–32.7
    - u 418–420: 32.3–32.8
    - u 423–425: 32.4–32.7
  - These sit at v −233…−232 on a slope that, **between** the dormers, drops to **30.5–31.7**. That is 1.5–2 m below
    the modelled plane (32.6–32.9 at those v). So the dormers stand forward of a recessed lower band of the roof.
  - NOTES already list them as not done.
- **Fix:**
  - Add three dormers with flat or segmental fronts, 2.2 m wide (u 413.6–415.8, 418.6–420.9, 423.4–425.6):
    - front face at v −233.6
    - sill 31.0, eave 32.6, small hip or segmental cap to 33.0
    - an arched `MAT_Glass` window 1.0 × 1.2 m
    - `MAT_TerraCotta` surround, `MAT_MetalRoof` cap
  - Check the 30.5–31.7 recesses between them before lowering the slope: probe G u 412–427, v −234…−231 at 0.5 m. If
    they are real, step `M_CentralBar`'s south eave down to ~30.8 between u 416–418 and 421–423.
  - Dormers in `_ROOFS`, `cm_collide = 0`.

**3. The inscription panels `SIGN_1`, `SIGN_2`, `SIGN_3` are straight 4.34 m chords on the curved inner frieze (R 10.23).
About 0.8 m at each end sits behind the wall.**
- **Where:**
  - `SIGN_1`, bb world (342.7…346.8, −350.1…−348.6, z 24.45–25.55)
  - `SIGN_2`, bb (336.6…340.8, −350.2…−349.0)
  - `SIGN_3`, bb (332.2…334.9, −347.9…−344.6)
  - all on the court face of `M_Colonnade`
- **Evidence:**
  - The panel front plane is at R 10.14 at mid-chord, and its corners are at R 10.37–10.41.
  - The frieze's inner face (`M_Colonnade`) is at R 10.22–10.25.
  - The front is in front of the wall only for |x| < 1.35 m of the 2.17 m half-width.
  - `src/render/text.ts` fits the text to the whole panel width, so the first and last letters of each line will be drawn
    inside the masonry.
  - The real inscription is one continuous carved line around the inner frieze (court photosphere, Aug 2013).
- **Fix:**
  - Split each phrase into 2–3 shorter panels (≤ 2.0 m chord, so the sagitta is < 0.05 m), each tangent at R 10.17 and
    0.03 m proud.
  - Or keep one panel per phrase but shorten it to 2.6 m with one line of text at 0.65 size (`^`).
  - Keep each panel ≤ 48 tris with the wall-side face missing, as now.

**4. The order and placement of the five phrases around the frieze are unconfirmed and probably wrong.**
- **Where:** `SIGN_1..5` (`INSCR` in `facades.py` at −55 / −90 / … deg, plus `SIGN_4/5` on the north wall frieze).
- **Evidence:**
  - In the court photosphere, "…IN ITS UPWARD STRUGGLE" reads on the ring's inner frieze at roughly −45° about the court
    centre (the ESE part of the ring).
  - The model puts that phrase at −90° (on the axis) and "TO LESSEN SUFFERING…" at −55°.
  - The photosphere is a user upload, so its heading is ±15° at best.
  - The NOTES flag the wording placement as taken from the published text and unverified.
- **Fix:**
  - Check a frontal court photo (CMU archives or Wikimedia "Margaret Morrison inscription") and reorder `INSCR`.
  - If it cannot be confirmed, at least move "TO AID MANKIND / IN ITS UPWARD STRUGGLE" to the −45…−55 slot and record
    the source in the manifest `sources`.

**5. The Intelligent Workplace glass walls sit 3 cm in front of opaque massing brick.**
- **Where** (all `MAT_SkylightGlass`, z 31.44/31.9 → 34.1), each 0.03 m outside a `MAT_BuffBrick` face of `M_Studio_S` /
  `M_Studio_N`, about 300 m² in all:
  - `F_IW_W_Glass` (u 396.97, v −211.4…−166.95)
  - `F_IW_ES_Glass` (u 410.03, v −211.4…−188.6)
  - `F_IW_EN_Glass`
  - `F_IW_N_Glass` (v −164.2 face)
  - `F_IW_S_Glass`
  - `F_IW_Jog_Glass`
- **Evidence:**
  - The coplanar scan at ≤ 4 cm, total offset 0.030 m.
  - With the app camera (near 0.1, far 4000, standard depth) the depth step is ≈ d²/1.7·10⁶. It passes 3 cm at about
    230 m, so the band will shimmer brick/glass from mid-distance.
  - Night lighting picks `*Glass*` faces, so a flickering brick face also breaks the lit IW band.
- **Fix:** in `facades.py`, either:
  - move the massing faces behind the IW glass inward by ≥ 0.3 m (inset `M_Studio_S/N` above 31.4 like the other skinned
    faces, D = 0.35); or
  - set the IW glass offset `wo` to ≥ 0.25 m.
  
  Then re-check the roof residual. The roofs are unchanged.

### LOW

**6. The arcade balustrade is a solid ring.** Street View (Nov 2024) shows open turned balusters between the dies over the
ring (`M_Colonnade` top, 26.3–27.45, R 10.25–13.55). Fix: replace the top 0.9 m of the outer face with a die-and-baluster
strip: dies over each pier, 12–16 balusters per bay, `MAT_TerraCotta`, in `_RAIL_DETAIL` (`cm_collide = 0`). Keep the
massing ring for the shadow and the collider.

**7. The arcade column plinths float 0.02–0.24 m above grade.**
- **Where:** `F_ArcadeCol_00..07` bottoms at 16.30. Grade under them:
  - `_06`: 16.09–16.18, G (429.9, −244.4)
  - `_07`: 16.06–16.16, G (430.9, −243.0)
  - `_02`: 16.16–16.18
- **Fix:** extend each plinth down to 15.8 (or to grade − 0.3).

**8. Window-frame jambs are flush with the skin's reveal jambs.**
- **Where:** 11.3 m² of `MAT_WindowFrameGreen` × `MAT_BuffBrick` within 5 mm. Worst on `F_StudioW_StudioWL2_7` /
  `L3_7` / `L4_7` (0.34–0.43 m² each), then 0.19–0.22 m² on most `L2` / `L3` modules of `StudioW`, `StudioES/EN`,
  `EastWingE`, `WestWingW` / `En` and `StudioNWC`.
- **Evidence:** the frame sides at v ±0.56 of the module coincide with the hole jambs. The `FI = 0.02` clearance is not
  applied on these rows (`fit_row` → `sill_groups` path?).
- **Fix:** shrink the module width by 2·`FI` there.

**9. The court's corner walls are straight, but the real ones are concave and banded with the side doors.**
- **Where:** `F_CourtW_*` / `F_CourtE_*` at G (410.4, −238) / (429.0, −238).
- **Evidence:**
  - The court photosphere shows the side doors (dark wood, transom, lamp, 4 steps) in a curved, banded wall that runs
    on from the arcade abutment into the north front.
  - The court reads as nearly round.
- **Fix:** optional. Bend the two side walls as 30° arcs about the court centre at R ≈ 9.3, and keep the doors.

**10. The main entrance is drawn as a glazed arched door. The real one is dark wood double doors with a "MARGARET
MORRISON" transom panel under a glazed fanlight.**
- **Where:** `F_Entrance_Door`, G (419.7, −235.1), 17.4–22.7.
- **Fix:**
  - Give the lower 2.6 m leaves a `MAT_WindowFrameGreen` / dark-wood panel instead of `MAT_Glass`, and keep the
    fanlight glass.
  - Add `SIGN_6`, `text = "MARGARET MORRISON"`, as a 2.4 × 0.35 m panel on the transom rail at ~20.2.

**11. `M_Studio_NorthGable` (u 404.2–409.6, roof 35.6) is a bare massing box above the north end.** It reads as a blank
chimney in `sv_north` and `sv_ne`. Google 3D shows a small rooftop structure there, part of the IW. Fix: skin it with IW
glass and mullions (as `F_IW_N_*`), or at least put a copper eave and a `MAT_MetalRoof` cap on it.

**12. The IW fin rows are under-modelled.** `M_SawFin0/1` + `M_SawFill0/1` (v −182.25 / −177.5, fill 35.25) give the top
worst cells. The lidar has 36.2–37.1 across a ~1 m band over the full u 401–413 width (model 35.29). Fix: widen the fins to
a 1.0 m band at 36.8 (keep the 37.5 crest). This is cosmetic, because the residual targets are met.

**13. The east wing's base storey is brick in the model but raw concrete with louvres in the service lane.**
- **Where:** `F_EastWingN_*` / `F_EastWingE_*` below the 13.1 floor, u 428.9–444.3, v −213.6.
- **Evidence:** Street View, Jun 2019.
- **Fix:** add a `MAT_Concrete` skin band from grade to ~12.9 on the north face of the east wing, and on the east face
  where grade is below 10.

**14. The NOTES are unsourced, and the waiver wording is wrong.**
- The NOTES dates and attribution (Palmer & Hornbostel, ~1907) are unverified.
- The tennis-court wording in the waiver reason is wrong (see the waiver section above).
- Fix: put the CMU Architecture / SAH Archipedia sources in the manifest `sources`, and use the reworded `--accept-iou`
  reason.

## Not defects (checked)

- The arcade is three arches between banded piers with paired columns, and it matches Street View. On the court side
  each pier has a narrow slot and a small square opening between paired pilasters, which the model leaves solid. That
  is acceptable at this LOD.
- The west drum's tempietto, the east bow's 3 tiers, the pavilions' belvedere band and the studio wing's east-face grid
  all match imagery.
- The terrace top is 17.4 against DSM 17.1–17.2: within 0.3 m.
- The DEM dip to 15.3 under the terrace is interpolation, not an areaway.
- `SIGN_4` / `SIGN_5` on the north wall frieze face SSW, are flat, and are clear of the wall.
- All `SIGN_*` are 10-tri panels with the wall-side face missing, so `text.ts` picks the court-facing face.

## Fixes after review

Export pass, 2026-12-02. All fixes are scripted in `src/massing.py` and `src/facades.py` (facades re-runs the massing
in-process, so `blender -b blender/margaret_morrison.blend --python src/facades.py` rebuilds everything). Every new mesh
gets the kit's box-projected UVs (1 unit = 1 m). All new detail is `cm_collide = 0` or in a `_DETAIL` collection, so the
collider stays at 15,433 / 16,000.

| # | Defect | Outcome |
|---|---|---|
| 1 | West face: no giant order | **Fixed.** `giant_order()` in `facades.py`: paired pilasters (0.55 m shafts, 0.22 m proud, base and capital blocks 0.32 m proud, three flute lines) at every bay boundary of `StudioW` (17 shafts) and two pairs in the west wing's north bay (`WestWingWn`), 17.45–25.6. Entablature 25.6–26.42 (0.25 m proud) and cornice 26.42–26.68 (0.45 m proud) replace the 26.45 string course on `StudioW`. New collection `MARGARET_MORRISON_PILASTER_DETAIL`. |
| 2 | Bar dormers missing | **Fixed.** Probed the raw points at 0.5 m (u 411–428, v −235…−230): between the dormers the slope is 30.1 at v −233.5 rising about 1.1 m/m to 32.4 at v −231.5. New plane `CB_S_STEEP = pl_v(30.1, −233.5, 1.15)` on `M_CentralBar` gives the low eave (~29.8) and steep lower band. Three dormers (`F_BarS_Dormers`, `ROOFS`, no collide) at u 414.7 / 419.75 / 424.45 on the lidar bumps: 2.2 m wide, front at v −233.6, terra-cotta front with an arched 1.0 × 1.2 m window (sill 31.0), metal cheeks and gable roof to a 32.9 ridge, copper eave lip. `BarS` lost its attic row (now in the dormers), and its L4 windows sit on the bumps' axes. |
| 3 | Inscription panels buried | **Fixed.** Each line is its own straight panel, 2.0 m chord × 0.6 m (24.7–25.3), back plane tangent at R 10.20, front at 10.17. The front corners are at R 10.219, 1.6 cm clear of the frieze. 10 tris each, no wall-side face. |
| 4 | Inscription order | **Changed, not confirmed.** I couldn't find a frontal court photo to confirm the order. The ring phrases now start at the east abutment and read east → west, so "IN ITS UPWARD STRUGGLE" sits at −45.5° as in the photosphere: `SIGN_1..6` = "TO LESSEN SUFFERING" (−11°), "AND INCREASE HAPPINESS" (−22.5°), "TO AID MANKIND" (−34°), "IN ITS UPWARD STRUGGLE" (−45.5°), "TO ENNOBLE AND ADORN" (−84.25°), "LIFE'S WORK HOWEVER HUMBLE" (−95.75°). The north wall keeps "THESE ARE WOMAN'S HIGH PREROGATIVES" (`SIGN_7`, west half) and "TO MAKE AND INSPIRE THE HOME" (`SIGN_8`, east half), so the sentence reads as one loop. Recorded in the manifest note. |
| 5 | IW glass 3 cm off brick | **Fixed.** `iw_glass` offset is now `IWO = 0.28` m on all six IW walls, and a mullion-silver cap (0.14 m) closes the gap at the top. The re-run coplanar scan (true point-to-plane distance) finds no IW glass pair within 4 cm. |
| 6 | Solid balustrade | **Fixed (relief).** `F_Arcade_Balusters` has 14 balusters per arch bay (foot, shaft, head) and `F_Arcade_Dies` has dies over the piers and abutments, both in `RAIL_DETAIL`. The massing ring stays for the shadow and the collider. |
| 7 | Column plinths float | **Fixed.** `column(..., zb=15.8)`: the arcade plinths reach 15.8. |
| 8 | Frame jambs flush with reveals | **No change needed (false positive).** The scan compared plane offsets `n·p` for normals within 0.8°. At |p| ≈ 400 m, a 2e-4 tilt in a thin frame triangle hides a real 0.09 m gap (frame side face at `fw` vs. the reveal jamb). With point-to-plane distance there are no frame × brick pairs within 5 mm or 4 cm. |
| 9 | Court corner walls straight | **Skipped** (optional, low). |
| 10 | Entrance door | **Fixed.** `win_module(solid_below=2.6)`: dark leaves in the lower 2.6 m under the glazed fanlight. `SIGN_9` "MARGARET MORRISON" is a 2.4 × 0.35 m panel on the transom rail at 20.02–20.37. |
| 11 | Bare north gable | **Fixed.** `M_Studio_NorthGable` is set back 0.3 m on N/E/W and its roof is now `MAT_MetalRoof`. IW glass and mullions on the three free faces (31.94–35.3) under a 0.4 m copper eave band. |
| 12 | IW fin rows under-modelled | **Fixed.** `M_SawBand0/1` now run on from the fins as 1.0 m bands at 36.8 (v −182.0…−181.0, −177.25…−176.25), checked with a 0.5 m probe. The fin cells left the top of `worst_cells` (top cell now 34.46 vs 35.59 at the west pavilion edge). |
| 13 | East wing base is concrete | **Fixed.** `skin(base=(12.9, "MAT_Concrete"))` on `EastWingN`, `EastWingE` and `EastWingWn`, with the end caps split at 12.9 so the corners match. Simplification: it applies to the whole east face; where the grade is above 12.9 the band is below ground anyway. |
| 14 | Waiver wording, sources | **Fixed.** Verify re-run with `--accept-iou "trees against the west/north/east faces and the tree canopy over the plaza north of the studio wing (not MMCH); 0 model-only cells, residual median 0.12 m"`. The NOTES deck paragraph is corrected. The manifest `sources` lists the CMU 125 history page, the HMDB marker and the City Paper article on the inscription. The unverified "Palmer & Hornbostel, ~1907" attribution is not repeated. |

After the fixes (`hero.mjs verify`, `stats`, `export`, `pack --glass-id`):
- roof residual median 0.117 m, p95 0.510 m (was 0.528), 0 model-only cells, model max 37.74 / DSM 37.7;
  `iou_lidar_tolerant` 0.8315 (waived).
- 47,955 tris in Blender, 47,865 after pack, 1,139 kB, 8 meshes / 16 primitives, 11 materials, 9 signs.
- SHADOW 1,466 / 3,000, COLLIDER 15,433 / 16,000 (not collapsed). `pack.json` ok.
- WORKBENCH re-renders (render lock held) of `sv_west_studio`, `sv_court_axis`, `sv_court_in`, `sv_court_ring`,
  `sv_ne`, `obl000` etc. show the pilasters, balusters, dormers, door and glazed gable in place.
