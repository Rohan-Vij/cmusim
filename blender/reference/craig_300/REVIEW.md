# 300 S. Craig St. (`craig_300`, OSM way/34262288): independent fidelity review

Reviewer pass 3, 2026-12-09. I did not build this model and I changed nothing in it. The .blend was never saved. Every
check ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`, `os._exit`). The renders and
the Chrome session each held a `render-lock.mjs` slot (`craig_300`), released after each burst.
Model: `CRAIG_300` in `blender/craig_300.blend` (41 mesh objects, 12,320 tris, 9 materials), built by `src/massing.py` +
`src/facades.py`. CMU building (map code 3SC, CMU Police at 4551 Filmore St).

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run by me into `renders/review/verify.json` and `renders/review/stats.json`.
  The numbers match NOTES.
- A world-space audit of all 41 objects: bounds, materials, `cm_collide`, `text`, zero-area faces (none), smooth faces
  (none), massing closure and signed volume (all 12 massing objects closed, all positive), a small-face coplanar scan,
  and door sills against the bilinear DEM from `ref.json`.
- WORKBENCH renders in `renders/review/`: `top`, `obl_000`…`obl_315` (the heading is the camera's view direction),
  eye-level views `st_craig_ne`, `st_craig_tower`, `st_craig_front`, `st_craig_se`, `st_filmore`, `st_filmore_sw`,
  `st_west_lot`, `st_west_sw`, `st_winthrop`, `st_winthrop_ne` and `st_winthrop_nw` (re-shot under the tower), aerials
  `air_ne` and `air_sw`, and close-ups `cu_arcade`, `cu_tower_top`, `cu_coping` and `cu_coping2`.
- Google imagery, viewed only and never saved:
  - Google 3D top-down, and obliques looking W (from S Craig St), SE (from the NW) and NE (from the SW).
  - Street View Sep 2026 on S Craig St, frontal to the tower (pano `G6Frp…`, headings 268 and 285).
  - Street View Sep 2026 on S Craig St at the south block (`JoGzb…`, heading 262) and at the Craig / Filmore corner
    (`lK_a2…`, heading 305).
  - Street View Nov 2024 on Filmore St in front of the south block (`D9haK…`, headings 354, 315 and 40) and at the
    parking-lot corner (`BlhMV…`, heading 45).
  - User panos Apr 2024 (Daniel Klein): in the west arcade (both directions), on Winthrop St under the NW tower
    (headings 175 and 215), and at Craig / Winthrop (heading 235).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median 0.018 m, p95 0.19, bias −0.016. Model max 28.68 against DSM max 28.76. `cells_model_only_beyond_1m` 0. The IoU gate is missed (`iou_lidar_tolerant` 0.9324). NOTES' attribution of the 162 lidar-only cells holds in the imagery: Craig St street trees in planters, the white CMU shuttle van parked on Filmore (in the Nov 2024 pano), and dense overhead wires on Filmore and Winthrop. The only real misfits are the two fan curbs (defect 6). |
| Massing | 4 | Google 3D matches: two blocks, the north block's mansard on E/N/W, the south block's short mansard on S/E and parapets on W/N, the penthouse with its big boxed fan, the east tower, the west strip, the lean-to annex and the south-block RTU and hatch. Wrong: the NW stair tower is a brick shaft from grade on the Winthrop face with a glazed slot, but it is modelled as a box sitting behind the mansard (defect 1). |
| S Craig St (E) | 5 | Matches the Sep 2026 frontal pano bay for bay. North block south of the tower: 2 bays, 4 round-arched doors with lanterns under a canopy, and 2 dormers. North of the tower: 5 bays, 3 dormers, the round-logo shop window, a double door under the north canopy and the NE arched door. South block: 4 keystone-lintel pairs and a single, diamond panels, GG's corner storefront and short ground windows. The tower has its round-topped slot and a cast-stone band under a metal cap. Small misses are listed under LOW. |
| Filmore St (S, 4551 Filmore) | 3 | The materials, lintels, the 3-storey section, the mansard band, the corner storefront return, the poster window and the conduits are right. Wrong: the CMU Police entrance is missing (defect 2), and the window rhythm is 7 uniform pairs where the real face has blind bays, triples and singles (defect 3). |
| Winthrop St (N) | 3 | The segmental-arched ground windows, the two window rows, the dormer row, the door and the louvre all match the Apr 2024 user panos. The NW tower descending to grade with its slot is missing, and regular windows are modelled inside its width (defect 1). |
| West (arcade, annex, SB west) | 5 | The 8-arch arcade with dark interior, the lean-to annex (grey corrugated roof, roll-up door, hooded door), the south-block west pairs, the blank west-strip S wall and the parapet all match the Apr 2024 arcade panos and the Nov 2024 view from Filmore. NOTES' open question about the painted wall is now settled: the white wall with blue-framed windows in the Apr 2024 user photo is the neighbour on the north side of Winthrop St, not this building. The red brick is right. |
| Roofs | 4 | Standing seams, 21 arched dormers, penthouse corrugation and coping, the tower rim and the roof hatch are all right. Wrong: the north-block S-wall coping runs 2.5 m past the wall end and floats over the mansard (defect 4); the penthouse S face z-fights with the north-block S wall (defect 5). |
| Ground contact | 4 | Skins start at Z 5.70, below every DEM cell. Craig doors 6.25 against DEM 6.24–6.33; Filmore service door 6.45 against 6.41; annex doors 6.30–6.35 against 6.29; storefronts 6.30–6.35 against 6.22–6.28. Two small misses: the NE arched door sits 0.18 m above grade and the Winthrop door is 0.11 m buried (defect 7). |
| Model quality | 4 | 12,320 tris (≤ 60k), SHADOW 224 / 3000, COLLIDER 8,194 / 16,000, glass naming ok (`MAT_GlassDark`), 9 shared material names (pack regroups them to ≤ 8 meshes). No zero-area or smooth faces; the massing is closed with outward normals. Defects: one ~20 m² coplanar overlap (defect 5); the coplanar scan also found two tiny same-facing overlaps (`F_Tower_E_skin` / `F_Tower_E_detail` at the slot sill, and `F_SB_W_skin` / `F_Annex_S_skin` at the annex corner), both under 0.6 m². |
| Signs | 3 | `SIGN_1` "3\n0\n0" (the stacked numerals) is right. `SIGN_2` is a note, but the plaque reads "300 S. Craig St." in Sep 2026. `SIGN_4` WUSHILAND BOBA on the north canopy fascia is not confirmed by the imagery. The CMU Police badge sign on Filmore is missing (defects 2 and 8). |

## Lidar metrics (re-run, no waiver)

`roof_residual_median_abs` 0.018, `roof_residual_p95_abs` 0.19, `roof_bias_median` −0.016, `iou_lidar_tolerant` 0.9324,
`iou_lidar` 0.8698, `iou_osm` 0.8631, `cells_lidar_only_beyond_1m` 162, `cells_model_only_beyond_1m` 0,
`gate_missed` [iou], `targets_missed` [iou]. Worst cells (world x, y, model z, lidar z):
- (−320, 68) 28.15 / 28.68, (−319, 69) / (−319, 70) / (−319, 68) 28.15 / 28.53–28.59, and (−322, 71), (−323, 69),
  (−323, 70), (−321, 71) 28.15 / 28.46–28.57: the edges of `M_Fan_1`. The DSM fan top (28.68) covers about 0.4–0.6 m
  more than the box on its S, E and N sides (defect 6).
- (−325, 60) 28.15 / 28.49: east edge of `M_Fan_2` (defect 6).
- (−319, 53) 21.14 / 21.54 and (−320, 52) 21.12 / 21.43: the roof hatch on the south block (modelled at +0.6; the DSM
  shows +0.9). Accepted.
- (−335, 77), (−334, 67), (−305, 80) 23.5 / 23.8–23.9: north-block flat-roof cells about 1 m inside the mansard ridge
  (DSM edge smear). Accepted.

**The waiver is justified.** No cell is model-only. The lidar-only cells are trees, the parked shuttle van, and the
overhead lines and poles. All three are visible in the 2024–2026 Street View. The waiver string in NOTES ("Lidar fit")
can go into the manifest as written.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The NW stair tower is a brick shaft from grade on the Winthrop face, with a tall glazed slot. The model has only a box above the roof, set behind the mansard.**
- **Where:**
  - `M_Tower_NW`: massing.py `TOWER_NW = (-17.90, -10.40, 21.00, 24.95, 20.15)`, built from `NB_EAVE - 0.5`, so Z 19.55–26.55.
    Its N face is at v 24.95, world (−332.23, 80.10)..(−324.76, 80.83). The north wall is at v 25.65.
  - `F_NB_N_skin`: facades.py "NORTH BLOCK, WINTHROP ST" puts regular W2/W3 windows in bays u −11.6 and −14.8, and
    nearly −18.0, all inside the tower's width. `F_Mansard_detail` runs the north mansard in front of the tower.
  - Visible in `renders/review/st_winthrop.png` (a brick box behind the mansard at the right) and in
    `st_winthrop_nw.png` (regular windows over the door).
- **Evidence:**
  - Apr 2024 user panos on Winthrop St (headings 175 and 215) show a projecting brick shaft that rises from the
    sidewalk and breaks the mansard. Its cap has two pointed brick corner piers with a grey metal / glazed top between them.
  - A tall dark glazed slot runs up the shaft from about the 2nd-floor sill to above the eave, like the east tower.
  - The service door (`u −11.6`) is at its base, and a louvre is just west of it.
  - The Google 3D oblique from the NW shows the same: the shaft's face is flush with or proud of the wall, and the
    mansard stops on both sides of it.
- **Fix:**
  - Extend `M_Tower_NW` down to `Z_BASE` with its N face at the wall line (v 25.65, or 0.1–0.3 proud if Street View
    confirms). Keep the top at 20.15 h, which the lidar measured.
  - In `NB_N`, drop the W2/W3 windows of the bays inside u −17.9..−10.4. Add a glazed slot like the east tower's:
    about 1.0 m wide, from the W2 sill to about 1 m above the eave, `MAT_GlassDark` with `MAT_MullionDark` transoms.
    Place it off the shaft's centre if Street View shows it off-centre (the panos put it near the shaft's east edge).
  - Stop the north mansard and its seams at the shaft's sides (`seams(..., skip=...)`).
  - Re-check the two bays west of the tower: the Apr 2024 pano shows blank brick and a louvre there, not windows.
  - Re-run verify (the shaft is inside the lidar wall, so the IoU should not move).

**2. The CMU Police entrance on Filmore St (4551 Filmore) is missing.**
- **Where:**
  - `F_SB_S_skin` and `F_SB_S_detail`, the west end of the Filmore face, about u −17.4..−13.5.
  - World (−327.0, 31.5)..(−323.1, 31.9); DEM there is 6.92.
  - The model has a glazed window pair at `PAIRS_S[0] = −15.0` on all three rows, with short ground windows.
- **Evidence:**
  - Nov 2024 Street View on Filmore (`D9haK…`, headings 354 and 315) shows a pair of solid dark doors at grade near the
    west corner, each with a wall lantern, and the round CMU Police badge plaque beside them.
  - Above them the bay is **blind**: cast-stone lintels over recessed brick panels on both upper rows, with no glazing.
  - A single narrow window column comes next, then a dark vertical conduit, then the glazed groups.
  - CMU police cars are parked in the lot beside it (Nov 2024 view from the parking-lot corner).
- **Fix:**
  - Replace the westmost pair with two solid doors, about 0.95 m each, sills at DEM ≈ 6.95 (`door(..., glazed=False)`),
    plus two lanterns as on Craig St.
  - Make the two upper rows of that bay blind: keep the lintels and sills, and set the panel back 0.05 m in
    `MAT_BrickRed` with no glass.
  - Add `SIGN_5`: a round / square ≤ 48-tri plaque with the text `(CMU Police badge plaque)`. It is not legible, so it is
    a note. Or use "CARNEGIE MELLON UNIVERSITY POLICE" if a closer pano makes it legible.

**3. The Filmore window rhythm is 7 uniform pairs at 5.4 m. The real face has blind bays, close groups and evenly spaced singles.**
- **Where:**
  - `F_SB_S_skin` / `F_SB_S_detail`, facades.py `PAIRS_S = (-15.0, -9.6, -4.2, 1.2, 6.6, 12.0, 17.4)` and the single at u 21.0.
  - World (−327, 31.5)..(−287, 35.4). Visible in `renders/review/st_filmore.png`.
- **Evidence:** the Nov 2024 frontal pano (`D9haK…`, heading 354, fov ~110) and its 40° turn east.
  - Near the image centre, where distortion is smallest, the upper-row windows are evenly spaced singles: about 135–140
    px apart, three in a row. Pairs at 2.1 / 3.3 m would alternate about 1 : 1.6.
  - Toward the west there is a close group of three windows.
  - The west end bay and the Craig-corner bay (u ≈ 21) are blind lintel panels, not glazing. In the Sep 2026 corner
    pano `lK_a2…` the bay nearest the corner on Filmore shows lintels over blank brick on both rows.
  - Dark vertical conduits divide the groups (the model's three `MAT_MetalGrey` conduits read as light grey rails; the
    real ones are dark).
  - Several upper lintels sit about 0.6–0.8 m above the window head, with a lighter brick infill panel between (the old
    openings were taller).
- **Fix:**
  - Re-measure the column positions from `D9haK…`: project the lidar corners into the pano as the facade pass did on
    Craig St.
  - Rebuild `PAIRS_S` as an explicit list of (u, kind) with kind ∈ {window, blind}, and keep the cast-stone lintels on
    blind bays.
  - Make the u 21.0 column blind.
  - Change the conduit material to `MAT_MullionDark`.
  - Optional: raise the lintels to window head + 0.7 m with an infill strip (`MAT_BrickRed`) under them.

**4. The north-block S-wall coping runs 2.5 m past the end of the wall and floats over the mansard at the Craig St corner.**
- **Where:**
  - `F_Roofs`, facades.py line ~740: `gbox(RM, SB_W - 0.05, NB_E + 0.05, NB_S - 0.08, NB_S + 0.75, Z(NB_RIDGE) - 0.02, Z(NB_RIDGE) + 0.10, GREY)`.
  - The coping spans u −17.5..15.65 at Z 24.03–24.15. But at Z 24.05 the north block's east mansard is inset 2.45 m
    (ridge at u 13.15). So u 13.15..15.65, world (−298.95, 58.67)..(−296.46, 58.91), is a grey bar sticking out into the air.
  - Visible in `renders/review/cu_coping2.png` (the bar over the dormer at the junction) and `st_craig_ne.png` (the thin
    bar left of the tower).
- **Fix:** end the coping at `NB_E - MANS[2]` (u 13.15), or wrap it down the S-wall's sloped end.

**5. The penthouse S face z-fights with the north-block S wall.**
- **Where:**
  - `M_Penthouse` (`PH = (-17.95, 6.4, NB_S, 16.75, 21.75)`, base Z 23.2) has its S face on v 0.40 (`NB_S`).
  - `M_North`'s S wall is on the same plane, facing the same way, up to Z 24.05.
  - The overlap is u −17.45..6.4, Z 23.2–24.05, about 20 m². World (−329.4, 55.7)..(−305.7, 58.0).
  - It shows as stipple on the brick in `renders/review/cu_coping2.png`, and it would flicker in the sim over the
    south-block roof.
- **Fix:** in massing.py, start the penthouse S face 0.03 m north (`pv0 = NB_S + 0.03`). Or raise the penthouse base
  on its S side to `Z(NB_RIDGE)`. The ribs already start at `Z(NB_RIDGE) + 0.12`. Re-run facades.py so the penthouse
  ribs and coping follow.

### LOW

**6. The fan curbs are 0.4–0.6 m too small.**
- **Where:** `M_Fan_1` (FAN1 u −9.30..−5.95, v 11.80..14.55, world centre (−320.8, 69.4)) and `M_Fan_2` (FAN2 u
  −14.90..−13.05, v 3.60..4.75).
- **Evidence:** the verify worst cells listed above. Eight cells at +0.4..+0.53 m lie around Fan_1 on its S, E and N
  sides, and one lies on Fan_2's E side. In the Google 3D top-down, the boxed fan sits in a wider curb.
- **Fix:** FAN1 to about u −9.4..−5.5, v 11.4..15.0. FAN2 u1 to −12.6. Re-verify.

**7. Two doors miss grade by about 0.1–0.2 m.**
- **Where:**
  - The NE arched door (`door(WN, sv(23.85), …, GD=6.25)`, world (−298.2, 82.3)) has DEM 6.07, so it floats 0.18 m.
  - The Winthrop service door (`door(W, su(-11.6), …, 6.55)`, world (−326.1, 82.1)) has DEM 6.66, so it is buried 0.11 m.
- **Fix:** set the sills from the DEM (6.10 and 6.68). Or add a 0.18 m cast-stone step under the NE door.

**8. Sign wording.**
- **Where:** `SIGN_2` (tower, Z 8.05–8.30) and `SIGN_4` (north canopy fascia, world about (−296.2, 76.4)).
- **Evidence:**
  - The Sep 2026 pano `G6Frp…` (heading 285, fov 40) shows the dark plaque under the numerals reading
    "300 S. Craig St." in white.
  - Below the plaque is a cast-stone datestone, which reads like "1977" but is not certain.
  - Beside the plaque is a tall dark CMU directory panel with a red head.
  - In the same pano, the north canopy's fascia is plain grey. The only Wushiland marks are the round logo in the shop
    window and a yellow board by the NE door.
- **Fix:**
  - Set `SIGN_2.text = "300 S. Craig St."`.
  - Re-check `SIGN_4` against a frontal view of the canopy. If no lettering is found, turn it into a note
    (`(Wushiland Boba: round logo in the shop window)`).
  - Optionally add the datestone as a note panel.
  - For the integrator: `data/signs.json` could style `SIGN_1` as light metal numerals (the real "300" is silver, not
    brick colour). That is a shared file, so the lane must not edit it.

**9. The south block's Craig face has no brick pilasters, and its diamond panels are simplified.**
- **Where:** `F_SB_E_skin` / `F_SB_E_detail`, u 22.65, v −23.95..0.5.
- **Evidence:** in the Sep 2026 pano `JoGzb…` (heading 262), shallow brick pilasters divide the 5 bays full height,
  with a darker corbelled band under the cornice between them. Each diamond is a centre diamond inside a rhombus of 4
  dots; the model has one diamond and 2 squares.
- **Fix (optional):** add 0.05 m brick pilasters between bays (`MAT_BrickRed`, detail, `cm_collide = 0`) and two more
  dots per diamond.

**10. The first bay north of the east tower is a narrow window.**
- **Where:** `F_NB_E_N_skin`, v 11.9, world (−297.6, 70.4), on W2/W3.
- **Evidence:** the Sep 2026 frontal pano `G6Frp…`. The column next to the tower is about half the width of the other four.
- **Fix:** make the v 11.9 windows about 0.65 m wide, centred about 0.3 m closer to the tower.

## Notes for the export pass

- Fix defects 1–5, then re-run `hero.mjs verify` (expect IoU about 0.93, model-only cells 0), and `export` / `pack`
  with `--accept-iou` and the NOTES reason.
- I did not check whether the floor levels line up across the junction. In every pano the south block is much closer
  to the camera than the north block. NOTES' open point stands.

## Fixes after review

Export pass, 2026-12-09. All fixes are in `src/massing.py` and `src/facades.py` (pre-fix copies: `src/*_preexport.py.bak`),
re-run with `facades.py`. Check renders are in `renders/export/` (`winthrop_nw`, `tower_nw_air`, `filmore_w`, `filmore_e`,
`coping_ne`, `craig_front`).

| # | Defect | Fix |
|---|---|---|
| 1 | NW stair tower | `M_Tower_NW` now runs from `Z_BASE`, with its N face on the wall line (v 25.65); the top stays at h 20.15. On Winthrop its face is one brick skin to the top, with 0.1 m returns where it clears the mansard, a cast-stone band, and a metal rim round the flat top. A 1.0 m glazed slot (round top, five transoms) runs over the service door from the W2 sill to 1 m above the eave. The bays inside the shaft (u -11.6 / -14.8 / -18.0) have no windows. There is a louvre west of the door at the shaft's base, and the upper rows west of the shaft (u -21.2) are blank. The cornice dies into the shaft, and the mansard seams stop at its sides |
| 2 | CMU Police entrance | Westmost bay: two solid doors of 0.95 m (sill 6.95), two lanterns, and blind lintel panels (brick set back 0.05 m, sills and keystone lintels kept) on both upper rows. `SIGN_5` is a 10-triangle plaque with the note `(CMU Police badge plaque ...)` |
| 3 | Filmore rhythm | `COLS_S` is an explicit list: the 2 blind police columns, a narrow single (u -12.0), a close group of three (u -9.4 / -7.8 / -6.2), eight evenly spaced singles (u -2.5 .. 17.8 at 2.9 m), and a blind lintel bay at u 21.0. The ground has short windows under the windowed columns west of the service door. There are 3 dark (`MAT_MullionDark`) conduits at u -11.0 / -4.6 / 13.75. The positions come from the review's description of the Nov 2024 pano; I did not re-project them myself (±0.5 m). The raised lintels with infill strips (optional) were not done |
| 4 | Floating coping | The north-block S-wall coping now ends at u `NB_E - 2.45` (13.15), where the E mansard's ridge meets the wall |
| 5 | Penthouse z-fight | `M_Penthouse` is a profile prism. Its S face starts at h 17.63, the wall coping, and its underside follows the wall top's 0.8 m slope 0.02 m below it. It now shares only a 2 cm band with the brick wall, and the coping covers that band |
| 6 | Fan curbs | `FAN1` u -9.4..-5.5, v 11.4..15.0; `FAN2` u1 -12.6 |
| 7 | Door sills | NE arched door sill 6.10 (DEM 6.07); Winthrop service door sill 6.68 (DEM 6.66) |
| 8 | Signs | `SIGN_2` = "300 S. Craig St.". `SIGN_4` is now a note (the fascia is plain in Sep 2026). `SIGN_6` is a cast-stone datestone note under the plaque. `SIGN_1`'s light-metal styling is left to the integrator (`data/signs.json`) |
| 9 | SB Craig face | 4 brick pilasters (0.44 m wide, 0.05 m proud, detail) between the 5 bays; each diamond now sits in a rhombus of 4 dots |
| 10 | Narrow first column | The v 11.9 windows are now 0.65 m wide, centred at v 11.6 |

Not changed: the tower cap's pointed corner piers (defect 1 evidence) are simplified to a flat top with a rim.

Re-verify (`hero.mjs verify --accept-iou`): `iou_lidar_tolerant` 0.9324 (unchanged), roof median 0.018 m, p95 0.18 m,
bias -0.015, `cells_model_only_beyond_1m` 0, lidar-only 162, `gate_missed` [] with the waiver, `targets_missed` [iou].
The fan cells moved: one cell is now +0.33 m over (-320, 71), and two cells at its west edge are still 0.3 m under.
Stats: 12,051 triangles, SHADOW 232, COLLIDER 7,872 (not collapsed), glass naming ok. Pack (`--glass-id`): 385 kB, 8 meshes /
9 primitives, 12,001 tris, `ok: true`.
