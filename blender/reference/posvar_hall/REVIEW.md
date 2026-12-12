# Wesley W. Posvar Hall: independent fidelity review

2026-12-12, pass 3. Model as left by the massing and facade passes (78 mesh objects, 11 child collections). I did not
build this model and changed nothing in the .blend. Every probe ran in Blender `-b` without saving. The render batch
and the one Chrome session each held a `render-lock.mjs` slot (owner `posvar_hall`).

Frame from NOTES.md (TH 18.6°): u ENE along Forbes Ave, v NNW; `x = u cos − v sin`, `y = u sin + v cos`. All
positions below are (u, v) in metres unless marked "world".

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run now (numbers below).
- `renders/review/audit.py` → `audit.txt`: the real collider built by `kit.proxies`, deterministic walks to every door
  and through the passage on it (0.1 m steps, 0.6 m step-up probe, wall test at +0.36 / +1.0 / +1.6 m), door bottoms
  against the surface below, ground contact of every object, closed/outward massing, and coplanar same-facing overlaps.
- Point / DEM grids from `ref.json` over the cooling towers and the whole south frontage (inline scripts, results quoted).
- WORKBENCH renders, `renders/review/`: `top`, `obl000…315`, `e_schenley`, `e_portico`, `ne`, `n_plaza`, `n_plaza_w`,
  `w_bouquet`, `w_entr`, `sw`, `s_rc`, `se`, `passage`, `passage_in`, `roof`, `court` (made by `renders/review/multi.py`).
- Google Maps 3D (viewed only): top-down, and obliques from N, W and S. Street View, viewed only, nothing saved or
  traced: S Bouquet St Nov 2024 (pano at u −910, v −129, headings 71 and 115), Roberto Clemente Dr Oct 2024 (pano at
  u −841, v −195, headings 330 and 340), Schenley Dr Nov 2024 (pano at about u −708, v −122, heading 251), and the
  Sep 2019 user photosphere on the plaza at u −829, v −75 (headings 161 and 215).

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median 0.04 m, p95 0.30 m, 0 model-only cells, model max 33.40 against DSM 33.63. IoU 0.9485 misses the 0.95 gate. The NOTES explanation holds up: the sampled lidar-only cells are the unmapped David Lawrence Hall wing (seen in Google 3D as a lower roof north of the wing), the building west of the link, and plaza, terrace and Bouquet St trees. The waiver is justified. |
| Massing | 4 | Matches the Google 3D top-down closely: top tier with its courtyard and 3 skylights, east notch and skylight 5, north bar, the raised box on the wing, 6 cooling fans, 14 units and 3 north pavilions. Wrong: the SW block's lower storeys (defect 2), and the flush south podium (defect 1). |
| North elevation (plaza) | 3 | Bays, pier grid, stepped storeys, NE tower and pavilions read right in Google 3D. The NW re-entrant corner is blank precast where the real one is a two-storey glazed lobby with an exterior stair (defect 4). The first bay's storefront is a low solid block in reality (defect 7). |
| East elevation (Schenley Dr) | 4 | Portico on the Galleria axis, doors in the middle bay, flush top box, recessed storey 3, blank NE tower with the cantilevered box over it: all match SV Nov 2024. The columns are too thin and the 2–3 entrance steps are missing (defect 8). |
| South elevation (Roberto Clemente Dr) | 2 | The upper stepped bays are right. But the podium is misread: the louvred wall is the edge of a terrace at the street, ~20 m out, not a 7 m wall on the building face. The garage and dock openings are invented, and the SW block's storeys 2–3 have ribbon bays that the model leaves blank (defects 1, 2). |
| West elevation (S Bouquet St) | 3 | Wing bays, the passage, the dark glazed stair tower, davits and the blank SW block match SV Nov 2024. The Bouquet St doors sit at the stair foot, where the real wall is solid; the real entrance is in the bay to the north (defect 3). The SW corner's two-storey opening is missing (defect 5). |
| Roofs | 5 | Lower roof, top tier, parapets, courtyard, skylights (`MAT_GlassAtrium`), raised box, cooling-tower casings and fans, units and davits all fit the lidar and Google 3D. Small residuals only (defect 13). |
| Ground contact | 4 | All massing is buried 0.25–0.6 m. No door floats: every door bottom sits 0.00–0.10 m from the landing. A few storefront bottoms float 0.25–0.42 m above the DEM at bay ends (defect 10). |
| Entrances & street | 3 | All 6 modelled doors are reachable on the collider: max riser 0.02 m, nothing blocks, and the walk stops at the door plane. The E–W walk through the passage (v −77 and −83) is open from Bouquet St to the plaza. But the Bouquet St entrance is in the wrong bay, and the plaza exterior stair is missing. The real south terrace (walkable to the recessed ground storey) is a blank 7 m wall in the model. |
| Model quality (web) | 4 | 13,886 tris, 6 materials with shared names, glass naming ok, SHADOW 2,550 / 3,000, COLLIDER 7,059 / 16,000. Detail collections carry `cm_collide = 0`. There are some coplanar same-material overlaps (defect 11). `M_Fill` has 203 open edges by design (faces hidden against the boxes). |
| Signage | n/a | No legible "Posvar Hall" lettering on the E, W or S faces in SV, so no `SIGN_*` is correct. |

## Lidar metrics (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.9485 | ≥ 0.97 ✘ (gate 0.95 ✘: needs `--accept-iou`) |
| roof_residual_median_abs | 0.04 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.30 m | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| cells_lidar_only_beyond_1m | 562 | DLH wing, `relation/9927678`, trees (see NOTES; samples checked) |

Worst cells, checked:
- World (−767, −426), (−732, −406) and others: lidar 33.5 against model 30.07. These are 1 m DSM cells just inside the
  cooling-tower casing walls (v −159.1, −151.3). In a 2 × 1 m median grid the casing interior between the fans is open
  roof (30.4), and the long walls are at v ≈ −151 and −160 (32–33). So it is an edge effect of the 0.6 m walls, not a
  solid casing top.
- World (−795, −320), at (−855.6, −49.7): lidar 26.28 against 24.77. `M_Bump_W` (v −49.5…−47.5) is about 0.3 m north
  of the returns.
- World (−761, −408), at (−851.5, −143.9): lidar 31.52 against 30.07. A unit, or the units' west row, is about 2 m off.
- World (−683, −341), at (−756.1, −105.3): model 31.44 against lidar 30.18. The edge of unit (−756.7…−750.7) is about 0.5 m too far west.
- The SW block's roof returns are 30.3–30.4 over u −868…−808, v −163…−149, against the model's 30.07 (the top-tier value).

## Entrance walks (collider, `audit.txt`)

| walk | result |
|---|---|
| Schenley Dr, v −126, from the sidewalk at u −715 | max riser 0.01, reaches u −738.0 at z 1.16 (door sill 1.16) |
| Schenley Dr, off-axis v −131 | same; the portico landing is continuous |
| North pavilions 1/2/3 from v −80 | max riser 0.01–0.02; sills 1.93 / 1.88 / 1.93 |
| S Bouquet St, v −124, from u −885 | max riser 0.01, reaches the door at 2.44 |
| Passage door from v −89 | max riser 0.00, reaches 2.62 |
| Through the passage, v −77 and v −83, u −895 → −825 | open the whole way, max riser 0.01 |
| North / south / SW faces, NE corner | stop at the wall, as they should |

## Prioritized defects

### HIGH

**1. South frontage (Roberto Clemente Dr): the podium is misread as a 7 m wall flush with the building.**
- **Where:** `M_Fill` boxes `(-810.4, -732.5, -150.2, -147.8, Z0, Z_G)`, `(-868, -808, -163.3, -160.9, Z0, Z_G)` and
  `(-810.4, -808, -160.9, -150.2, Z0, Z_G)`. `F_Podium_S`: louvre band 5.6–6.7, garage openings at s 31.6–39.4
  (u −764.1…−771.9), loading dock at s 62–67 (u −794.5…−799.5). `F_Podium_SW`: the louvre band along v −163.3.
- **Evidence:** Google 3D south oblique: a paved terrace with 3–4 raised tree planters runs from the main block's south face
  out to a parapet wall with a louvre band at the street edge, and a wide stair goes down near the SE corner. The
  building's lowest storey is recessed and dark behind the piers. Lidar and DEM agree. The DEM is flat at 2.4–2.9 from
  v −148 to v −171 across u −812…−744. There is a wall/parapet line at v ≈ −171 (returns at 3.3–3.7, constant along u).
  The street (Roberto Clemente Dr) is at −0.5…−3.0 from v −172 south. Tree crowns at 6–14 m fill v −151…−163 (the
  planters). SV Oct 2024 from the street shows the louvred wall in front of the bays from below, which is the misreading.
  No garage opening or dock door is visible on the building face in Google 3D.
- **Fix:** in `facades.py`, delete the three podium boxes, `F_Podium_S` and `F_Podium_SW` and the garage/dock openings.
  Give face `S` the same recessed ground storey as the other faces: drop `fill_z0=Z_G` so the pilasters reach grade, and
  either add `"S": True` to `GROUND_GLAZE` (storefront at w −2.4) or leave a dark recess. Its floor is the terrace at
  2.4–2.9, which is already the DEM. Add a note to the NOTES landscape hand-off for the terrace-edge louvred parapet
  (v ≈ −171, u −812…−735, top ≈ 3.5, street below at −0.5…−3), the planters and the SE stair. Then re-run the S-face
  walk: from v −165 northward it should reach the ground-storey wall at v −147.8.

**2. SW block, south face: storeys 2–3 are stepped ribbon bays, not blank precast.**
- **Where:** `M_Fill` sheer box `(-868, -808, -163.3, -127, Z_G, Z_BOX)`. The face is v −163.3, u −868…−808. The lidar piers
  are at u −865.8, −848.0, −829.4, −811.3 (`M_Piers`).
- **Evidence:** Google 3D south oblique: four bays between the piers with two ribbon rows (storey 3 in the box plane, storey 2
  recessed under a soffit), pilotis at grade, and blank precast above about 15.4 over the full block width up to the
  30.07 roof. SV Oct 2024 (pano u −841, v −195, headings 330/340) shows the same stepped bays behind the street parapet.
  This answers NOTES uncertainty 6: the upper part is blank across the whole width; the lower storeys are not.
- **Fix:** add a face `SW_S = Edge((-808.0, -163.3), (-1, 0), (0, -1), 60.0)` to `FACES` with fills at the 4 piers
  (± `PIER_HW`) plus a 3.6 m corner fill at each end. Below `Z_BOX`, cut the sheer box back to v −160.9 (`D2`) and add an
  S3 strip (v −163.3 + 1.2) for 11.2–15.4. Emit rows 0–1 of `ROWS` and the soffit beams for its bays. Leave the box
  15.4–30.07 blank. The IoU does not change, because the lidar sees only the roof here.

### MEDIUM

**3. The S Bouquet St entrance is in the wrong place: the stair foot is solid, and the doors are in the bay to the north.**
- **Where:** `F_West_Entrance` (canopy + landing), `F_West_Doors` and `F_West_Glazing` at W-face s 75.5–81.5 (u −871.3,
  v −121…−127, door centre v −124). `F_StairW_Glazing` runs from g + 3.2 (5.6).
- **Evidence:** SV Nov 2024 (pano at u −910, v −129, heading 71). The stair tower's dark curtain wall stops at about the
  storey-2 floor (≈ 7.0); below it is plain concrete with no door. The entrance is a recessed glazed portal in the next
  bay north (EST v ≈ −115…−121). A framed, projecting storey-3 window box sits above it, and there is a bike shelter
  beside it.
- **Fix:** move the pair of doors, the storefront and the landing to the bay s ≈ 70.2–75.5 (centre v ≈ −118), set back to
  w −2.4 like the rest of the ground storey, with the landing out to the sidewalk. Drop the canopy slab, or make it the
  framed window box over the portal. Start `F_StairW_Glazing` at `Z_G` and close its base with `CONC`. Update the
  manifest entrance and the `west_bouquet` door in NOTES, then re-walk from u −885.

**4. NW re-entrant corner on the plaza: blank precast where the real one is a two-storey glazed lobby, plus an exterior stair.**
- **Where:** `M_Notch` (u −842…−834.3, v −109.5…−101.5, to 11.5), the `M_Fill` corner boxes `(-834.3, -830.5, -111.9,
  -101.65)` and `(-842, -834.3, -111.9, -109.5)` (grade to 15.4), and the WE-face fill s −2.4…8.5 (v −111.9…−101).
- **Evidence:** Sep 2019 photosphere at u −829, v −75, heading 161. The inner corner at u ≈ −826…−842 is a dark glazed
  curtain wall about two storeys tall, with a stair visible behind it. A concrete exterior stair with solid parapets
  runs along it and continues under the wing. The same stair shows through the passage in SV from Bouquet St. The lidar
  roof of `M_Notch` at 11.5 (≈ 9 m over the 2.4 grade) fits a two-storey lobby.
- **Fix:** glaze the north and east faces of `M_Notch` and the corner fills from grade to ≈ 10.9 (storefront with
  `MAT_GlassDark` and mullions every 1.5 m, a transom at the storey-2 line ≈ 7.0). Keep the fills above 11.2. Model the
  exterior stair as a collidable concrete stair (risers ≤ 0.18, solid parapets) along the corner glazing. Its run and
  top landing are EST, so check the photosphere for direction before building it; otherwise leave it in the NOTES
  hand-off.

**5. SW corner on S Bouquet St: the two-storey corner opening is missing.**
- **Where:** the SW block's west face u −868, v ≈ −151…−163.3, grade–11.2. The model has a 2.4 m ground-storey recess
  behind the piers at v −160.9 / −148.1 / −135.5, and blank above 7.0.
- **Evidence:** SV Nov 2024 (u −910, v −129, heading 115) and Google 3D west oblique. At the SW corner the bottom two
  storeys are cut away, a tall open loggia with one corner pier, and you can see through it toward Roberto Clemente Dr.
  A recessed storey-3 ribbon sits over it, and the upper box cantilevers past it. North of it the west face is blank
  precast to grade.
- **Fix:** with defect 2 in place, carry the SW_S bays round the corner: open the last ≈ 12 m of the west face (v −151…−163)
  from grade to 11.2, set back ≈ 6 m, with a 1.5 m corner pier at (−867.5, −162.5). Add a storey-3 ribbon over it at
  w −1.2. Close the rest of the west face to grade (remove the 2.4 m ground recess there).

### LOW

**6. The SW cooling block's roof is 0.25–0.35 m low.** Returns are 30.3–30.4 over u −868…−808, v −163…−149, against
`M_Upper` 30.07. Fix: raise the `UP_S` SW rectangle to 30.38 (and its parapet ring by the same amount), or accept it
(inside the roof median target).

**7. North face, first bay (s 6.5–21.3, u −827.8…−813): the full-height storefront is wrong.** The photosphere shows a
low solid concrete block (≈ 4 m) with one service door in front of the recessed ground storey. Only its east end next
to pavilion 1 is glazed. Fix: replace that storefront with a concrete box at w −2.4…0, grade to ≈ 6.5, a dark door near
u −818, and storefront only on u −815…−813.

**8. Schenley Dr portico: the columns are too thin and the entrance steps are missing.** `M_Fill` portico columns are
0.8 (u) × 1.0 (v) m; in SV Nov 2024 they read as massive square piers about 1.5–2 m wide. SV also shows 2–3 steps up to
the doors with a handrail, where the model has a level landing (grade 1.07, sill 1.16). Fix: columns 1.6 × 1.6 m on
the same centres. Optionally put 2 × 0.15 m risers at the landing front with the landing at sill + 0.3. The walk stays
under 0.35 m per riser.

**9. The passage pilotis are 1 × 1 m; the real ones are large square columns (≈ 1.5–2 m)** (photosphere, heading 215).
Fix: widen the 4 boxes at (−869.6, −80), (−843.7, −80), (−856.6, −86), (−856.6, −74) to 1.6 m and re-run the passage walk.

**10. Storefront bottoms float at bay ends.** `F_Ribbons_N` is 0.27 m above the DEM at (−740.3, −101.5), `F_Pav_3_Glazing`
0.42 m at (−754.1, −92.9), and `F_Passage_Glazing` 0.25 m at (−844.8, −94.4). The massing behind is solid, so there is
no see-through gap, but the sill line steps. Fix: in `storefront` callers use `min(...)` of the end grades (−0.05) for z0
instead of `max(...)`, or split long storefronts per grade.

**11. Coplanar same-material faces (possible shimmer from the air).** `M_Upper` top faces overlap themselves over 62 m² at
30.07 (largest at u −818.2, v −121.5), because the 4 pieces are joined without a union. The `M_Parapet_Up` courtyard
ring's inner faces lie on `M_Upper`'s courtyard walls in a 0.6 m strip (29.47–30.07, ~49 m round, u −844.5…−795.5,
v −133.3…−126). Fix: build `M_Upper` as one prism from the `UPPER` outline with `UP_HOLE` as an inner ring, and start the
courtyard ring at `Z_UP`. The other overlaps in `audit.txt` (`M_Fill`/`M_Main_S2` bottoms at 7.0, `M_Ground_A` and
`M_Main_S3` tops) are hidden internal faces.

**12. Pavilion finish.** Google top-down shows the 3 pavilion roofs as dark, and the photosphere shows a reddish-brown
fascia over dark glass on pavilion 1. The model uses `MAT_RoofMembrane` roofs and a concrete fascia. Fix: a dark roof
material on `M_Pav_k` tops, and a brown metal fascia (for example `MAT_MetalBronze`) on the `F_Pav_k_Doors` fascia box.

**13. Small roof residuals.** Move `M_Bump_W` ≈ 0.3 m south (returns at v −49.7). Shift the unit at u −756.7…−750.7
≈ 0.5 m east. Check for a missing unit near (−851.5, −143.9) (lidar 31.5). The wing's north end above the DLH roof
(z > 15) has a few small punched windows on its north and east faces in the Google 3D north oblique; the model has blank
precast there.

## Checked and cleared

- **Cooling-tower casings.** The worst-cell residuals there are wall-edge cells (see above); fans, decks and casings match the
  median grid.
- **Passage.** It is open at grade with ~4 m clearance under the storey-2 slab, matching the photospheres (soffit about 5 m
  above the path). The E–W collider walk is clear.
- **Top tier.** A ribbon band on each face and the 3 m setback match Google 3D from N and S.
- **Davits.** The dark diagonal arms on the parapet show in SV from Bouquet St and Schenley Dr.
- **IoU waiver.** The sampled lidar-only cells are all outside the outline: (−887, −44) and (−880, −60) are the DLH wing and
  the link-side building, (−839.5, −86.6) and (−807, −88) are plaza trees, and (−797, −152) and (−777, −152) are the south terrace
  planters. The waiver text proposed in NOTES is accurate. After defect 1, add "terrace planter trees" to it.

## Fixes after review (export pass, 2026-12-12)

All fixes are scripted in `src/facades.py` / `src/massing.py` (backups `*_prefix.py.bak`), re-run headless, then
`hero.mjs verify / stats / export / pack`. Walks and overlaps were re-checked with `src/_audit_fix.py` (the review audit with
new walks); results in `renders/review/audit_after_fix.txt`. Check renders: `renders/fix/{sw,s_rc,w_entr,n_plaza_w}.png`.

| # | defect | what changed |
|---|---|---|
| 1 (high) | South podium misread | The 3 podium boxes, `F_Podium_S` / `F_Podium_SW`, the louvres, garage and dock openings are deleted. Face S pilasters now reach grade (no `fill_z0`), S is in `GROUND_GLAZE` (storefront on the recessed ground wall at v -147.8). The terrace, its louvred street-edge parapet (v ~ -171, u -812 .. -735, top ~3.5), planters and SE stair are in the NOTES landscape hand-off. Walk north from v -165 at u -780 / -760 now crosses the terrace and stops at the ground-storey glazing (v -147.8), max riser 0.03. |
| 2 (high) | SW block south face blank | New face `SW_S` (Edge (-808,-163.3), L 60): fills 0-5.1, the piers at s 21.4 / 40.0 (± 1.8) and the corner pier 58.5-60; rows 0-1 (storey 2 at w -2.4, storey 3 at w -1.2) with soffit ribs and edge beams; ground storefront at w -2.4; blank from 15.4 up. The sheer box is gone: `M_Main_S2` / `M_Main_S3` now show the steps, the short east face stays flush above 7.0. IoU unchanged (0.9485 -> 0.9482, 3 cells from the roof-unit / bump moves). |
| 3 (medium) | Bouquet St entrance misplaced | Doors moved to the W-face bay s 70.2-75.5 (centre v -118.35), on the recessed glazing line (u -868.9), with a landing out 2 m past the face to the sidewalk; canopy dropped. `F_StairW_Glazing` starts at 7.0, the stair base is the solid pilaster. Walk from u -885 at v -118.35: max riser 0.02, reaches the door (sill 2.48, surface under the door 2.49). The old stair-base position now stops at the wall (u -871.3). |
| 4 (medium) | NW inner corner blank | Two-storey glazed lobby: dark glass with mullions every 1.5 m, transom at 7.0, grade .. 10.9, on the `M_Notch` north face (u -842 .. -834.3), the corner's west return (v -101.5 .. -99.2) and the N face's first 6.5 m; concrete band 10.9-11.2, fills kept above. The outdoor stair is in the NOTES hand-off (run not confirmed). |
| 5 (medium) | SW corner loggia missing | `M_Ground_A` and `M_Main_S2` are notched (`notch_loggia`): open from grade to 11.2 over u -868 .. -862, v -163.3 .. -151.3, corner pier u -868 .. -866.5; storey 3 above sits at w -1.2 (u -866.8) with a ribbon; back wall (u -862) has storefront and a storey-2 ribbon. The rest of the west face is closed to grade (u -868, v -151.3 .. -127). Walks: from Bouquet St at v -157 into the loggia to its back wall (u -862); from the south at u -864.5 to the north wall (v -151.2); at v -140 stops at u -865.6 / face. |
| 6 (low) | SW roof 0.3 m low | Accepted: within the roof median target (median 0.04 m). |
| 7 (low) | N first bay storefront | Concrete block w -2.4 .. 0, grade .. 6.5 over u -827.8 .. -815 with a dark service door at u -818; storefront only at u -815 .. -813.3. |
| 8 (low) | Portico columns thin | 1.6 x 1.6 m on the same centres (u -734.1). Steps not added (landing stays level; walk max riser 0.01). |
| 9 (low) | Passage pilotis thin | 1.6 x 1.6 m. Passage walks at v -77 / -83 still clear end to end. |
| 10 (low) | Floating storefront bottoms | Ground storefronts, pavilion and passage glazing start at the lower end grade (`min`). The audit's ground-contact list no longer flags `F_Ribbons_N`, `F_Pav_3_Glazing` or `F_Passage_Glazing`. |
| 11 (low) | Coplanar overlaps | `M_Upper` is built from 8 non-overlapping rectangles (quads only), so the self-overlap at 30.07 is gone; the courtyard ring of `M_Parapet_Up` starts at 30.07. Remaining overlaps are hidden internal / downward faces. |
| 12 (low) | Pavilion finish | `M_Pav_k` roofs and the pavilion fascia use `MAT_MullionDark` (dark, no new material: the pack stays at 6 primitives). |
| 13 (low) | Roof residuals | `M_Bump_W` moved 0.3 m south; unit u -756.7..-750.7 moved 0.5 m east; the unit at u -851.2..-848.7 refit to the lidar cluster (u -853 .. -849, v -146 .. -141, 31.5). Punched windows on the wing's north end not added. |

After the fixes: `verify` iou_lidar_tolerant **0.9482** (exported with `--accept-iou`: lidar-only cells are the unmapped
DLH wing, relation/9927678 and street / plaza / terrace trees), roof median 0.04 m, p95 0.30 m, 0 model-only cells.
`stats`: 14,596 triangles, 6 materials, SHADOW 2,604 / 3,000, COLLIDER 7,865 / 16,000, glass naming ok.
`pack --glass-id`: 431.9 kB, 6 meshes / 6 primitives, ok.
