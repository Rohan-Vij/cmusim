# Phipps Conservatory: independent fidelity review

**Round 1**, 2026-12-03. I did not build this model and changed nothing in the .blend. Every probe ran in Blender `-b`
without saving. The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `phipps_conservatory`).

Frame P from NOTES.md (TH 43°): `u = x cos + y sin` (SW → NE, the Victorian front faces +u), `v = −x sin + y cos`
(SE → NW); `x = u cos − v sin`, `y = u sin + v cos`. Model: `PHIPPS_CONSERVATORY` in `blender/phipps_conservatory.blend`,
37 mesh objects, 57,874 tris, 8 materials, no `SIGN_` panels.

Evidence used:
- `hero.mjs verify --accept-iou` and `hero.mjs stats`, re-run now (`renders/review/verify.log`, `stats.log`): unchanged
  from the facade pass, all budgets ok.
- `ref.json` points (235,169): max/p90 grids over the Palm Court, the domes, the porches and the Welcome Center; a
  phase fit of the production sawtooth; DSM − DEM in front of the Welcome Center; DEM under every massing base.
- Read-only Blender probes (`renders/review/probe.py`, `probe2.py`, `ridges.py`): per-object tris, closedness and
  signed volume, door / kneewall / rib overlap, kneewall facing, base vs DEM, ridge positions.
- WORKBENCH renders of the current model, `renders/review/r1/` (`multi.py`): `top`, `obl000…obl315`, `front_lawn`,
  `welcome`, `welcome_door`, `vestibule`, `porch_nw`, `porch_se`, `nw_cross`, `se_cross`, `court_n`, `court_s`,
  `kneewall`, `tfc_sw`, `exhibit`, `prod_n`, `prod_w`, `rear_w`.
- Google Maps, viewed only (nothing saved or traced): the top-down satellite view, one 3D oblique from the NE
  (heading 223°), Street View Jun 2013 on the front lawn path on the Welcome Center axis (headings 223° and 275°),
  and Street View Nov 2024 from Schenley Drive at the SE end.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof residual median 0.145 m, p95 0.622 m, bias −0.025; the top (31.66) matches the DSM max. The plan matches the satellite view: two parallel Victorian rows, apsidal cross wings with octagonal crossing domes, the Palm Court, open garden courts between the rows, the TFC arc, the exhibit hall with PV, and the production range. The IoU miss (0.865) is trees outside the outline, as NOTES says. The production sawtooth is a third of a period out of phase (defect 3). |
| Massing | 4 | Every Victorian volume, the TFC plane roof and the production steps follow the lidar. Missing: the Welcome Center's lower storey and terrace. The dome stands on a terrace at z 15.3 over a sunken entry court, not on the lawn (defect 1). |
| Victorian range (glass + ironwork) | 4 | It reads as glass with white ironwork: sash bars, heavier ribs, gutters, ridge caps and a stone kneewall on every wall. That matches the white-painted Lord & Burnham frames in Street View. The Palm Court crown reads as a stepped plateau, where the real roof has a smooth bell curve and an ornate white lantern and finial (defect 7). The glass is darker than the milky pale green in the photos (defect 9). |
| Welcome Center | 2 | Street View shows a cream lower storey with round-arched openings, a central glazed entrance under a flat canopy, and twin curved stairs with metal rails rising to a terrace. The glass dome sits on that terrace with a short vertical glazed drum and a small cupola. The model has a glass drum from the lawn grade (12.65) to 14.8 on a 0.6 m kneewall, with a grade-level door cut into the dome. The lidar shows a level ring at 15.27–15.35 m round the dome (r 6.5–8.0) and a DSM edge at u ≈ −562.5 (defect 1). |
| TFC + exhibit hall | 4 | The curved, banded glass wall, the plane roof falling NE, the white fascia and the PV-covered exhibit hall roof all match the oblique. |
| Production greenhouses | 3 | Ridge phase is off by 1.0 m (defect 3). The SW corner floats up to 2 m over the falling slope (defect 4). The service strip is an opaque white building in the oblique but is glazed with bars in the model (defect 5). |
| Roofs | 4 | Curvilinear wings, octagonal domes, tiered Palm Court, Welcome dome step and TFC plane are all within the targets. `M_LinkPC` sits about 1.5 m under the returns at its west edge (defect 8). |
| Ground contact | 3 | Victorian, TFC and exhibit bases run 1.5–6 m under the DEM, which is good. But both porch doors and the Welcome door have the 0.75 / 0.6 m kneewall standing across their lower part (defect 2), and the production range floats at two corners (defect 4). |
| Model quality (web) | 4 | 57,874 / 60k tris, 8 materials (8 meshes after pack), SHADOW 2,198 / 3,000, COLLIDER 15,726 / 16,000. All 30 massing volumes are closed with positive volume, every kneewall face points outward, the glass names are correct (`MAT_ConservatoryVaultGlass` has *Glass* and *Vault*), and the iron collection has `cm_collide = 0`. Against that: coplanar door-frame / kneewall faces z-fight at both porch doors, and there is only about 2.1k tris of headroom for the fixes. |
| Signage | 4 | No `SIGN_` panels. Correct, because no permanent wording was legible: Street View shows only temporary fabric banners on the lawn path. No fake lettering anywhere. |

## Lidar metrics (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.8648 | ≥ 0.97 ✘ (waived: tree crowns outside the outline inside the 6 m band; inside the outline only ~10 cells) |
| roof_residual_median_abs | 0.145 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.622 m | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 4 | 0 ✘: world (−203,−727)…(−196,−735) = u −644.3, v −393…−404, the exhibit hall's east edge. Its roof is 2.2 m over the east grade, between the coverage thresholds. Accepted. |
| worst cells | lidar 18.8–19.0 vs model 17.9–18.1 at world (−247,−694), (−252,−678), (−263,−692), … | the production phase error (defect 3); world (−196,−679) = u −606.5, v −362.9, 18.87 vs 17.35, is the `M_LinkPC` / `M_RearCentre` edge (defect 8) |

Production sawtooth phase fit (max z on 0.5 m cells, z > 17.6, u −684…−645, v −347…−296; model profile ridge 19.0 /
gutter 18.15, period 3.06): with the current ridges `v = −296.25 + k·3.06` the median |residual| is **0.51 m**. With the
ridges at `v = −297.26 + k·3.06` (a shift of −1.01 m) it is **0.088 m**. The model's actual ridge vertices
(`ridges.py`) are at −348.27, −345.21 … −296.25 (M_Production1..4) and −284.01 … −274.83 (M_ProductionNorthW), exactly
the NOTES formula.

Welcome Center, ref points in the front half (|angle| < 100° about (−571.0, −362.6)):

| r (m) | p10 | median | p90 | model |
|---|---|---|---|---|
| 5.0–5.5 | 17.54 | 18.30 | 18.71 | dome |
| 6.0–6.5 | 15.29 | 17.50 | 18.02 | 17.3 at r 6.33 |
| 6.5–7.0 | 15.31 | **15.38** | 17.67 | 15.8 at r 6.6, rim 14.8 at r 7.0 |
| 7.0–7.5 | 15.31 | **15.35** | 17.02 | glass wall 12.6→14.8 |
| 7.5–8.0 | 15.32 | **15.35** | 16.38 | — |

The flat 15.3 ring is the terrace the dome stands on. The DSM is 15.57 at u −563 and 12.98 at u −562 on the axis, so the
lower storey's front face is at about u −562.5. The DEM there (12.6) is interpolated under the building.

## Defects

### High

1. **The Welcome Center has the wrong form: the dome sits on the lawn with a door in it. In reality the dome sits on a
   terrace over a sunken entry court with an arcaded lower storey and twin curved stairs.**
   Where: `M_WelcomeDome`, `I_WelcomeDome`, `F_WelcomeCenter`, centre (u −571.0, v −362.6) = world (−170.3, −654.6).
   Street View (Jun 2013, lawn path on the axis) shows the path running into a court. It ends at a cream stucco/stone
   lower storey, curved in plan, with about 5–7 round-arched openings with dark glazing and a central glazed double
   door under a flat canopy. To each side a curved staircase with grey metal railings rises about 3.5 m (about 20
   risers) to a terrace with a railing. The glass dome stands on that terrace: a short vertical glazed drum, then the
   pale green dome with fine ribs and a small cupola. Raised lawn berms run level with the terrace on either side.
   Fix:
   - Build the lower storey as an opaque `MAT_Limestone` drum and arcade, front face at about u −562.5 and r ≈ 7.6–8.5,
     rising from the court floor (DEM 11.9–12.6 at the face) to the terrace at **15.3**. Give it round-arched recessed
     openings (`MAT_MullionDark` glazing) and the entrance on the +u axis.
   - Put a flat terrace deck at 15.3 round the dome, with a `MAT_WhiteMetal` railing (cm_collide 0).
   - Add two curved stairs from the court up to the terrace, sweeping out to about v −352 and v −373.
   - Start the dome glass at 15.3: lift ring 0 from 14.8 / r 7.0 to about 15.3 / r 6.8, and keep the step and top.
   - Delete the grade-level door and the 0.6 m kneewall on the dome.
   - Re-run verify. The ring cells at 15.3 should then match.
   Budget: reuse the existing materials (no 9th material). Pay for the roughly 2–3k new tris by widening the
   Victorian sash-bar spacing as NOTES suggests (`loft_iron(..., 0.8, 3.2)` → 0.9 saves about 3k). The stairs can be
   relief or decimated in the collider; keep COLLIDER under 16k.

### Medium

2. **Doors blocked by the kneewall, a door frame z-fighting with the kneewall, and the Welcome door straddling a
   polygon vertex.**
   Where:
   - NW porch door: `F_Victorian` door at (u −594.7, v −293.1), sill 12.56. The kneewall pieces centred at
     u −593.75 / −595.65 run across the whole stub end up to z 13.40–13.48. Their outer face (v −292.96) is
     coplanar with the door frame's outer face (−292.96), and the door glass is only 1 cm proud (−292.95).
   - SE porch door: (u −594.7, v −432.1), sill 12.78. Kneewall to 13.56–13.58 at v −432.24, coplanar with the frame
     at −432.24.
   - Welcome door: `F_WelcomeCenter` at u −564.11…−563.97. The 16-gon has a **vertex** at angle 0 (u −564.00), not a
     facet. So a full-height `I_WelcomeDome` rib (u −563.92…−563.99, z 13.23–14.79) stands in front of the door
     leaves. A horizontal bar crosses at 14.69–14.91, and kneewall pieces rise to 13.22 across the lower 0.58 m
     (see `r1/welcome_door.png`).
   Fix: in `kneewall()`, skip (cut) the pieces across each door span (door width + 0.3 m). Drop sash bars and ribs whose
   midpoint falls inside a door rectangle. Put the door frame 2 cm proud of any surface it meets. For the Welcome
   Center this goes away with defect 1. If a door stays on the dome, centre it on a facet (angle 11.25°) or rotate the
   ring by 11.25°.

3. **Production ridges are a third of a period out of phase.**
   Where: `M_Production1..4`, `M_ProductionNorthW/E`, `M_ProductionHeader` if it gets ridges, and the matching
   `I_Production` ridge strips, gutters and Venlo bars.
   Fix: put the ridges at `v = −297.26 + k·3.06` instead of `−296.25 + k·3.06` (a shift of −1.01 m). The fit drops from
   0.51 m to 0.09 m median on 0.5 m cells. The verify worst cells, all 18.8–19.0 lidar vs 17.9–18.1 model, should
   clear and the p95 should fall.

4. **The production range floats over the SW slope.**
   Where: `M_Production1`, base 10.5. At its SW corner (u −686.4, v −348.6) the DEM is 8.48, a **2.0 m gap**. At
   v −340 the DEM is 11.41. `M_ProductionNorthW` at its NW corner (u −677.4, v −272.7): DEM 10.08, a 0.42 m gap. Visible
   in `r1/obl045.png` as terrain spikes along the base.
   Fix: drop every production base (and `M_ProductionService` / `M_ProductionHeader` / `M_ProductionNorth*`) to 7.5,
   the same as the TFC/exhibit hall, and carry the end-wall bars and rails down with them.

5. **The production service strip is glazed in the model but an opaque white building in the imagery.**
   Where: `M_ProductionService` (u −640.5…−633.2, v −348.6…−286.5, roof 18.4) and its barred walls in `I_Production`.
   The NE 3D oblique shows a long white solid wall along the front of the range, with PV on the flat roof.
   Fix: give its walls `MAT_RoofMembrane` (white, already in the model) and drop its wall bars. That also returns a few
   hundred tris for defect 1.

### Low

6. **The NW porch may be a white, flat-roofed link, not a glass porch.** In the satellite view the outer (NW) side of the
   NW crossing joins a white flat-roofed L-shaped building NW of the range (outside the OSM outline) through a white
   link. The lidar over `M_PorchNW` (u −602.7…−586.7, v −299.3…−294.5) is mostly tree canopy (27–29 m), so it does not
   settle the question. Fix: check Street View from the NW garden path. If it is opaque, make the porch walls white
   opaque and the roof `MAT_RoofMembrane`, and move the door to where the link actually meets the range.

7. **The Palm Court crown lacks its lantern and finial.** `M_PalmCourt` clerestory ridge (u −595.0 ±0.7,
   v −374.5…−352, z 31.6). Street View shows an ornate white lantern with cresting along the ridge and a tall finial at
   the front, over a smooth bell-shaped roof. Fix: about 300 tris of `MAT_WhiteMetal` cresting on the ridge and a
   finial at the front (+u) end, cm_collide 0.

8. **`M_LinkPC` is low at its west edge.** World (−196, −679) = u −606.5, v −362.9: lidar 18.87 vs model 17.35. The max
   grid over u −608…−604 gives 18.1–19.1 for v −372…−353. Fix: check the p90 over the link footprint
   (u −606.3…−604.2). If it holds, raise its flat roof from 17.3 to about 18.6, meeting the `M_RearCentre` eave.

9. **The Victorian glass reads too dark.** `MAT_ConservatoryVaultGlass` (0.50, 0.60, 0.58) renders grey-green. Street
   View shows milky pale green-white glass with white ironwork, and a pale green Welcome dome. Fix: lighten it to about
   (0.64, 0.74, 0.70). The white iron will still read against it.

10. **The vestibule is a blank box.** `M_Vestibule` (u −585.7…−578.5, v −370.5…−354.5, 17.9). The satellite view shows a
    dark roof with white rooftop units. Most of its NE face will be hidden by the defect 1 terrace. Fix (optional):
    2–3 low `MAT_RoofMembrane` boxes on the roof.

## Not defects (checked)

- Bases of the Victorian, TFC and exhibit volumes run 1.5–6 m under the DEM. The crossing domes start at 15.0 on the
  wing roofs (intended).
- Every kneewall face (277 Victorian, 16 Welcome) points away from the glass, with none buried in a volume.
  `I_*` stand 1.5–6 cm proud, so they do not move the roof fit.
- The crossing domes: lidar p90 23.47 / 23.59 at the centre vs model top 23.55; 19.25 at r 5 vs model 18.7 at the
  rim. Within the target.
- SE porch height (17.4) matches the lidar (15.7–18.1 over the stub).
- The model-only cells and the IoU waiver are explained above. The Center for Sustainable Landscapes, Botany Hall and
  the café are correctly left out.

## Fixes after review (export pass)

The scripts are still re-runnable (`src/facades.py` re-runs `src/massing.py`). The pre-fix copies are
`src/massing_prereview.py.bak` and `src/facades_prereview.py.bak`. Build log: `renders/review/fix_build.log`.
Check renders: `renders/review/fix1/`, the trial with stairs, and `renders/review/fix2/`, the final.

1. **Welcome Center form (high): fixed, except the stairs.**
   - New `M_WelcomeBase` in `MAT_Limestone`: a 24-gon lower storey with a facet centred on +u, a flat terrace deck at
     15.3, and its base at 11.0. Its apothem is **7.7**, not the suggested 8.3–8.5: the 1 m DSM − DEM falls below 1 m
     between r 7.7 and 8.0 at every angle (`renders/cells.json`, polar dump).
   - The dome was re-fitted to the terrace returns: centre (−570.9, −363.3), ring 0 at r 6.75 / 15.3, and rings
     re-fitted to the p90 profile, top 22.4. Its base sits at 15.0, inside the deck. The kneewall and the grade door
     are gone.
   - `F_WelcomeEntrance` (cm_collide 0) holds:
     - a central glazed double door (1.7 × 2.1 m, `MAT_MullionDark` frame) on the +u facet at forecourt grade 12.7;
     - a flat white canopy, 0.9 m deep;
     - four round-arched recessed openings (dark panel, continuous limestone archivolt and sill) on the ±15° and ±30°
       facets.
   - A `MAT_WhiteMetal` terrace railing (posts, top and mid rail) runs at the deck edge from −150° to 150°, in
     `I_WelcomeDome`. There is still no 9th material.
   - **Twin stairs not built** (`WC_STAIRS = False`). The DSM shows bare ground (HAG 0.0–0.3) at r 8–10 all round the
     front half, so no flight rising to 15.3 can stand outside the lower storey. A trial build (r 8.2–9.6,
     25° → 75°) raised `cells_model_only_beyond_1m` from 4 to 16. The curved stairs in Street View are probably the
     grade-level flights from the side lawns (12.6) down into the forecourt: the DEM falls 12.5 → 11.2 at
     v −352 / −373. Those flights belong in a landscape spec. Set `WC_STAIRS = True` to rebuild the trial flights.
2. **Doors (medium): fixed.** `DOOR_BOXES` holds the porch door rectangles.
   - `kneewall()` cuts each wall across the door span (door + 0.15 m each side) and adds end caps.
   - `bar()` clips every bar and rib against the door boxes using Liang–Barsky, so none crosses a door leaf.
   - Door frames are now 0.16 deep, 2 cm proud of the 0.14 kneewall plane, and the glass leaves sit at 0.18.
   - The Welcome dome door is gone; the new entrance is centred on a facet.
3. **Production phase (medium): fixed.** Ridges are at v = −297.26 + k·3.06, and the ridge strips, gutters and Venlo bars
   were regenerated.
4. **Production floating (medium): fixed.** `BASE_PG` is 7.5 (Production1–4, Service, Header, North*). The end-wall and
   side-wall bars and rails follow the DEM.
5. **Service strip (medium): fixed.** The walls and roof are `MAT_RoofMembrane`, and the wall bars were dropped. Three
   low-tilt PV rows (18.44 → 18.62) were added on its roof (`R_ProductionService`, cm_collide 0).
6. NW porch white link (low): **not changed**. It needs a Street View check from the NW garden path, which wasn't
   possible this pass.
7. **Palm Court crown (low): done.** White cresting along the clerestory ridge: a low rail and a run of two-sided
   lozenges every 0.6 m. An octagonal finial with a bulb and spike stands at the front (+u) edge, 1.25 m tall.
8. M_LinkPC (low): **no change needed**. The p90 across u −607.2…−605.2 (the link footprint) is 17.3 on every bin, and
   19.0+ starts at u −604.8 (the Palm Court). The worst cell (−196, −679) straddles the link and the RC eave.
9. **Glass colour (low): done.** `MAT_ConservatoryVaultGlass` is now (0.64, 0.74, 0.70).
10. **Vestibule (low): done.** Three low `MAT_RoofMembrane` rooftop units (0.5–0.7 m), in `R_Vestibule`.

Sash bars on the Victorian wings, tiers and low parts went from 0.8 to 0.9 m to pay for the new geometry.

**After the fixes** (`hero.mjs verify --accept-iou`, `stats`, `export`, `pack --glass-id`):

| Measure | Before | After |
|---|---|---|
| Roof residual median | 0.145 | **0.090** |
| Roof residual p95 | 0.622 | **0.41** |
| Bias | | −0.017 |
| `iou_lidar_tolerant` | | 0.864 (waived, trees) |
| `cells_model_only_beyond_1m` | | 4 (unchanged: the exhibit hall's E edge) |
| Visual triangles | 57,874 | **55,192** |
| SHADOW | | 2,334 / 3,000 |
| COLLIDER | | 15,510 / 16,000 (not collapsed) |

- 8 materials and 8 meshes after pack; glass naming ok.
- Pack: 1,466.5 kB, 8 primitives, 1,347 open and 1,329 punched glazing tris, `"ok": true`.
- Every mesh has box-projected UVs (1 unit = 1 m).

## Entrance fix (2026-12-12)
User report: in the sim the court floor (9.0) faced a blank grey wall with the Welcome Center doors 3.5 m above it.
Cause: defect 1 above was misread. The flat 15.3 ring is the dome's eave, not a terrace; the dome stands on the lawn
(12.6-12.7) and the lobby is under the terrace, entered from the sunken court at 8.45. Fixed in `src/massing.py` /
`src/facades.py` (see NOTES.md "Entrance fix"): dome drum from grade, `M_WelcomeBase` and the 12.7 entrance removed,
new lobby block, parapet and arcaded court facade with the entrance at court level. The court floor, twin stairs and
outer walls were rebuilt at the lidar levels in data/landscape/phipps.json and data/terrain_patches.json.
