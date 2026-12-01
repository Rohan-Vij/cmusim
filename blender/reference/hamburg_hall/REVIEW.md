# Hamburg Hall: independent fidelity review

Reviewer pass 3, 2026-12-01. I did not build this model and changed nothing in it. `blender/hamburg_hall.blend` was opened
read-only in background Blender and never saved. All renders and audit scripts ran from my scratch directory.
Frame: X = east, Y = north, Z = NAVD88 − 272 m.

Evidence used:
- **Lidar.** `verify_against_lidar.py` on the whole `HAMBURG_HALL`. I also classified each of the 280 lidar-only cells against the raw
  class-1 points (p10–p90 z spread and top-minus-lowest-return per 1 m cell), and checked them against the OSM neighbour footprints in `ref.json`.
- **Geometry audit.**
  - A ring of 27,682 horizontal rays (720 headings × 40 heights, 4–24 m), cast against every evaluated mesh. It checks first-hit normals and
    looks for coplanar hits on two different materials within 2 mm.
  - A 0.25 m top-down ray grid over the whole footprint for roof pinholes.
  - Ground contact: each object's lowest vertices against the DEM.
  - Sill clearance of every ground-row window against the DEM.
- **Google Maps 2D satellite top-down** and **Google 3D obliques** from the S (h 0) and W (h 90), at tilt 60, 70 m altitude, about 120 m out.
  The N, E and diagonal obliques could not be captured: the Chrome renderer froze on every 3D load while the laptop was under load (three tries).
- **Street View:**
  - 4800 Forbes (Nov 2024), h 182, for the main front and portal
  - the west sidewalk at (−59, −108) (Sep 2023), h 20 and h 160, for the west wall of the west wing
  - the pano south of Smith Hall (Sep 2023); the courtyard itself has no Street View coverage
- **Blender WORKBENCH renders** with matching cameras: top-down, 8 obliques every 45° (tilt 60, 250 m), and street-level views
  `sv_front`, `sv_westlane`, `sv_courtyard`, `sv_east`, `sv_ne` and `sv_terrace` (eye at DEM + 1.6 m).
- **Published sources:**
  - CMU Piper 2014, "Necessary Investment": the 150-seat auditorium sits between Smith and Hamburg; the rotunda was converted into a lobby and
    entrance; an ADA-compliant Forbes Ave entrance was added.
  - GBBN project page: the courtyard classroom is clad in textured manufactured concrete panels, and the courtyard is a shared plaza with Smith Hall.
  - Wikipedia / NRHP: Hornbostel, 1915–17, Beaux-Arts.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median 0.074 m, p95 0.24 m, max Z 23.57 vs DSM 23.67, zero model-only cells. Plan and roof heights are excellent. The tolerant IoU of **0.942 fails the 0.97 gate**. I confirm the miss is almost all vegetation, a parked truck and a neighbour's eave, so a documented waiver is justified (see below). |
| Massing | 4 | The U/H plan, hipped wings, links, bar, half-round rotunda, auditorium deck and Smith Hall gap all match the satellite top-down and the S/W obliques. Missing: a small (~4 × 4 m, ~2.8 m high) hard structure SW of the auditorium, and guardrails and access to the rooftop plaza. |
| North / Forbes facade | 4 | Bay rhythm (5 + 5 columns plus 2 over the portal), 4 rows, the stone frontispiece with a 2-storey arched portal, carved panels, cornice, attic, steps, revolving door and plaques all match the Nov 2024 pano. Windows look too narrow and the L1 row too short (defect 4). |
| West facade | 5 | West wing west wall matches the Sep 2023 panos closely: 2-storey round-arched lab windows with fanlights, a square window above each, green sash, bracketed deep eave, downspouts and a concrete plinth. The "canopy" deletion is correct: no canopy appears in either direction from the pano at that spot. |
| East facade | 3 | Plausible (13 bays × 2 large windows per bay, bracketed eave), but I could not verify it: the Chrome 3D/SV loads froze. NOTES §2 (massing) says the courtyard face of the east wing has **4 window rows**, but the facade pass built 2 (defect 6). |
| South / courtyard + rotunda | 3 | The bar's south face (4 + 4 columns, 4 rows, L3 continuous above the rotunda) and the rotunda tiers match the S oblique. But there is **no entrance anywhere on the courtyard side**, although published sources make the rotunda the building's main entrance and lobby since 2015–16. The auditorium walls are buff brick instead of textured concrete panels, and the rooftop plaza has no guardrail. |
| Roofs | 4 | Hips, ridges, the eave line, the rotunda's flat membrane roof, the hatch and 15 ventilators all match lidar and the top-down. The colour is too pale and grey compared with the imagery, and the standing seams, which read clearly in the S oblique, are absent. |
| Ground contact | 4 | Nothing floats, and every massing and skin bottom is below the DEM. The portal landing at 6.52 sits correctly on the 5.4–5.7 forecourt (5–6 steps, as in the pano). One basement window dips 6 cm below the DEM. There are no doors at grade except the Forbes portal, so the courtyard side has nothing to walk into. |
| Model quality (web) | 3 | 35,604 tris (budget 60k), 14 clearly named `MAT_*` materials, no back-facing first hits that matter (3 of 27,682), no coplanar different-material overlaps, no roof pinholes. However, **none of the 143 meshes has a UV layer**, and the model is 294 object × material primitives, unmerged. |

## Lidar metrics

`src/verify.py` (whole `HAMBURG_HALL`, run 2026-12-01). The numbers are identical to those in NOTES §7.

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.074 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.243 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.057 m | |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| iou_lidar_tolerant | **0.9423** | ≥ 0.97 ✘ |
| iou_lidar (raw) / iou_osm | 0.875 / 0.896 | |
| cells_lidar_only_beyond_1m | 280 | |
| model_max_z / dsm_max | 23.57 / 23.67 | |

The 15 worst cells are all on ventilator tops or ridges, under 0.8 m. Examples: (−46,−100) 18.42 vs 19.22 on vent 10, and (−49,−125) on vent 14.

**My classification of the 280 lidar-only cells:**

| Group | Cells | Where | Verdict |
|---|---|---|---|
| Vegetation | 152 | p10–p90 > 1 m or top − lowest > 1.5 m | Not building |
| Low-point / shrub | about 70 | Forbes forecourt x −39…−16, y −67…−62 and x 4…28, y −66…−56; the east path x 49…53; south of the west wing x −51…−48, y −132…−129 | 1–14 points, 3–4 m above the DEM, irregular tops: shrubs, small trees, lamp posts. Not building. |
| West-lane slab | 20 | x −59…−58, y −112…−103, top 6.2–7.5, 3.5–3.9 m above the lane | Street View Sep 2023 shows the parking lane with no canopy. The builder's "parked box truck" reading stands. Not building. |
| Smith Hall north eave | 11 | x −7…+2, y −105…−104, z 11–12 | Neighbour (way/27591104, y ≤ −104.8). Not ours. |
| SW courtyard structure | 8 | x −36…−33, y −112…−109, flat top 6.5–6.9, spread under 0.13 m, DEM 3.9 | **A real hard structure, not modelled.** It is outside both Smith Hall (x ≥ −30.4) and the auditorium OSM way (y ≥ −104.7). See defect 5. |
| No-return DSM cells | about 19 | e.g. (38,−55), (42,−55), (26,−56), (−62,−60) | Interpolated DSM next to trees and eaves. Not building. |

Without the 31 vegetation-free building-like cells I am unsure about (the SW structure plus about 23 Forbes forecourt cells), the tolerant IoU
is about 0.99. **Recommendation:** accept the 0.942 with a written waiver in NOTES, as long as defect 5 is either modelled or assigned to landscaping.

## Prioritized defects

### HIGH

**1. No entrance on the courtyard side, so the rotunda (now the main entrance and lobby) has no door.**
- **Where:**
  - `FAC_Rotunda_Lo_0…8`, centre (−4.8, −87.7), arc y −89…−98.7. The lower tier is all windows (sill 5.68, head 11.0) over a solid base to 5.2.
  - `FAC_BarS_Skin` and `FAC_LWS_Skin` / `FAC_LES_Skin`: no doors either.
  - `M_Auditorium` NW cut-out (x −38…−36, y −91.6…−95.5): an areaway with no stair.
- **Evidence:**
  - CMU Piper (Nov 2014): Phase 2 turned the rotunda (Hamburg Hall 1000) into "a grand entrance and lobby". The GBBN project describes the
    shared courtyard plaza between Hamburg and Smith.
  - The S oblique shows the rotunda base meeting the paved courtyard and the auditorium plaza.
  - In the sim a player walking the courtyard finds only sealed walls. The builder's open item ("courtyard entrances not visible") is a
    coverage gap, not evidence that there are no doors.
- **Fix:**
  - Replace the two or three rotunda bays facing the courtyard / plaza with a glazed entrance: a door set at about DEM 4.0–4.2 at the rotunda
    base, plus a short landing.
  - Check the bays facing south (bays 3–5, y ≈ −98) against any CMU / Heinz photo of the rotunda entrance (search "Teresa Heinz Rotunda entrance").
  - Add a stair from the courtyard grade (about 4.0) up to the plaza deck (6.4) in the NW cut-out or along the deck's east edge by the
    rotunda, where the lidar shows the drop.

### MEDIUM

**2. Rooftop plaza (auditorium deck) has no guardrail, furniture or plaza structure.**
- **Where:**
  - `M_Auditorium` top 6.40 and `M_Auditorium_UpperDeck` 7.20, x −38…−10, y −104…−89.
  - The open edges are the south edge (y −104, 2.4 m drop to the courtyard), the east edge facing the rotunda, and the 0.8 m step between the two decks.
- **Evidence:**
  - The W oblique (h 90) shows the deck in use, with tables, umbrellas, planters and a white trellis / shade structure near the rotunda.
  - NOTES §3 also lists pavers, a long central planter and planters at the rotunda edge.
- **Fix:**
  - Add a 1.07 m guard (glass or metal rail, `MAT_GlassRail` / `MAT_MetalPanel`) on every edge where the drop is more than 0.75 m.
  - Add 2–3 steps or a ramp between the decks.
  - Leave the furniture to landscaping, but model the fixed central planter as a low box.

**3. Auditorium walls in the wrong material.**
- **Where:** `M_Auditorium`, all side faces: `MAT_BuffBrick`, 2.4–3.2 m high, blank (render `sv_courtyard`).
- **Evidence:** GBBN describes the courtyard classroom as clad in manufactured concrete panels with a quarried-stone texture. The S oblique shows the deck edge as pale grey, not brick-coloured.
- **Fix:**
  - Give the walls a new `MAT_ConcretePanel` (about (0.62, 0.60, 0.56)) with panel joints, or at least a distinct material.
  - Check from any photo whether the south face is glazed (the classroom faces the courtyard).

**4. Forbes-face windows look too narrow and the L1 row too short.**
- **Where:** `FAC_BarN_L1_*`, `FAC_BarN_L2_*`, `FAC_BarN_L3_*` (u −35.4…18.4, pitch 4.5), and probably the `FAC_BarS_*` rows, which reuse the same rows.
- **Evidence:**
  - From 4800 Forbes (Nov 2024, h 182), with the bar face parallel to the image plane, the scale is about 18.5 px/m. I checked this against the
    model's own 8.9 m offset of the two portal-flanking columns.
  - The L1 windows measure about **2.6 × 3.8 m**, where the model has 2.0 × 3.0. The window/pitch ratio is about 0.55–0.6, against 0.44 in the model.
  - This is a single-pano measurement, accurate to about ±15 %.
- **Fix:**
  - Re-measure on a second pano, for example 4765 Forbes.
  - If it is confirmed, widen the Forbes windows to about 2.5 m and raise the L1 head to about 11.4 (sill 7.9).
  - Use the same proportions on the courtyard face, which the S oblique shows with the same window size.
- The portal measured close to the model:
  - arch about 4.2–4.4 m wide (model 4.8), springing about 12.3 (11.5), crown about 14.2 (13.9)
  - frontispiece about 10.5 m wide at its face (model 12.0)
  - Low priority. The 12 m width is lidar-derived, but only 1.3 m of the frontispiece projects past the eave, so it is weakly constrained.

**5. SW courtyard structure missing.**
- **Where:** x −36.5…−32.5, y −112.5…−108.5. Flat top 6.5–6.9, DEM 3.9, so it stands 2.6–3.0 m. It lies between the west wing (east face x ≈ −40.5) and Smith Hall's west end.
- **Evidence:** 8 lidar-only cells with flat returns (p10–p90 under 0.13 m). They are not vegetation and not a neighbour. Most likely it is the auditorium's egress stair or elevator head, or a mechanical / transformer enclosure.
- **Fix:** model it as a `MAT_ConcretePanel` box with a flat roof at 6.8. The builder notes it overshot the mask, so keep the plan inside x −36.5…−32.5, y −112.5…−108.5. Alternatively, hand it to landscaping explicitly in NOTES.

**6. East wing row count inconsistent.**
- **Where:** `FAC_EWW_Lo_*` / `FAC_EWW_Up_*` (courtyard face, x ≈ 31–33) and `FAC_EWE_Lo_0` / `FAC_EWE_Up_0` (x ≈ 45.8).
- **What:**
  - The facade pass built 2 rows of large windows (7.0–10.6 and 12.3–15.1) over 13 bays.
  - NOTES §2 (massing) records **4 window rows** on the east wing's courtyard face. The massing pass also estimated about 16 bays (4.0 m module) on the east face.
  - I could not re-check it: the E oblique and SV froze.
- **Fix:** before Integrate, the fix pass should open the east-path pano (Jun 2019) and Google 3D h 270. If there are 3 floors plus a basement, the lower tall window should become two rows, or a basement row should be added at about 5.0–6.2.

### LOW

**7. Roof colour too pale and grey, and no seams.**
- **What:** `MAT_CopperRoof` (0.30, 0.55, 0.47) linear displays as sRGB about (149, 195, 183).
- **Evidence:**
  - The satellite top-down and both obliques read a saturated patina teal, about sRGB (60–80, 140–150, 115–130), which is linear about (0.06, 0.27, 0.20).
  - The S oblique shows clear ribs running down the slope.
- **Fix:** darken the colour to about (0.08, 0.30, 0.22) linear. Add UVs (defect 8) and a seam stripe texture or normal map at a 0.45 m pitch, or a seam-line mesh on the visible slopes only.

**8. No UVs, and draw calls unmerged.**
- **What:** all 143 meshes have no UV layer, and the model is 294 object × material primitives. This is the same issue as Tepper defect 3.
- **Fix:** reuse the Tepper `fixes.py` box-projection pass (1 unit = 1 m) and the gltf-transform export flags (`--palette false --instance false --prune-attributes false`).

**9. Integration: OSM duplicate of the auditorium.**
- **What:** way/1569847701 (bottom 3.3, top 8.1) overlaps `M_Auditorium` / `M_Auditorium_UpperDeck`.
- **Fix:** Integrate must suppress it, as NOTES §5 says. This review only confirms the overlap.

**10. Small ground-contact nits.**
- **Basement window:**
  - `FAC_BarN_B_0`'s east end is 0.06 m below the DEM at (20.0, −68.3, 5.93), where the forecourt rises to 5.99.
  - Fix: either trim the last unit or drop a 0.3 m areaway well in front of it. The real basement windows sit behind planting.
- **Entrance screen:**
  - The bottom of `FAC_FrontN_EntranceScreen` (6.40) is 0.12 m below the portal landing (6.52).
  - It is hidden today, but check that the door threshold lines up with the landing.

**11. Material slot duplicate.** `M_NorthEntrance` has `MAT_Stone` in two slots. Merge them.

**12. Window `MAT_Glass` reflections.** In WORKBENCH some panes render near-white (for example the rotunda bay at (−8.2, −98.1) and the Forbes L1 panes left of the portal). This comes from roughness 0.08 / metallic 0.2. It is harmless in WORKBENCH, but check it in the app; if they glare, raise the roughness to about 0.2.

## What checked out
- **Plan, heights and roofs** match the lidar within a few cm, and there are no model-only cells. The wing, link, bar and rotunda layout matches the satellite top-down exactly, and the eave overhangs are consistent.
- **Forbes front:** 5 + 5 window columns plus 2 above the portal, 4 rows, and a basement band. The stone frontispiece has carved pier panels, a cornice and an attic, and holds the round-arched 2-storey portal with a glazed arched screen, revolving door, about 6 steps and handrails. The plaques and signs are where the Nov 2024 pano shows them.
- **West wall:** the arched lab windows with fanlights, the square windows above them, eave brackets, a downspout and the plinth all match. The deleted canopy is confirmed absent in Sep 2023 Street View.
- **Courtyard face of the bar and the rotunda tiers** match the S oblique, including the L3 row running continuously above the rotunda and the rotunda's pale flat roof with its cornice rim.
- **Model integrity:**
  - The ring ray test shows 3 back-facing first hits out of 27,682, all on bracket ends (`FAC_EWW_Brackets_0`, `FAC_WWE_Brackets_1`), which are invisible.
  - There are no coplanar different-material overlaps and no roof pinholes on a 0.25 m grid.
  - No part floats. The roof solids, vents and cornices rest on their supports.
  - Everything is in the `HAMBURG_HALL` child collections, and no stray REF objects are inside the model.
- 35,604 tris against a 60k budget.

## Limitations of this review
- Chrome froze on every Google 3D load except the S and W obliques, and on one Street View load. As a result, I did not check the N, E or diagonal obliques, or the east-path and east-wing-north Street View, against my renders. For those faces this review relies on the builder's cited imagery.
- I verified the east facade (defect 6) and the window proportions (defect 4) only partially. Both should be re-checked in the fix pass.

## Fixes after review

Pass 4, 2026-12-01. Every step is scripted and can be re-run:
`massing.py` → `facades.py` (now includes the pass-4 facade edits) → `src/fixes.py` (new; it clears and rebuilds `HAMBURG_HALL_FIXES` and makes its material/slot edits idempotently).

| # | Defect | What was done |
|---|---|---|
| 1 | No courtyard entrance (HIGH) | **Rotunda bays 5 and 6** face SSE/SE onto the open courtyard east of the rotunda. Each now has a glazed double-door set at grade (sill 4.31 / 4.32 = DEM + 0.15), door pulls, a glazed 3 × 3 transom up to the old head at 11.0, and a stone threshold landing 2.6 × 1.6 m. The base course is cut at the doors. **Plaza stair** in the NW cut-out (x −38.2…−36.0): 18 risers of 0.172 m and 0.29 m treads, rising south from the courtyard (4.10 at y −90.57) to the upper deck (7.20 at y −95.5). This matches the lidar surface there, which rises from 4.4 to 7.6 southward. It has a sloped guard on the open west side and a wall handrail. A concrete **filler** closes the void under the upper deck between the bar's skin and the auditorium (z 3.4–6.2); it was visible from the stair. |
| 2 | Plaza guard, step, planter | A 1.07 m metal guard (`MAT_MetalRail`: posts every 1.5 m or less, top rail, 2 intermediate rails, kick rail) runs on the lower deck's W, S, SE and E edges, on the upper deck's edge over the stair slot, and on the upper deck's 0.8 m south step. **5 steps** (0.16 m risers) join the two decks at x −26…−22, with rails on both cheeks. A **long planter**, 1.1 m wide and 0.6 m high (`MAT_ConcretePanel` with a `MAT_PlanterSoil` top), runs along the lower deck's SE and E edges, where the lidar band at about 8.3 shows planter plus shrubs. Furniture, umbrellas and the trellis are left to landscaping. |
| 3 | Auditorium cladding | `M_Auditorium` walls are now `MAT_ConcretePanel` (0.62, 0.60, 0.56), with panel joints on the exposed W, S, SE and E walls (`MAT_PanelJoint`: 15 vertical joints at 2.4 m spacing plus one horizontal joint at mid-height). **Not done:** whether the south face is glazed. No photo was available, so it stays solid. |
| 4 | Forbes windows | Bar L1–L3 on **both** the N and S faces are widened from 2.0 to **2.5 m**. The L1 head is raised from 10.90 to **11.40** (sill 7.90, height 3.50). This rests on the reviewer's single-pano measurement: the second-pano re-measure was not possible because Chrome froze again (see below). The portal is unchanged. |
| 5 | SW courtyard structure | `FIX_SW_CourtStructure`: a concrete box at x −36.5…−32.5, y −111.6…−108.5, from below grade to 6.8, with a 0.1 m stone coping to 6.9. The south edge was pulled in from −112.5 to −111.6 because the first build produced one model-only cell at (−36, −112), where the DSM is ground. |
| 6 | East-wing row count | **Not changed.** I tried the east-path Street View in Chrome (inside a render-lock burst), but the page froze on load, as it did for the reviewer. The facade pass's 2-row reading comes from looking at the Jun 2019 pano directly. The massing pass's "4 rows / 16 bays" was an aerial estimate. The direct street-level source is kept. **Still open:** check against Street View when Chrome is responsive. |
| 7 | Roof colour | `MAT_CopperRoof` → (0.08, 0.30, 0.22), roughness 0.55, metallic 0.3. **Not done:** seam texture. The app uses flat material colours, so there is nothing to texture. UVs now exist for it. |
| 8 | UVs / draw calls | Box-projected UVs (1 unit = 1 m) on all 99 mesh datablocks, using the same routine as Tepper `fixes.py`. The export uses the Tepper gltf-transform flags. After the join step the GLB has **18 draw calls** (14 meshes). |
| 9 | OSM duplicate | Integrate must hide **way/1569847701** (it is in `hideProcedural`). |
| 10 | Ground-contact nits | The Forbes basement row is raised to sill 6.15 / head 6.90, so its sill nose sits at 6.03 and clears the 5.99 forecourt. The entrance screen is raised 0.12 m (and shortened by 0.12 m), so its threshold sits on the 6.52 landing. |
| 11 | Duplicate slot | `M_NorthEntrance` slots are merged to a single `MAT_Stone`. |
| 12 | Glass glare | `MAT_Glass` roughness changed from 0.08 to 0.20. |

**Lidar check after the fixes** (`src/verify.py`):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.074 | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.243 | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| iou_lidar_tolerant | 0.944 | ≥ 0.97: **waived** |
| cells_lidar_only_beyond_1m | 272 | was 280 |

The SW structure accounts for the 8 recovered cells. The remaining 272 lidar-only cells are the reviewer's vegetation, shrub and low-point cells, the parked truck on the west lane, Smith Hall's north eave and interpolated no-return cells. None of them is building. The **waiver** follows the reviewer's recommendation: without them the tolerant IoU is about 0.99. model_max_z is 23.57 against a DSM maximum of 23.67.

**Visual check** (WORKBENCH, render lock held):
- The courtyard view toward the rotunda shows the two door sets with their landings next to the windowed bays, and the concrete-panel auditorium wall with its guard.
- The aerial view from the S shows the plaza guards, the steps between decks, the planter, the SW structure and the wider bar windows.
- The street-level view in the west passage shows the stair rising to the deck, with its guard and handrail.
- The Forbes front shows the wider and taller window rows and the portal unchanged.

**Export:**
- `public/models/hamburg_hall.glb`: **717 KB**, **18 draw calls** (14 meshes), **37,308 triangles**, 18 materials, TEXCOORD_0 on every primitive.
- The `.raw.glb` was deleted.
