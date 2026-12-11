# The Atrium: independent fidelity review

**Round 1**, 2026-12-11. I did not build this model and changed nothing in the .blend. Every probe ran in Blender `-b`
without saving. The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `the_atrium`).

Plan frame from NOTES.md (TH 5.5°): `u = x cos + y sin` (E, along Filmore St), `v = −x sin + y cos` (N). Model:
`THE_ATRIUM` in `blender/the_atrium.blend`, 65 mesh objects, 29,482 tris, 8 materials, `SIGN_1..3`.

**Identity.** Confirmed from imagery. Street View (Nov 2024, 307 S Dithridge St) shows raised light capitals
"…TRIUM" on the street-line brick band, with "307" plaques on both piers. The Google place card for 307 S Dithridge
also reads "Atrium Condominium". It is a private condominium, so the manifest needs `cmu:false`.

Evidence used:
- `hero.mjs stats` (ok) and `hero.mjs verify`, re-run now without a waiver. It exits 2 on the IoU gate, the same as
  the builder's run, so `hero/verify.json` still shows `ok:false` with identical metrics. Export has to pass
  `--accept-iou` (see the lidar section).
- `renders/review/audit.py` → `audit.txt`: object extents, degenerate faces, non-manifold edges, buried glass and
  `SIGN_` panels.
- `renders/review/collider_walk.py` → `collider_walk.txt`: builds `COLLIDER_THE_ATRIUM` in memory with
  `kit.proxies.build_all`, then profiles floor height, rises and head clearance, and casts rays at 0.2, 0.5, 1.0 and
  1.7 m along walk lines to all 9 ground-floor doors and openings, plus a line along the court.
- `renders/review/multi.py`, WORKBENCH renders in `renders/review/`:
  - `top`, `obl000…obl315`
  - `w_front`, `sw_corner`, `s_front`, `se_corner`, `e_front`, `ne_corner`, `n_front`, `nw_corner`
  - `entrance`, `lobby`, `court_n`, `court_s`, `svc_door`, `garage`, `n_doors`, `ewing`, `balc`, `roof`, `atrium`
- Google Maps, viewed only and nothing saved:
  - satellite top-down;
  - 3D obliques from the W (90h), S (354.5h) and N (174.5h).
- Street View, viewed only:
  - Nov 2024, S Dithridge pano uFmbvPA at headings 84.5 and 115 (the band, the piers, the loggia, drive B and the S wing end);
  - Nov 2024, 4536 Filmore St at heading 354.5 (the S face, centre);
  - Nov 2024, 4556 Filmore St at heading 305 (the SE corner, the garage, the E wing and the E face);
  - Nov 2024, 4541 Winthrop St at heading 200 (the N face, W half).

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.08 m, p95 0.43 m, bias −0.06, 0 model-only cells. Model max 40.57 against a DSM max of 40.8 (penthouse coping). The tolerant IoU of 0.892 misses only because of lidar-only cells outside the walls. I re-ran `src/iou_cells.py`: 465 cells, 438 of them outside the outline (Winthrop 251, Dithridge 126, Filmore 61: street trees and kerbside vans), 27 in the recess and lintel. With those masked the IoU is 0.991. |
| Massing | 4 | The U-shaped plan with its 4.4 m W recess, the hipped atrium curb with 3 E–W A-frame glazed ridges, the brick penthouse over the S ridge, the low annex and the one-storey E wing all match the top-down and the obliques. The SE "stair bulkhead" is a mechanical unit, and the N curb box is a 4-fan condenser (defect 6). |
| West front (S Dithridge, main) | 4 | Matches Street View: the thick brick band at the street line, the "…TRIUM" lettering over drive B next to the S pier, two piers each with a "307" plaque, the planter loggia, dark drive openings both sides, full-width brick-fronted balconies with rails on both wing ends (7 rows, none on floor 2), and balconies on the N half of the recessed face. Miss: floor 2 of each wing end has 5 wide sliders in the model, but Street View shows 2 tall narrow windows (defect 3). |
| South front (Filmore St) | 3 | Rows are right: 8 window rows over the ground floor, the same count in the S oblique. Stack extents and the garage at the E end are right too. But the balcony stacks are modelled as uniform rows of 4 and 3 units on every floor. The real stacks are staggered: projecting balconies alternate position floor by floor, with recessed dark voids between (defect 1). The ground floor is also blank brick, where the W half has a row of small high windows (defect 2). |
| North front (Winthrop St) | 3 | Doors at u −369.0 and −397.6 match Street View (bearing check ±0.3 m), and the balcony stack extents match the lidar. The stacks have the same staggered pattern in Street View 4541 as the S face (defect 1). |
| East front | 3 | The punched-window rhythm and the one-storey E wing with its S door match 4556 Filmore. The E face's vertical columns of recessed balcony voids are not modelled; NOTES says so (defect 5). |
| Roofs | 4 | The membrane, parapet coping, curb, A-frames, penthouse, annex and vents are all in the right places. The glazing bars are dark bronze, but the top-down shows light (white/aluminium) frames dividing about 11 panes per slope; the model has ~19 dark bars (defect 7). Rust staining is not modelled (acceptable). |
| Entrances & street | 5 | All 9 ground-level doors and openings are on grade, with a maximum collider rise of 0.08 m (threshold lips) and no blocking rail. Every walk line stops at its door plane (lobby at u −396.62 against the door at −396.6). Head clearance under the band is 2.06–2.23 m, above the player's 1.8 m. The planters collide (detail that stands out). They leave a clear 2.0 m path on the lobby axis (v 85.86…87.84), and the court is walkable end to end at u −398 with no ray hits. The steel door on the S wing at v 67.2 sits 0.03 m over grade. |
| Ground contact | 5 | Skins run 0.3 m or more under the DEM, and no glass face is below grade (audit BURIED: 0). Pier bases and planters sit on the DEM, and door sills are at grade + 0.02–0.08. |
| Model quality (web) | 4 | 29,482 / 60k tris, 8 materials, one primitive each. Glass naming: `MAT_GlassDark` and `MAT_AtriumGlass`. 0 degenerate faces, and all 16 massing volumes are closed. SHADOW 272 / 3,000. COLLIDER 13,071 / 16,000, so there is headroom for defect 1. The window glass sits 0.02 m in front of the massing wall; that is fine at street range, but a possible far-distance flicker source (low, defect 9). |
| Signage | 4 | `SIGN_1` "The ATRIUM" (10 tris), and `SIGN_2` and `SIGN_3` "307" (10 tris each), sit at the right places and heights (lettering centre ≈ 2.7 m above the sidewalk, plaques ≈ 1.4 m). There is no style entry yet: the real letters are raised light capitals on brick (defect 8). |

## Lidar metrics (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.8923 | ≥ 0.97 ✘ (gate 0.95 ✘; waive with `--accept-iou`, reason below) |
| roof_residual_median_abs | 0.08 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.431 m | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| cells_lidar_only_beyond_1m | 363 | every one outside the walls (see the scale row); masked IoU 0.991 |

Suggested waiver text: "Lidar-only cells are street-tree canopy over Winthrop/S Dithridge/Filmore and kerbside vans
in the 6 m buffer (OSM outline offset ~2 m N / 2.6 m E); with cells outside the building masked the tolerant IoU is
0.991 (src/iou_cells.py)". The worst cells are parapet-edge DSM smear (+0.6–0.9 m at the coping) plus one cell on the
annex (37.23 against 38.05). That cell is the z 38.0 duct line NOTES mentions.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The S and N balcony stacks are uniform, but the real ones are staggered (alternating projecting balconies with
recessed voids).**
- **Where:** `facades.py` `stack(WS, -391.5, -377.5, 0.70, units=4)`, `stack(WS, -361.0, -350.0, 0.70, units=3)`,
  `stack(WN, -391.5, -377.5, 0.85, units=4)`, `stack(WN, -364.0, -349.0, 0.85, units=4)`. Objects
  `F_Main_S0_skin` / `_detail` and `F_Main_N2_skin` / `_detail` (floors 12.75…29.85).
- **Evidence:**
  - Street View 4556 Filmore (heading 305) shows the E stack on the S face as a clear zigzag. Each floor has a
    projecting balcony in one of two columns, swapping column floor by floor.
  - 4536 Filmore (heading 354.5, about 6 m from the wall at u −365) shows the same at u −361…−350. One floor has
    projecting slabs at the outer positions, the next floor one slab between them, and the floor above that repeats
    the first. The bays that do not project read as dark recessed balconies.
  - The S 3D oblique shows the checkerboard on both stacks, and Winthrop 4541 shows it on the N stacks.
  - The lidar gives the stacks' outer extent (v 63.5 / 111.0) but cannot tell this apart.
- **Fix:** in `stack()`, add a `stagger=True` mode for the S and N stacks:
  - Split each stack into a module of half-width bays, 2 × units.
  - On even floors build `balcony()` on bays 0, 2, 4…; on odd floors build it on bays 1, 3, 5….
  - On the bays that do not project, cut a recessed void instead: a hole in the skin from floor to floor + 2.4,
    1.2 m deep, with a `MAT_DarkBronze` back plane, a concrete slab and soffit at the floor line, and the same rail at
    floor + 1.05 on the wall plane.
  - Keep the patio door at the back of each.

  This reduces the projecting geometry, so the collider (13,071 / 16,000) stays in budget. Check the lidar again: the
  rail-top returns should still fall inside the stack extent.

**2. The S face ground floor is blank brick, but its W half has a row of small high windows, and the E part has open
bays.**
- **Where:** `F_Main_S0_skin`, z 7.05–9.9, u −392…−360. Only the `louvre(WS, …)` at u −385 / −371, the steel door
  at −353.4 and the garage door are modelled.
- **Evidence:**
  - The S 3D oblique shows a 9th, lower row of small horizontal windows under the 8 full rows. There are 4 to 5 of
    them, at roughly u −390…−377.
  - In 4536 Filmore, wide windows sit at about 1.6–2.4 m above the sidewalk at u ≈ −371…−369. One louvre is low
    (0.2–1.2 m) at u ≈ −366, not at −371.
  - At u ≈ −362…−358 there are recessed openings with guard rails and a car visible inside, which reads as open
    parking bays under the E stack.
- **Fix:**
  - Add `window(WS, sc, 1.20, (zg + 1.6, zg + 2.4))` (zg = local grade) at a ~3 m pitch from u −390 to −369.
  - Move the W louvre to u −366 at grade + 0.2…1.2.
  - Add two `void()` openings at u −363.0…−360.8 and −359.8…−357.6, grade to grade + 2.3, each with a
    `MAT_DarkBronze` rail at grade + 1.0 in `_WINDOW_DETAIL`.
  - Re-check them against 4536 Filmore at heading 20–40 before committing the E bays. They may be the garage approach
    rather than parking bays.

### LOW

**3. Floor 2 of each W wing end has 5 wide sliders; Street View shows 2 tall narrow windows.**
- **Where:** `WW_S` and `WW_N` (`F_Main_W7_skin`, `F_Main_W3_skin`) row `ROWS[0]` (10.65–12.05). The two explicit 0.95 m
  windows are joined by 3 more from `auto_windows`, because `auto_windows` runs over every main wall after the
  explicit placement. See `svc_door.png` and `w_front.png`.
- **Evidence:** uFmbvPA at heading 115 shows two vertical double-casement windows on the S wing end's floor 2, at
  about ¼ and ½ of the 11.5 m face. Each is ≈0.8 × 1.5 m, and there is plain brick to the SW corner. The same pano at
  heading 84.5 shows the N wing end with the same pair.
- **Fix:** exclude `WW_S` and `WW_N` from the `auto_windows` pass on `ROWS[0]`. Make the explicit pair `window(W, x,
  0.80, (10.55, 12.05))` at s ≈ L/2 − 2.0 and L/2 + 1.0, measured from the recess side. Look at one more pano for the
  N wing before mirroring.

**4. The pier lamps are low (0.9–1.2 m above grade).**
- **Where:** `F_Entrance_detail`, the `gbox(EU1, EU1 + 0.16, …, 8.30, 8.60, BRONZE …)` on the court face of each pier.
- **Evidence:** in uFmbvPA at heading 84.5, the only fixtures on the N pier are near its top, ≈ 2.0 m above the
  sidewalk. The wall sconces at the lobby doors (zl + 2.0) are right.
- **Fix:** raise the pier lamps to grade + 1.9…2.15 (≈ 9.3–9.55, just under the 9.60 soffit), or drop them if a
  closer pano shows none.

**5. The E face's recessed balcony columns are missing.**
- **Where:** `F_Main_E1_skin`, u −343.62, v 64.3…110.2, floors 3–9.
- **Evidence:** 4556 Filmore (heading 305) shows vertical columns of dark recessed balcony voids, staggered, in the
  middle of the E face. The rest of the face is punched windows.
- **Fix:** with the same recessed-void helper as defect 1, add 2 columns at v ≈ 80 and ≈ 95 (confirm against an E
  pano from the MSE lot): floor to floor + 2.4, 1.2 m wide, 1.0 m deep, with a rail at floor + 1.05. Remove the
  auto windows that clash.

**6. Two rooftop units are modelled as plain boxes; one of them is the wrong kind of object.**
- **Where:** `M_StairSE` (u −366.2…−361.4, v 69.8…71.0, top 39.0) and `M_StairSE_N` are brick, with a steel door from
  `door(W, …)` on the S face. `M_CurbBoxN` (u −373.6…−367.9, v 99.0…101.8) is a plain metal box.
- **Evidence:** the satellite top-down shows the SE item as a grey mechanical unit with two large round fan grilles
  on top, not a brick bulkhead. The N box is a grey condenser with 4 round fans.
- **Fix:**
  - Change the wall material of `M_StairSE` and `M_StairSE_N` to `MAT_MetalPanel` and drop their roof door. The lidar
    height stays.
  - In `F_Roof_detail`, add 2 fan discs (8-gon, r 0.8 m, `MAT_DarkBronze`, 0.05 m proud) on the StairSE top, and 4
    discs (r 0.6 m) on `M_CurbBoxN`.

**7. The atrium glazing bars are dark, and their module is too fine.**
- **Where:** `F_Roof_detail` glazing bars, `nb = int((SKY_U1 − SKY_U0) / 1.2)` (19 panes), `BRONZE`.
- **Evidence:** the top-down and the W oblique show light aluminium/white frames and about 11 panes per slope over
  the 23.3 m ridge (≈ 2.1 m module), with a light ridge cap.
- **Fix:** use `nb = 11`, and put the bars, eave rails and ridge cap on `MAT_MetalPanel`, which is already one of the
  8 materials.

**8. There is no sign style for the_atrium.**
- **Where:** `data/signs.json` → `heroes.the_atrium` is missing. Lanes don't edit this shared file, so it goes with
  integration.
- **Evidence:** the real lettering is applied raised capitals in light grey/silver serif on the brick band, about
  0.3 m high, with no background panel. The 307 plaques are dark figures on light stone.
- **Fix:** at integration, add the entries below.
  - `SIGN_1`: `{"style": {"font": "serif", "colour": "#d8d6cf", "background": "none", "effect": "raised", "align": "center"}}`.
  - `SIGN_2` and `SIGN_3`: `{"style": {"font": "serif", "colour": "#2b2622", "background": "#c9c3b5"}}`.
  - Optionally make the text `"^The\nATRIUM"`, or leave it as is if a closer pano shows "The" inline.

**9. The window glass is only 0.02 m in front of the massing wall.**
- **Where:** `G_W = 0.02` in `facades.py`. Every window glass quad faces the brick massing face 2 cm behind it.
- **Risk:** depth precision at long range (Cathedral of Learning views at 500 m and more) can let the brick show
  through the dark glass. Back faces are culled, and the massing face points the same way, so it is visible.
- **Fix:** none is needed if the runtime uses a log or reversed depth buffer; otherwise set `G_W = 0.04`, which still
  leaves a 6 cm reveal to the skin at 0.10.

## Notes for the export pass

- Run `hero.mjs verify the_atrium --accept-iou "<reason above>"` before export. The current verify.json is `ok:false`
  because I re-ran it without the waiver, the same as the builder's last run.
- Landscape hand-off (no change): street trees on all three streets (one crown in front of the S pier), the curved
  white stone bench/planter ledge behind the loggia pots (visible in uFmbvPA 84.5), red pavers in drive B, the
  Filmore utility pole, and the concrete wall along the E-wing parking.
- The manifest needs `cmu:false` and the name "The Atrium".

## Fixes after review

Export pass, 2026-12-11. All fixes are scripted in `src/facades.py` and `src/massing.py`; the pre-fix copies are
`src/*_preexport.py.bak`. The facade script was re-run headless and saved. Check renders are in `renders/fix/`
(`s_front`, `n_front`, `e_front`, `w_front`, `garage`, `atrium`, `svc_door`).

| # | Defect | Fix |
|---|---|---|
| 1 (medium) | Uniform S/N balcony stacks | `stack(..., stagger=True)` on all four S/N stacks. Each bay alternates floor by floor between a projecting `balcony()` and a new `recessed()` bay: dark bronze back plane, patio door, concrete slab lip and slab top, and a dark rail at floor + 1.05. This gives the checkerboard (outer bays project on one floor, the middle bay(s) on the next). I used full bays, not the suggested half-width bays: on the 14 m stacks half bays would be 1.2 m wide, and 4536 Filmore shows three positions across the 11 m stack. **Deviation:** the recess stops at the glass plane (0.04 m in front of the massing) and is not 1.2 m deep. The massing is the lidar-verified shadow source and stays solid, and the collider had no room for ~100 pockets (it is now 15,607 / 16,000). At street range the bays read as dark voids with a slab and a rail. |
| 2 (medium) | Blank S ground floor | 8 small high windows (1.20 m wide, grade + 1.6…2.4) at a 3 m pitch from u −390 to −369. Both old louvres were replaced by one low louvre at u −366 (grade + 0.2…1.2). Two open bays at u −363.0…−360.8 and −359.8…−357.6 (grade to grade + 2.3), each with a dark void plane, a concrete sill curb and a two-bar guard rail. Not re-checked against 4536 Filmore at heading 20–40; that check stays open. |
| 3 | Floor 2 of the W wing ends | `WW_S` / `WW_N` now get `auto_windows` on `ROWS[1:]` only. The explicit pair is 0.80 m wide, z 10.55–12.05, at L/2 − 2.0 and L/2 + 1.0 measured from the recess side, mirrored for the N wing. |
| 4 | Low pier lamps | Raised to grade + 1.90…2.15 (capped 0.30 below the 9.60 soffit). |
| 5 | E face recessed balconies | `recessed()` columns at v 80 and 95 on floors 3–9, 1.2 m wide, shifted ±0.45 m floor by floor for the staggered read. Auto windows avoid them. Depth is limited the same way as in #1. |
| 6 | Rooftop units | `M_StairSE` / `M_StairSE_N` are `MAT_MetalPanel` in `massing.py` (no brick skin, no roof door). Two r 0.75 fan discs on the StairSE_N top: the 1.2 m deep S part is too narrow for r 0.8. Four r 0.6 discs on `M_CurbBoxN`. |
| 7 | Atrium glazing bars | `nb = 11`. The bars, eave rails and ridge cap are `MAT_MetalPanel`. |
| 8 | Sign style | Not done here: `data/signs.json` is shared, so it belongs to the integrate step (styles as in defect 8). |
| 9 | Glass 0.02 m off the massing | `G_W = 0.04`. Frames, louvre slats and door frames still sit inside the 0.10 skin plane. |

Re-run results:
- `hero.mjs verify --accept-iou "<reason from the lidar section>"`: `ok: true`.
  - Metrics are unchanged: tolerant IoU 0.8923 (waived), roof median 0.08 m, p95 0.431 m, 0 model-only cells, model top 40.57 m.
  - The only target missed is the tolerant IoU, explained in the lidar section above.
- `hero.mjs stats`: ok.
  - 29,396 triangles, 8 materials.
  - SHADOW 272 / 3,000.
  - COLLIDER 15,607 / 16,000 ("render-minus-relief", not collapsed).
- `hero.mjs pack --glass-id`: ok.
  - `public/models/the_atrium.glb` is 770.8 kB, with 8 meshes, 8 primitives and 29,366 tris.
  - glass ids: 18 open / 1,046 punched.
- Manifest: `data/heroes/the_atrium.json` has `cmu: false`, 3 viewpoints, the IoU waiver and `hideProcedural: []`.
  No other OSM way lies under the model; the MSE outline (way/34262288) starts at u −328, east of the E wing at −336.6.
