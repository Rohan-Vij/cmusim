# Baker Hall: independent fidelity review

Reviewer pass 3, 2026-12-02. I reviewed the model only and changed nothing. The .blend was never saved, and every render,
probe and check ran from scratch scripts outside the repo. The only repo files I wrote are this one and the re-run
`hero/verify.json` / `hero/stats.json`.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Grid frame G as in NOTES §2 (TH = −15.04°; u along the range ESE, v toward the Mall).
Model: `BAKER_HALL` in `blender/baker_hall.blend` (204 objects, 34,192 tris, 11 materials). It was built by
`src/massing.py` + `src/facades.py`.

Evidence used:
- `node scripts/hero.mjs verify baker_hall` and `stats baker_hall`, both re-run by me, plus:
  - a re-run of `src/classify_cells.py`
  - a glass-occlusion test on the **evaluated** (arrayed) meshes: every glass face tested 0.25 m out for being inside a convex
    massing solid, and ray-cast 3 m along its normal
  - signed volume of every massing solid (normals)
  - a bracket-gap probe: the ray from each cornice bracket up to the next surface
  - glass vs plinth/belt/frieze z overlaps per facade object
  - door sill vs DEM
- Blender WORKBENCH renders, with the render lock held:
  - top-down (ortho) and 8 obliques (heading 0–315° every 45°, 32° elevation, 230 m, 35 mm)
  - 10 street cameras at eye = DEM + 1.6: the three panorama positions in NOTES, Frew W/E, Mall W/E, the N2/N3 courtyard,
    and the pavilion NE/SE
  - close-ups of the east entrance, the S1 cross-gable, the Porter party wall and S3
- Google Maps satellite top-down (viewed only, never saved).
- Street View (viewed only, never saved):
  - **Nov 2017**, east plaza at (122.8, −410.9), h 285: frontal view of the east frontispiece
  - **Nov 2017**, N1/N2 Mall courtyard at (20.4, −341.7), h 195
  - **Nov 2017**, Mall at G (178, −328), h 200: the N3/pavilion courtyard, the B3 north bay and the pavilion's north projection
  - **Nov 2024**, Frew St at (45, −436.5), h 15 and h 60: the S2/S3 yard and S3 along Frew
  - **Nov 2024**, Frew St at ≈ (65, −432), h 10: **frontal view of S3's south end** and the pavilion's south face

  The Google 3D oblique attempt failed: the tilted camera would not frame the building and drags panned off campus. Massing
  was therefore judged from the satellite top-down plus the panoramas.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roofs are lidar-exact: median \|r\| 0.097, p95 0.365, 0 model-only cells. I endorse the IoU waiver (below). The one placement error is a wall line: B3's north wall between N3 and the pavilion sits 1.5–2.5 m behind the real bay face (defect 4). |
| Massing | 4 | Matches the satellite top-down block for block: the four-segment bar, three Mall wings, three Frew wings with S3 the largest, the east pavilion projecting both ways, and the chimneys. Wrong: `M_B3_NorthShelf` is modelled as a 2.5 m roof overhang. In reality it is a shallow projecting bay with its own wall. |
| North (Mall) facade | 2 | The wings are right: two tall storeys, a rectangular lower row and an arched upper row, 3-bay end faces, corner piers, a belt, deep green bracketed eaves. The bar walls in the three courtyards are wrong in three ways: (a) the storey grid has 4 rows where the real wall has 3; (b) the cornice brackets and terracotta frieze sit 1.9–2.6 m below the actual cornice; (c) the frieze runs across the third-row glass. B3's north bay reads as a deep black slab with brackets hanging far below it. |
| South (Frew) facade | 2 | The S1/S2 wings match (arched upper row, rectangular lower row, plinth). **S3 is a different, plainer wing** (pale smooth facade, thin flat eave, ribbon top storey, wide triple windows, dark base storey). The model makes it a Hornbostel bar with a green bracketed cornice, and the frieze crosses its third-row glass. I could not see the bar's own south faces in the yards for trees, so they probably share the courtyard grid error. |
| East facade | 4 | The frontispiece matches the Nov 2017 pano closely: the two-storey round arch with a brick intrados, keystone and radial fanlight; the doors at plaza grade on herringbone paving; pilasters, entablature and pediment; paired windows on both floors beside the arch; arched ground windows and rectangular upper windows on the side blocks; the plaque north of the arch. Minor problems: attic lights inside the frontispiece (the real attic zone over the arch is blank), a B4 belt running across the arch glass, and the tympanum filled wall to wall with red brick (the real one is a recessed brick panel in a stone frame). |
| West facade | 4 | The Porter party wall (u 68.6) is blank brick, which is correct. N1 and S1 west faces follow the wing grid. The upper 4–7 m of the gable shows above Porter's lower roof, which is plausible. |
| Roofs | 4 | Pale grey standing seam with green fascias matches the satellite view, which also corrects the NOTES §5 tile guess. The cross-gables, hip ends, stepped segment gables and chimneys all read right. S3's eave should be a thin flat slab, not a green bracketed cornice. |
| Ground contact | 3 | All four doors and the east threshold sit on the DEM (+0.1 m). No glass is below grade, nothing is buried, and nothing floats. But the plinth (grade + 0.9) covers the bottom 0.2–0.54 m of the glass in ~20 ground-row windows where the walk slopes. |
| Model quality (web) | 4 | 34.2k / 60k tris, 11 shared material names, glass naming ok, `SIGN_1` ("Baker Hall", 5 faces) ok. SHADOW 988 / 3000, COLLIDER 7,779 / 8,000 (**only 221 tris of headroom**). Normals ok, and no glass is hidden inside the massing (0 / 408 faces). The bracket/frieze placement bug (defects 1, 6) is the main quality problem. |

## Lidar metrics

`hero.mjs verify baker_hall` (re-run 2026-12-02; identical to the facade-pass numbers):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.097 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.365 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.082 m | |
| iou_lidar_tolerant | **0.8235** | ≥ 0.97 ✘ (gate 0.95 ✘): **needs the waiver** |
| iou_osm | 0.6677 | meaningless here: the OSM outline is offset ≈ 6 m in +u (NOTES §2) |
| cells lidar-only > 1 m | 1123 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max_in_footprint | 40.44 / 41.76 | the 41.76 is canopy |

`stats`: ok (triangles 34,192; glass naming ok; signs ok; SHADOW 988; COLLIDER 7,779).

**IoU waiver: I endorse it.** `src/classify_cells.py` re-run gives the same split as NOTES §6: 1123 lidar-only cells = 979 tree, 0 neighbour,
144 "solid". The neighbour+tree-masked tolerant IoU is **0.9733**. I checked the "solid" groups against the panoramas:
- u 169–176, v −349…−336 (h ≈ 2.7, smooth): a stand of **dense spruces** in front of the B3 north bay (Nov 2017, Mall G (178, −328)), not a structure.
- u 149.7–154.6, v −393…−387 (flat 23.1, h ≈ 2.6–3.3): in the S2/S3 yard. Trees hide it in the 2024 pano. It is a terrace or areaway wall for the landscape pass, not building.
- u 210–219 (the pavilion NE/SE): trees in the east-plaza pano.
- v −334…−341 / −386…−398 (h 11–21 m): Mall and Frew St crowns.

The `--accept-iou` text proposed in NOTES §6 stands.

## Prioritized defects

### HIGH

**1. On the bar's courtyard walls, the cornice brackets and terracotta frieze sit 1.9–2.6 m below the real cornice, and the frieze cuts across the third-row glass.**
- **Where:** `FAC_B1_N_Bands`, `FAC_B2_N_Bands`, `FAC_B3_N_Bands` (wall at v −356.6; the courtyards at u 87–109, 126–148, 165–189).
  Measured bracket top to the soffit above (ray-cast):

  | Object | Bracket top | Gap to soffit | Frieze | Third-row glass (`_W2_`) |
  |---|---|---|---|---|
  | `FAC_B1_N_Bands` | 29.42 | 23/27 brackets, **2.60 m** | 27.16–27.42 | 26.38–28.88 → **crossed** |
  | `FAC_B2_N_Bands` | 31.16 | 24/28, **2.58 m** | 28.82–29.16 | 28.20–30.70 → **crossed** |
  | `FAC_B3_N_Bands` | 32.69 | 23/27, **1.92–2.03 m** | 30.41–30.69 | 29.73–32.23 → **crossed** |
  | `FAC_S3_S_Bands` | 34.44 | 0 (ok) | 32.19–32.44 | 30.81–33.31 → **crossed** |

  Visible in `sv_mall` / `sv_mall_e` / `sv_court2`: a row of dangling bracket sticks between the third row and the attic row, a band across
  the windows, and 2–3 m of plain wall up to the cornice.
- **Cause:** `bands()` uses one `zt = min(hi[m])` for the whole exposed run. On the bar north walls the run includes the 0.9 m strips at
  each wing corner, where `cap_clip()` returns the **wing's** soffit (N1 ≈ 29.25, N2 ≈ 30.9, N3 ≈ 32.5), not the bar's. On S3 the frieze
  offset (`frieze = 2.0`) is simply larger than the gap between the third-row head and the soffit (12.7 m eave over the datum, NOTES).
- **Fix:**
  - In `bands()`, take the bracket and frieze height **locally**: `zt(u) = np.interp(uc, us, hi)` per bracket. Split runs wherever `hi` jumps by more than 0.3 m,
    or drop samples whose clipping cap belongs to another block (have `profile()` return the cap owner).
  - Place the frieze per sub-run at local `zt − frieze`. Raise it, or skip it, wherever it would overlap a window: keep it at least 0.1 m above the
    highest window head in that span.
  - Check with the bracket-gap probe (every gap < 0.05 m) and `sv_mall` / `sv_mall_e`.

**2. The bar's courtyard walls have the wrong storey grid: 3 equal rows plus attic lights, where the real wall has 3 rows (two tall, one short) and no attic row.**
- **Where:** `FAC_B1_N_W0…W3`, `FAC_B2_N_W0…W3`, `FAC_B3_N_W0…W3` (style `bar`: rows at +1.0 / +5.0 / +9.0, each 2.6 m, attic at soffit − 1.45).
  The bar's south yard faces (`FAC_B1_S_*`, `FAC_B2_S_*`, `FAC_B3_S_*`) use the same grid. Trees hid them, but they probably share this error.
- **Evidence (Street View Nov 2017, N1/N2 courtyard h 195 and N3/pavilion courtyard h 200):** the bar wall shows **three rows**.
  As fractions of the grade-to-cornice height (≈ 15.2 m on B2):

  | Row | Sill | Head | Height |
  |---|---|---|---|
  | Ground | ≈ +0.9 | +4.7 | ≈ 3.8 m |
  | First floor | ≈ +6.3 | +9.9 | ≈ 3.6 m |
  | Top | ≈ +11.1 | +13.4 | ≈ 2.3 m, a squarer row directly under the cornice |

  - A stone belt runs between the ground and first rows, level with the wings' belt (+5.5): the bar's floors line up with the wings' two tall storeys.
  - There are about 4 window bays plus the door bay per courtyard. The N1/N2 courtyard also has a narrow bay with an arched window at first-floor level beside N2 (stair).
- **Fix:**
  - Add a `court` style for the bar N sides (and S sides until imagery says otherwise): `rows=[(0.9, 3.6, "rect"), (6.0, 3.6, "rect"), (11.0, 2.2, "rect")]`,
    `belts=[(5.3, 5.6)]`, `attic=False`, `bay ≈ 3.8`. Keep `bar` for nothing else; S3 gets its own style (defect 3).
  - Keep the doors where they are; the N1/N2 door position matches the pano. Re-run and compare `sv_mall` with the pano: 4 bays, 3 rows, door at the right next to N1.

**3. S3 is modelled in the Hornbostel style, but the real S3 is a plainer, later-looking wing.**
- **Where:** `M_S3`, `M_S3_Deck`, `M_S3_Ridge`, `M_S3_Gutter`; `FAC_S3_{S,E,W}_*`; `FAC_S3_*_Bands` (green brackets, frieze); `BSTYLE["M_S3"] = "bar"`.
  The S end is at v −395.3, u 165.5–184.1.
- **Evidence (Street View Nov 2024, frontal from Frew St ≈ (65, −432), h 10):**
  - Smooth **pale cream** walls, no bracketed cornice. A **thin flat projecting eave slab** (light grey) caps the wall.
  - The top storey is a **continuous ribbon of windows** right under the eave. This is the 1.7 m step up to the 37.43 deck that NOTES §7 could not explain.
  - Below it are **two floors of three wide triple-light windows** (≈ 2.2 m wide, ≈ 2.8 m tall) on the 18.6 m S end.
  - A **darker red-brown brick base storey** sits partly below the sidewalk behind a fence, with small basement windows. The h 60 view shows the same base and a railing running along Frew.
  - There are no green fascias on S3. The pavilion beyond, by contrast, keeps the green bracketed cornice.
- **Fix:**
  - Give S3 its own style: base band `MAT_Brick` (red-brown, the shared name) from grade − 0.4 to ≈ +3.2 with small basement lights;
    `rows=[(3.8, 2.8, "wide"), (7.8, 2.8, "wide")]` with a new 3-light `wide` module (2.2 m); a ribbon row at ≈ +11.6, 1.3 m high, continuous between the corner piers; no frieze, no brackets.
  - Replace the cap fascia/soffit materials on the S3 blocks with a thin (0.25 m) `MAT_MetalPanel` slab, light grey. Mark it `cm_collide = 0` so the collider (221 tris of headroom) does not overflow.
  - Leave the roof planes alone; verify must not change. Check the E/W faces with a pano before you repeat the S-end grid on them.

### MEDIUM

**4. B3's north bay between N3 and the pavilion is modelled as a 2.5 m roof overhang. In reality it is a projecting bay with its own wall.**
- **Where:** `M_B3_NorthShelf` (G u 165.4–183.6, v −356.6…−354.1, flat 37.61 + eave slope to 36.45) and the bar wall `FAC_B3_N_*` at v −356.6.
  It is a cap only because `NORTH_STRIPS` includes `"NorthShelf"`.
- **Evidence:** the Nov 2017 pano (h 200) shows the centre of that courtyard as a projecting block with its own wall and window rows (top, middle, bottom) right under
  its own green cornice, with a normal ~1 m overhang. A narrow recessed bay with arched windows sits beside it to the east.
  In `sv_mall_e` the model instead shows a deep black soffit slab with a second fascia line above it and the defect-1 brackets dangling 2 m below.
- **Fix:**
  - Drop `"NorthShelf"` from `NORTH_STRIPS` so the block gets a body. Its north wall goes to `V_N3 + OVH` (≈ −355.0) under a 0.9 m cap; the flat 37.61 roof stays.
  - The B3 bar wall at −356.6 is then covered over u 165.4–183.6. Re-run and check that the facade grid lands on the new wall: 3 rows per defect 2, and the door at G (167.8) now on the bay's west return or front.
  - Optional: B1/B2 `NorthLip`/`NorthEave` (1.5 m) look deeper than the ~1 m real eave in the N1/N2 pano. Leave them unless you are changing the strips anyway.

**5. The plinth covers the bottom 0.2–0.54 m of ground-row glass where the walk slopes.**
- **Where:**

  | Object(s) | Glass covered |
  |---|---|
  | `FAC_B1_N_W0_0…3` | 0.35–0.48 m |
  | `FAC_B2_N_W0_0…3` | 0.32–0.54 m |
  | `FAC_B3_S_W0_1` | 0.30 m |
  | `FAC_N1_E_W0_0…2` | 0.26–0.37 m |
  | `FAC_N2_E_W0_0` (×3) | 0.21 m |
  | `FAC_S1_E_W0_2/3` | 0.23–0.29 m |
  | `FAC_S2_E_W0_0/3` | 0.17–0.23 m |

  Twelve more windows have a 0.02–0.11 m overlap. Visible as stepped notches in `sv_court2`.
- **Cause:** in `bands()` the plinth top is `max(DEM 0.3/1/2 m out) + 0.9` over runs that step with the ground. In `windows()` the ground-row sill is only
  `max(lo) + 0.6`.
- **Fix:** in `windows()` (row `kk == 0`), set `sill = max(sill, plinth_top(u-span) + 0.1)`, where `plinth_top` is the same `ground_out + 0.9`.
  Alternatively, gap the plinth under each window (`BAND_GAPS`) and let the window's own stone sill sit on it. Re-run the overlap probe: 0 faces.

**6. Brackets float under sloped soffits.**
- **Where:**

  | Object | Brackets affected | Gap |
  |---|---|---|
  | `FAC_B4_N_Bands` | 9 / 21 | 0.37–0.46 m |
  | `FAC_B4_S_Bands` | 9 / 21 | 0.37–0.46 m |
  | `FAC_S2_E_Bands` | 12 / 21 | 0.45–0.60 m |
  | `FAC_S2_W_Bands` | 12 / 21 | 0.45–0.60 m |

  The examples are B4 at G (204–208, −379.9 / −350.4) and S2 at G (143.9 / 127.5, −393.4).
- **Cause/fix:** the same single `min(hi)` per run as defect 1. A soffit fitted by least squares tilts along these faces. The per-bracket `zt(u)` from defect 1 fixes this too.

### LOW

**7. East frontispiece details.**
- **Attic lights:** the `FAC_B4_E_W2_*` units that fall between the frontispiece pilasters (v −373.3…−356.6) should go. The real attic zone above the entablature
  is blank. Fix: `AVOID[("M_B4", "E")] = [(fu(−373.3), fu(−356.6), −99, 99)]`.
- **Belt:** the `FAC_B4_E_Bands` belt (26.35–26.65) runs across the frontispiece and crosses the arch glass (`FAC_East_Entrance` at z 26.7).
  Fix: `BAND_GAPS[("M_B4", "E")]` over the same span; the frontispiece has its own entablature.
- **Tympanum:** it should be a recessed red-brick panel inside a stone frame, about 0.6 m in from the rakes and the cornice, not brick wall to wall.

**8. Collider headroom.** COLLIDER is 7,779 / 8,000. Whatever defects 3 and 4 add (the S3 eave slab, the B3 bay wall) must be checked with `stats`.
Eave slabs and window parts should be `cm_collide = 0`.

**9. Yard skylights (detail or landscape).** The Nov 2024 pano shows three or four low **glazed pyramid skylights** at grade in the S3/pavilion yard
(≈ G u 186–196, v −384…−392), lighting a basement under the yard. They are not modelled. Either add small `MAT_SkylightGlass` pyramids
(`cm_collide = 0`) or pass them to the landscape pass. The flat 23.1 strip in the S2/S3 yard (u 149–151, v −393…−385) is also a landscape item.

**10. For the integrate step (not this lane):**
- Porter Hall's procedural building (way/27549961) overlaps Baker's real volume over u 68.6–76.4 (NOTES §2). Check it in the app, then trim it or add an override.
- The S3 base storey is partly below the Frew St sidewalk, so check the landscape kerb and fence line against it.

## What is right (keep)

- Lidar fit and the whole roofscape: the four stepped bar segments, the cross-gables over every wing axis with oculi, the hip ends, the chimneys, and the
  pale grey standing seam with green fascias.
- The wings N1–N3, S1 and S2: two tall storeys, an arched upper row over a rectangular lower row, the belt, the corner piers and deep bracketed eaves. They match both courtyard panos.
- The east frontispiece composition (arch, intrados, fanlight, pilasters, pediment, side blocks) and the door positions, all at grade.
- The pavilion's north and south projections: an arched ground row, a rectangular first floor and attic lights under the cornice (Nov 2017 and Nov 2024 panos).
- Model hygiene: no hidden glass, no inverted solids, shared material names, sign panel ok.

## Fixes after review (export pass, 2026-12-02)

All fixes are scripted in `src/massing.py` + `src/facades.py` (re-run both, in that order). `src/probe_fixes.py` is a new
read-only Blender check: bracket gaps, band/glass overlaps and hidden glass, all on the evaluated meshes.

| # | Defect | Fix | Check |
|---|---|---|---|
| 1 | Bar brackets and frieze 1.9–2.6 m low; frieze across third-row glass | `profile()` now returns a `clip` flag (another block's cap sets `hi`). The new `cornice_runs()` drops those samples on own-eave sides and splits runs where the soffit jumps > 0.3 m. Each bracket takes its own height `np.interp(uc, us, hi)`. The frieze is a sloped band (`sband`) along the run's soffit line, raised to clear the highest window head by 0.1 m, and skipped if it no longer fits under the brackets. | bracket probe: 483 / 484 brackets touch the soffit (one B1 N bracket at 0.14 m); 0 frieze/glass overlaps |
| 2 | Bar courtyard grid: 3 equal rows + attic | New `court` style for B1–B3 (N and S faces) and the B3 bay: rows (+0.9, 3.6), (+6.0, 3.6), (+11.0, 2.2), belt +5.3…5.6, no attic, bay 3.8 m, frieze 0.85 m under the soffit | renders `court12` / `b3bay`: 3 rows, door next to N1, cornice brackets at the eave |
| 3 | S3 modelled as a Hornbostel bar | Style `s3`: red-brick base storey (`MAT_FrameTerracotta`) from grade − 0.4 to +3.2 with small basement lights; two rows of 3-light `wide` windows (2.2 m) at +3.8 / +7.8; a continuous ribbon row under the eave (`FAC_S3_*_Ribbon`); no frieze or brackets. Walls are smooth pale `MAT_CastStone`. The S3 caps (`M_S3`, `_Deck`, `_Ridge`, `_Gutter`) became a 0.25 m `MAT_MetalPanel` slab (soffit + fascia). Roof planes are unchanged. The E/W faces repeat the S-end grid; **this is assumed, not confirmed from imagery.** | render `s3front`; verify unchanged |
| 4 | B3 north strip modelled as a 2.5 m overhang | `NorthShelf` was removed from `NORTH_STRIPS`, so `M_B3_NorthShelf` gets a body wall at v ≈ −355.0 under a 0.9 m cap. The bar's `M_B3_NorthEave1` strip lay wholly under the shelf roof and cut a second soffit through the bay front, so `massing.py` drops it (lidar surface unchanged). The B3 north door moved onto the bay front (G u 167.8). | render `b3bay`: projecting bay, 3 rows, normal bracketed cornice; `M_N3_fill` closes the N3/bay corner |
| 5 | Plinth covers ground-row glass | The new `plinth_runs()` is shared by `windows()` and `bands()`. The ground-row sill rises to plinth top + 0.12, so the stone sill sits on the plinth. Where that would exceed +1.0 m, or push the head into the belt, the plinth breaks under that window (`PLINTH_GAPS`) instead. A walk-riding ground row is shortened (to no less than 60 %) to stay under the belt. | overlap probe: 0 glass faces overlap any plinth, belt or frieze piece |
| 6 | Brackets float under sloped soffits (B4 N/S, S2 E/W) | Fixed by the per-bracket height from #1 | bracket probe: 0 gaps on B4 / S2 |
| 7 | Frontispiece details | `AVOID` + `BAND_GAPS` on `M_B4` E over v −373.3…−356.6. `BAND_GAPS` on `M_EW` E: the frontispiece has its own plinth and entablature, so no belt crosses the arch glass. The tympanum is now a recessed red-brick panel inside a 0.6 m cast-stone frame, 0.12 m proud. | render `east`; 0 overlaps on `FAC_East_Entrance` |
| 8 | Collider headroom | The kit's collider budget is now 16k (`kit/proxies.py`). COLLIDER 15,295 / 16,000, not collapsed. SHADOW 988 / 3,000. | `hero.mjs stats` ok |
| 9 | Yard skylights | Four low glazed pyramids on cast-stone curbs (2 × 2 at G u 188.6 / 193.4, v −386.2 / −389.8) in `FAC_Yard_Skylights`, `MAT_Glass` (no extra draw call), `cm_collide = 0`. The S2/S3 yard terrace strip is left to the landscape pass. | render `oblique_se` |
| 10 | Integration (Porter overlap, Frew kerb) | Not this lane. Noted in the manifest `note`. | |

Not done: the narrow arched stair bay beside N2 in the N1/N2 courtyard (defect 2, optional).

After the fixes: `hero.mjs verify` gives roof median |r| 0.097, p95 0.365, bias −0.082, tolerant IoU 0.8235 (waived as above) and
0 model-only cells, identical to before. `stats` gives 32,010 tris and 12 materials. After `pack --glass-id`: 949.6 kB, 8 meshes,
11 primitives, 32,000 tris, ok. Probe: 0 hidden glass faces (of 366).
