# ANSYS Hall (2019): independent fidelity review

Reviewer pass 3, 2026-12-02. I reviewed the model only and changed nothing. The .blend was never saved. My probes and
renders ran from scratch scripts outside the repo, and every render and the Chrome session went through `render-lock.mjs`.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are the building grid G from NOTES.md
(TH = −15.5°). World (x, y) is given where it helps.
Model: `ANSYS_HALL` in `blender/ansys_hall.blend` (62 mesh objects, 5,362 tris, 8 materials), built by
`src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me. The output is identical to the facade pass's numbers.
- World-space scans of every model object:
  - coplanar faces facing the same way, from different objects, at ≤ 5 mm
  - a depth-fighting scan (Scaife's `offset_scan.py` pointed at `ANSYS_HALL`): rays cast backwards from every face,
    reporting a differently-coloured, same-facing face within 0.20 m behind glass or 0.06 m behind anything else
  - the bottom of every object against the DEM, signed volume of every massing solid, `SIGN_1` orientation
  - the baguette bands, the rail runs and the walkway slot widths
- DSM/DEM sampled on 1 m G grids over the stair, the walkway/deck band and the roof units.
- Blender WORKBENCH renders:
  - top-down (ortho 55 m) and 8 obliques (headings 0–315° every 45°, tilt 35°, 110 m, 35 mm, target G (−4, −350) z 16)
  - 11 eye-level / close views: court looking E, prow, prow entrance close-up, high bay + stair, ramp/stair, along
    the walkway looking E (eye 13.1), Mall deck looking S, deck looking N, deck from above (40 m), NW high (BCJ
    dusk viewpoint), roof, SW corner
  - 8 views with backface culling, which show no holes
- Bohlin Cywinski Jackson project page (viewed only, nothing saved): the daylight west elevation from the Maker
  Court, the dusk view from the NW over the stair and high bay, the top-floor lounge looking W, and the view
  down the Mall with the E face above Porter. The project text: "When walking across the elevated outdoor bridge,
  campus visitors catch glimpses of undergraduates assembling full-scale prototypes in the high bay below."
- Google Maps 3D (viewed only, nothing saved): top-down of the roof and deck.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof \|r\| median 0.03 m, p95 0.25 m, bias −0.02, 0 model-only cells, model max 30.0 against DSM 31.83 (Porter). Tolerant IoU 0.58 fails the gate; the waiver is justified (see below). The worst cells are a short roof unit, the missing deck bridge over the walkway and the planter fill (defects 2, 5, 6). |
| Massing | 3 | The 4-storey block, the prow step, the one-storey high bay under the Mall deck and the north box all match the lidar and the BCJ photos. But the court stair is cut short to a 1.4 m wall (defect 1) and the walkway slot narrows to 0.57 m with a solid wall where the high-bay glazing is (defect 2). |
| West facade (court) | 4 | Matches the BCJ court photo bay for bay: glazed high bay with an overhead door, buff box with two 2-storey slots over a glass ground storey, a full-height glass strip, the baguette bay with the entrance under it, and the buff block with the lettering and one tall slot at the SW corner; glass top storey wrapping the NW corner. Problems: the baguettes cover almost the whole of each floor (defect 4), the sign is oversized (defect 8) and the buff block's door is in the wrong place (defect 9). |
| North / east facades | 4 | N: buff panel with three tall slots over the deck and a glass top storey, as in the BCJ dusk photo. E: four tall slots and the glass top storey, as in the Mall photo. The eave is a heavy dark band where the photos show a thin roof plane with a light soffit (defect 7). |
| Decks, walkway, stair | 2 | Stair unreachable from the court (defect 1), walkway impassable and blind on its high-bay side, no bridge between the decks (defect 2), planter modelled as an empty 1.1 m pit (defect 5). The glass rails (1.07 m, rail tops 12.57 against lidar 12.6) and the deck levels are right. |
| Roofs | 4 | Membrane at 26.62, eave ring, E/S curbs by the Porter gap, the fenced equipment enclosure and its units match the Google top-down. Unit A is 1 m short, one fan stack is a box, and the vent caps are not where the lidar has them (defect 6). |
| Ground contact | 3 | Every massing block and skin reaches 1.1–4.4 m below the DEM and the west storefront and door sills sit at the 8.0 court grade. But the stair starts 1.47 m above the court (defect 1), and the high-bay / north-box glazing stops at 8.00, 2 cm above the DEM (defect 10). |
| Model quality (web) | 3 | 5,362 / 60k tris, SHADOW 296 / 3,000, COLLIDER 3,298 / 16,000. Glass naming ok (`MAT_Glass`, `MAT_GlassRail`). `SIGN_1` carries the real text and faces W (−u), 3 cm proud. No holes with backface culling, all 18 massing solids closed with positive volume. But 806 m² of glazing sits only 3–6 cm in front of opaque massing faces (defect 3). |

## Lidar metrics

`hero.mjs verify ansys_hall` (re-run 2026-12-02; identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.03 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.25 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.02 m | |
| iou_lidar (raw) | 0.522 | |
| iou_lidar_tolerant | **0.5816** | ≥ 0.97 ✘, gate 0.95 ✘ |
| iou_osm | 0.584 (the OSM outline is 5–7 m off the real west wall) | |
| cells lidar-only > 1 m | 705 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 30.0 / 31.83 | |

**IoU gate miss: I accept the waiver in NOTES.** I converted the `lidar_only_sample_xy` cells to G: (−113, −361) →
(−12.4, −378.1) and (−107, −357) → (−7.7, −372.6) are Porter's link strip (v' < −371.1); (−87, −347) → u 8.9 and
(−83, −345), (−80, −344) are Porter's terrace base; (−82, −317) → (5.7, −327.4) and (−79, −321) are Hamerschlag's
band north of v −329.8. All are modelled by the Porter and Hamerschlag heroes inside the 6 m buffer of the oversized
OSM outline. The export pass needs `--accept-iou` with the NOTES reason. Defects 2, 5 and 6 below remove the
worst ANSYS-owned roof cells.

## Prioritized defects

### HIGH

**1. The court stair starts 1.47 m above the court. Its foot is a sheer buff wall, so nobody can walk from the Maker
Court up to the walkway.**
- **Where:**
  - `M_Ramp` (u −18.5…−14.5, v −337.0…−333.0, wedge 9.40 → 11.40) and `F_Stair` (ten 0.2 m steps on top of it),
    foot at G (−18.5, −335), world (−107.4, −317.9).
  - The wedge's W face runs 6.74 → 9.40 over a court DEM of 7.93, so 1.47 m of wall shows (renders `court_e`,
    `highbay`, `ramp`). The player's climbable step is 0.36 m (`src/player/motor.ts` STEP).
- **Evidence:**
  - DSM along v −334…−338: grade 7.9–8.0 to u −21, then 8.3–9.0 at u −20, 9.2–9.8 at u −18, 10.2–10.7 at u −16,
    11.2 at u −15. The stair foot is at u ≈ −20.5 on grade, and the stair band is v ≈ −338.8…−333.5 (the DSM at
    v −333, u −19…−17 is already grade 8.0).
  - Both BCJ exterior photos show a wide granite stair rising straight from the court paving to the walkway level
    beside the north box, with handrails on both sides and wider seat-steps on its S side.
- **Fix** (`massing.py` + `facades.py`):
  - Rebuild `M_Ramp` / `F_Stair` as a stair from grade 8.0 at u −20.8 to 11.5 at u −14.5 over v −338.8…−333.5:
    19 risers of 0.184 m, treads 0.33 m (run 6.3 m). Start the wedge at the DEM, not at 9.4, and keep the bottom
    tread 0.1 m below grade.
  - Keep the cheek walls (`MAT_BuffBrick`) at the sides only, and the steel handrails on both sides.
  - Optional: on the S half (v −338.8…−336.5) use double-height seat steps (0.37 m × 0.66 m), as in the dusk photo.
  - Re-check: `F_Stair` / `M_Ramp` stay out of the high bay (u > −14.5) and the new run doesn't hit the court
    landscape spec (there is none for this court yet).

**2. The walkway narrows to 0.57 m and is closed on its high-bay side; the deck bridge over it is missing.**
- **Where:**
  - The slot between `M_DeckM` (S edge from G (−14.5, −336.4) to (0.3, −334.4)) and the walk glass
    `F_S_WalkGlass_Skin` at v −333.83. Clear width: 2.57 m at u −14.5, 1.58 m at u −7, 1.03 m at u −3, **0.57 m** at
    u 0.3, world (−91.1, −322.4). The player is 0.6 m wide, and both sides collide.
  - The S side of the walkway is `M_DeckM`'s solid `MAT_BuffBrick` face, 6.74 → 15.0 (render `walk_e`).
  - Worst verify cell: world (−90, −322) = G (−0.7, −334.3), model 11.50 against lidar **15.09**.
- **Evidence:**
  - DSM rows v −334…−336: the slot is open (11.4–12.5) from u −15 to about −4. At u −3.5…0.3 the deck level
    (14.5–15.1) spans the whole slot from v −336 to −333.8. That is a bridge at deck level joining `M_DeckM` to
    `M_DeckN`, with the walkway passing under it. East of u 1 the landing is open again (11.5–12.6).
  - BCJ text: visitors on the "elevated outdoor bridge" see into the high bay below. In the dusk photo, the
    walkway at the stair head runs between the north box's glass and the high bay's glazing. The model shows
    blank buff instead of glass.
- **Fix** (`massing.py` + `facades.py`):
  - Make the walkway a constant 2.6 m: v −336.4…−333.8 for u −14.5…0.3 (`M_Walk` top 11.5).
  - Cut `M_DeckM` back to a **slab** 14.40 → 15.00 over the parts the lidar shows as covered (the current wedge
    S of the slot), with no solid below it inside the walkway band. Add `M_Bridge`, u −3.5…0.3, v −336.4…−333.8,
    14.40 → 15.00, `MAT_Paving` top. That leaves 2.9 m headroom.
  - Extend the high bay `M_DeckS` (or a 0.3 m wall) to v −336.4, and give its N face along the walkway
    (u −14.5…0.3, 11.5 → 14.4) storefront glazing (`MAT_Glass`, mullions at ~1.5 m in `_MULLION_DETAIL`), set
    ≥ 0.25 m behind the face (see defect 3).
  - Move the slot rails to the new edges: rails along the open slot only (u −14.5…−3.5), plus rails on the bridge's
    W and E edges (u −3.5 and 0.3 across v −336.4…−333.8, at 15.0).
  - Re-run verify: cell G (−0.7, −334.3) should drop off the worst list, and the IoU is unchanged.
  - Collision walk: from the stair head (G (−14, −335), z 11.5), hold W eastward to u 6. It must reach the landing.

### MEDIUM

**3. About 806 m² of glazing sits only 3–6 cm in front of opaque massing faces. Windows will shimmer to buff at
range.**
- **Where** (offset scan; glass → the face behind it):
  - 0.06 m: `F_W_North_Skin` (185 m²), `F_N_Main_Skin` (165 m²), `F_W_Prow_Skin` (113 m²), `F_E_North_Skin`
    (99 m²), `F_E_South_Skin` (77 m²), `F_W_ProwStep_Skin` (20 m²), `F_S_Gap_Skin` (16 m²), all → `M_Main`
    `MAT_BuffBrick`. The skins sit on the lidar line and `M_Main` is inset 0.30 m, but the glass is 0.24 m deep in
    the reveal.
  - 0.03 m: `F_S_WalkGlass_Skin` (45 m²) → `M_DeckN`, `F_W_HighBay_Skin` (36 m²) → `M_DeckS`,
    `F_W_DeckNorth_Skin` (25 m²) → `M_DeckN`, `F_N_HighBay_Skin` (17 m²) → `M_DeckS`, `F_W_DeckMid_Skin` (7 m²)
    → `M_DeckM`. NOTES already flags that these faces were not inset.
  - Also 0.02 m: `F_W_Prow_Mullions` in front of `F_W_Prow_Baguettes` (4 m²). And 0.015 m: rail caps on the rail
    glass (5 m², same rail object).
- **Evidence:** the 24-bit depth step of the app's camera (near 0.1 m) is ≈ d²/1.68·10⁶ m, so 3 cm fights from
  ≈ 225 m and 6 cm from ≈ 320 m. The LOD shell keeps the same geometry. Scaife's and Margaret Morrison's reviews
  found the same problem.
- **Fix:**
  - Inset `M_Main` by 0.50 m instead of 0.30 m behind the skinned faces, or set the glass 0.10 m deep in the reveal
    instead of 0.24 m. Either way, all glass ends up ≥ 0.2 m in front of the core.
  - Inset `M_DeckS`, `M_DeckM` and `M_DeckN` by 0.3 m under their glazing (keep their tops on the lidar line), and
    close the cavity with the existing trims.
  - Re-run `offset_scan.py` until it reports 0 m² of glass within 0.20 m.

**4. The baguettes cover almost every floor of the prow bay. The real screen alternates baguette bands with clear
vision bands.**
- **Where:** `F_W_Prow_Baguettes`, u −16.83…−16.53, v −364.75…−359.55, world ≈ (−112.8, −344.4). The bars run
  continuously over 13.15–16.82, 17.65–21.32 and 22.15–25.82, plus the screen above the roof (26.77–27.80). The only
  gaps are 0.8 m at the slabs.
- **Evidence:** in the BCJ court photo the bay reads (top to bottom) as: screen above the roof; then on each of
  floors 4, 3 and 2 a clear glass band (≈ 1.5–1.8 m) with a baguette band (≈ 2–2.5 m) over it; then the clear
  ground-storey entrance. The model reads as two solid louvre panels (render `prow`).
- **Fix:** per floor (L2 12.7, L3 17.2, L4 21.7) keep baguettes only from FL + 2.1 m to the next slab, so the bands
  are ≈ 14.8–17.2, 19.3–21.7 and 23.8–26.0, and keep the roof screen. The mullion/transom grid stays. This also
  roughly halves the 540 baguette tris.

**5. The deck planter is an empty 1.1 m-deep pit.**
- **Where:** inside `M_DeckRimW` / `M_DeckRimE` / `M_DeckRimN`, u −12.3…−1.2, v −343.6…−338.6, centre world
  ≈ (−97.5, −326.5). The floor is `M_DeckS`'s 14.75 paving and the rim tops are 15.85 (render `deck_high`).
  Worst verify cells: G (−1.5, −338.7) and (−1.5, −339.7), model 14.75 against lidar 15.86 and 15.75.
- **Evidence:** the DSM inside the rim reads 15.6–15.9 on about half the cells (the rest 14.8–15.0). The Google
  top-down shows dense planting inside the frame, and NOTES calls it a planter.
- **Fix:** add `M_PlanterFill`, the rim's inner rectangle at 15.55, so the soil sits 0.3 m below the rim. Use a
  planting material (reuse an existing hero name such as `MAT_GreenRoof` or `MAT_Planting` if its colour fits, or
  `MAT_Paving` darkened). Optionally add a few 0.4–0.6 m shrub blobs (≤ 200 tris, `_PLANT_DETAIL`,
  `cm_collide = 0`). The rim must stay solid so it collides.

### LOW

**6. Roof units: Unit A is 1 m short, one fan stack is modelled as a box, and the vent caps are misplaced.**
- **Where and fix:**
  - `M_RoofUnitA` (u −3.0…0.6, v −368.3…−364.3, top 27.9): the lidar holds 27.8–28.0 out to u 1.6, and
    27.95–28.16 at u 0…2, v −363…−364. World cells (−97, −353) / (−97, −354) are 27.89 / 27.78 against 26.62. Extend
    the unit to u 1.6, or add `M_RoofUnitA2`, u 0.6…1.6, v −368.3…−363.0, top 27.95. Keep it inside the fence
    (`F_Roof_Fence` reaches u 1.14; move its E side to u 1.9).
  - `M_RoofBox1` (u −6.2…−4.8, v −362.3…−360.8, top 28.6): the lidar is 29.0 at G (−5, −361), and the Google
    top-down shows **three** round fans in a row on the N side of the enclosure. Make it a third fan stack like
    `M_FanB1`, centred (−5.5, −361.3), r 0.55, top 29.0. World ≈ (−101.7, −346.7).
  - `F_Roof_Vents`: one cap at G (3.17, −351.95) stands at 27.17 where the lidar is flat at 26.65. The lidar
    spikes are at G (−7.0, −353.0) at 27.08, (−7.0, −356.0) at 27.33 and (−7.5, −359.0) at 27.3–27.7. Move the caps
    there.

**7. The eave reads as a heavy dark band. In the photos it is a thin roof plane with a light soffit.**
- **Where:** `F_Roof_Eave`, 26.00–26.72, `MAT_MullionDark`, projecting 0.4 m (W) / 1.0 m (N).
- **Evidence:** in all three BCJ exteriors the roof over the glass top storey is a thin plane (≈ 0.25–0.3 m dark
  edge) with a pale, lit soffit, and it overhangs the glass storey visibly (≈ 1–1.5 m at the NW and NE corners).
- **Fix:** make the fascia 26.40–26.72 in `MAT_MullionDark`, and give the underside at 26.40 a light material
  (`MAT_MetalPanel`, or a new light soffit colour). Where the lidar allows it (N side: returns 23–25 north of the
  wall), keep the 1.0 m overhang. On the W side, check whether the glass top storey can step back 0.5 m behind
  u −15.25 rather than pushing the eave past the lidar line.

**8. `SIGN_1` is about 40 % wider than the real lettering.**
- **Where:** `SIGN_1`, 3.30 × 1.20 m, v −368.25…−364.95, z 11.25–12.45, world (−114.0, −348.8). Its face normal
  is −u (W) and it stands 3 cm proud. Both are correct.
- **Evidence:** in the BCJ court photo, the two-line "Carnegie Mellon University / ANSYS HALL" block starts at the
  curtain-wall edge of the buff block and spans just under half its width (≈ 2.3 m), at about 2nd-floor slab height.
  `text.ts` fits the wording to the panel width, so it will draw oversized.
- **Fix:** make the panel 2.4 × 0.9 m at v −367.35…−364.95 (flush with the N edge of the buff block), z 11.7–12.6,
  and keep the text. The integrate step still needs the dark-letter style in `data/signs.json` (NOTES).

**9. The buff block's ground-storey door is directly under the sign. The real one is a small door near the SW
corner, and the main entrance is under the baguette bay.**
- **Where:** the glazed double door with transom in `F_W_Prow_Skin` at about v −366, under `SIGN_1` (render
  `prow_close`).
- **Evidence:** in the BCJ court photo, the buff block's ground storey is solid except for one single door toward
  its S end. The glazed entrance doors are in the curtain-wall bay under the baguettes, which the model already has.
- **Fix:** replace the double door with buff wall, and add a single 1.0 × 2.3 m door at about v −368.0 (sill at the
  DEM, ≈ 8.0).

**10. Small details on the high bay and north box.**
- `F_W_HighBay_Skin`, `F_W_DeckMid_Skin` and `F_W_DeckNorth_Skin` (and their mullions) stop at 8.00, while the
  court DEM is 7.98–8.03. A hairline of sky or massing can show at the foot. Run the glass down to 7.85.
- The high-bay overhead door is a flat `MAT_MetalPanel` panel (render `highbay`). In the BCJ photo it is a
  glazed sectional door with dark frames. Use `MAT_Glass` panels with `MAT_MullionDark` rails.
- In the dusk photo the north box (`M_DeckN`) has glass doors at court level on its W face, which the model's
  plain storefront lacks. This is cosmetic.

## Not defects (checked)

- Ground contact of the massing and skins: `M_Main` bottom 6.74, 1.2–4.4 m below the DEM. The high bay, decks,
  walkway and ramp are 1.1–2.3 m below, and the E/S skins on the Porter gap 3.6–4.4 m below. Nothing floats.
- West storefront and entrance sills sit at 8.0 on a 7.93–8.03 court (renders `court_e`, `prow_close`).
- Backface-culled views (4 obliques, court, deck, walkway, Mall) show no holes or flipped faces. All 18 massing
  solids have positive signed volume. The negative values on open skins (`F_N_Main_Skin` etc.) only reflect the
  origin side.
- Coplanar same-facing faces ≤ 5 mm exist only between `F_Stair` and `M_Ramp` (same `MAT_Paving` /
  `MAT_BuffBrick`) and between `M_ParapetE` and `M_ParapetS` (same `MAT_MetalPanel`). Same material means no
  visible fighting, and defect 1 rebuilds the stair anyway.
- Bay composition of the W face against the BCJ court photo: the two 2-storey slots at ≈ 31 % / 70 % of the buff
  box, the full-height glass strip, the baguette bay rising above the roof, the lettering on the buff block, and
  the single tall slot at the SW corner all match. So do the N face's three slots under the glass top storey (BCJ
  dusk photo), the four E slots (Mall photo), and the glass lounge wrapping the NW corner (interior photo looking W
  with Hamerschlag on the right).
- Rails: glass, 1.07 m, on the deck W/E edges, the slot, the landing (rail tops 12.57 against lidar 12.6) and the
  stair well. Nothing runs along the deck's N edge against Hamerschlag's terrace. `_DETAIL` objects carry
  `cm_collide = 0` and `SIGN_1` carries `text`.
- Materials: 8, glass named correctly, and `MAT_BuffBrick` reuses Posner's name. The buff (0.78, 0.68, 0.53) and
  the warm-grey baguettes (0.60, 0.57, 0.52) read right against the photos.
- The Porter link strip south of v −370.9 and Porter's terrace east of u 7.3 stay with the Porter hero, as NOTES
  states.

## Fixes after review (export pass, 2026-12-02)

All fixes are in the re-runnable `src/massing.py` + `src/facades.py` (facades re-runs massing in-process and saves).
New read-only checks: `src/offset_scan.py` (Scaife's depth-fighting scan pointed at `ANSYS_HALL`) and
`src/walk_check.py` (floor / clear-width walk over the colliding geometry). Every mesh keeps box-projected UVs (1 unit = 1 m).

| # | Defect | Fix |
|---|---|---|
| 1 | Stair starts 1.47 m above the court | `M_Ramp` is now a solid stair: 19 risers of 0.184 m, 0.326 m treads, from grade 8.0 at u -20.8 to the walkway (11.5) at u -14.6, over v -338.8..-333.8, paving treads/risers, buff cheek faces down to the footing. The old wedge and `F_Stair` are gone. Steel handrails run on both sides along the nosings. |
| 2 | Walkway narrows to 0.57 m, blind S side, no bridge | The walkway is a constant 2.6 m (v -336.4..-333.8) from u -14.6 to the landing, and the landing now runs to the high-bay glass (v -337.8; this closes a 0.6 m pit). `M_DeckM` is the solid strip south of it. New `M_DeckSlab` (14.4-15.0) keeps the lidar's slanted deck edge as an overhang, and new `M_Bridge` (u -3.5..0.3, 14.4-15.0) spans the slot. Both sides of the walkway are glazed (`F_S_WalkGlass`, new `F_N_WalkGlass`, 11.5 -> 14.4). Deck rails run along the open slot (slanted S edge, N edge), across the bridge's W edge, and in one run along the deck/bridge E edge. |
| 3 | 806 m² of glass 3-6 cm in front of the core | Main-block glass now sits 8 cm into its reveal (`GW` -0.08), 0.22 m in front of `M_Main` (inset 0.30). The mullions moved with it and stay 0.10 m in front of the glass. Deck-block glazing stays on the lidar line, the deck blocks behind it are inset 0.30 m (`M_DeckS`, `M_DeckM`, `M_DeckN`, `M_DeckSlab`; `M_DeckS` is split so that `M_DeckSE` insets its landing face). Flush fascias, the slab/bridge and end caps close the cavities. The baguette carriers no longer overlap the bars, rail glass is one pane per bay with none behind a post, and the parapet bottoms moved up clear of the 26.40 glass heads. **`offset_scan.py`: glass within 0.20 m = 0.0 m²**; opaque within 0.06 m = 0.2 m² (rail post ends only). |
| 4 | Baguettes cover whole floors | Bands only from FL + 2.1 m to the next slab: 14.8-17.15, 19.3-21.65, 23.8-26.3, with clear vision bands below each, plus the roof screen. 370 baguette tris (was 540). |
| 5 | Planter is an empty pit | `M_PlanterFill` (`MAT_GreenRoof`) fills the rim. **I deviated from the 15.55 in the review.** The 1 m DSM inside the rim (u -12..-2, v -343..-339) is 14.8-15.0 on ~90 % of cells: 15.6-15.9 is the rim itself. A 15.55 fill made 9 new worst cells (+0.7 m), so the bed is at 14.90. Five low shrubs (`F_Deck_Shrubs`, `_PLANT_DETAIL`, no collision) sit on the 15.4-16.1 spikes. |
| 6 | Roof units | `M_RoofUnitA2` (u 0.6..1.6, 27.95), with the fence E side moved to u 1.9. `M_RoofBox1` is replaced by a third fan stack `M_FanB3` (r 0.55, 29.0, standing on the roof). The vent cap at (3.17, -351.95) is removed, and caps are added on the lidar spikes (-7, -353), (-7, -356), (-7.5, -359). |
| 7 | Heavy eave band | The eave is a 26.40-26.72 dark fascia with a pale `MAT_MetalPanel` soffit, and the glass top storey runs up to the soffit (TOP1 26.40). Overhangs are unchanged (N 1.0 m, W 0.4 m). |
| 8 | Sign oversized | `SIGN_1` is 2.4 × 0.9 m at v -364.95..-367.35, z 11.7-12.6, with the same text. The integrate step still adds the dark-letter style to `data/signs.json` (see NOTES / manifest note). |
| 9 | Door under the sign | The buff block's ground storey is solid apart from a single 1.0 × 2.3 m door at v ~-368 (sill 8.0). |
| 10 | High bay / north box details | The high-bay, deck-mid and north-box glass now runs down to 7.85. The overhead door is glazed sections: dark jambs and head, five rails, three stiles over the glass. The north box already had its court door pair; no change. |

Checks after the fixes:
- `hero.mjs verify` (with `--accept-iou`, reason as in NOTES): roof |r| median **0.03 m**, p95 **0.19 m** (0.25 before),
  bias -0.02, model-only cells > 1 m **0**, tolerant IoU 0.5826 (waived). The bridge cell (-90, -322) and the unit A cells
  (-97, -353/-354) are off the worst list. The worst cells now are rim-edge misregistration (±1 m, rim cells half on the
  deck) and small roof returns.
- `walk_check.py`: court (8.0) -> stair -> walkway -> landing (u 6): worst floor step **0.184 m** (player STEP 0.36),
  minimum clear width **2.60 m**, 0 failures.
- `hero.mjs stats`: 5,566 tris, 9 materials (adds `MAT_GreenRoof`), SHADOW 516 / 3,000, COLLIDER 3,638 / 16,000
  (no collapse), glass naming ok.
- Pack (`--glass-id`): **189.3 kB, 8 meshes, 9 primitives, 5,556 tris**, ok.
- WORKBENCH check renders (render lock held): the stair from the court, along the walkway looking E (glass both sides,
  slab overhang, bridge), the prow (baguette bands, small sign, single door), the deck from above (planter, slab edge,
  bridge, rails), the NW high view, and the roof enclosure (three fans, unit A2, vents).
