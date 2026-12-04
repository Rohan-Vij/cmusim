# Bellefield Boiler Plant: independent fidelity review

**Round 2**, 2026-12-03, redone after the hibernation pause on the model as it stands now: round 1's fixes are already
applied (`M_Breeching`, `M_NotchLow`, `F_Stack_mouth`, sash and fan-post z-fight fixes). I did not build this model and
changed nothing in the .blend. Every probe ran in Blender `-b` without saving. Renders and the one Chrome session each
held a `render-lock.mjs` slot (owner `bellefield_boiler_plant`).

Frame P from NOTES.md (TH 68.95°): `u = x cos + y sin` (NNE, along the hall), `v = −x sin + y cos` (WNW, across);
`x = u cos − v sin`, `y = u sin + v cos`. Model: `BELLEFIELD_BOILER_PLANT` in `blender/bellefield_boiler_plant.blend`,
49 mesh objects, 11,495 tris, 11 materials, `SIGN_1`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run now: IoU 0.9798, median 0.094, p95 0.255, 0 model-only, 45 lidar-only,
  `targets_missed` []; all budgets ok (11,495 / 60k, SHADOW 544 / 3,000, COLLIDER 5,785 / 16,000, glass naming ok).
- The ref.json points (95,194): circle fits of the stack in 4 m z bands, and 1 m / 0.5 m max- and median-z grids over the
  fan deck, the stack base, the annex roof, the NE corner and the SW penthouse, each compared with a straight-down
  raycast of the whole model.
- Headless WORKBENCH renders of the current model, `renders/review/r2/`: `top`, `obl000/090/180/270/315`, `ne`,
  `stack_base`, `e_yard`, `s_gable`, `annex`, `stack_mouth`, `roof`, `w_slope` (made by `renders/review/multi.py`).
- Street View, Mar 2025, viewed only (nothing saved or traced): the yard gate on S Neville St looking WNW at the east
  elevation and annex, and Boundary St looking W at the north block, fan housing and stack.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Every gate and target met. Stack centre within 0.07 m of the lidar circle fit, which is (−308.44, −288.02) from z 2 to z 54; lip 54.36 = the highest return (76.4 m over the east grade ≈ the published 255 ft). |
| Massing | 4 | Hall, full-length monitor, north block with the fan housing, east annex, west service blocks, breeching and notch roof all match the lidar to about 0.1 m. Missing: an elevated steel bridge about 17 m up, running WNW past the stack into the hillside (defect 1). The monitor/housing end at u −381…−379 is 1–2 m low (defect 3). |
| East elevation | 4 | Matches SV: an upper row of 2-light round-arched windows, the 2 northern arches blind; tall gridded sash below; louvres at grade to the north; the annex with its deep dark canopy, the 16-riser stair rising north to the upper door, and the sign left of the door; the tank and insulated steam lines at the south. The corbel table is plain brackets where SV shows a row of small round arches (defect 4). |
| South gable | 4 | Pediment, raking frieze, 3 arches over 2 sash windows and a centre door, the dock and vestibule, and the steam-line trestle (`r2/s_gable.png`). Not seen square-on in SV (trees, the Schenley Dr bridge). |
| West side / north block | 3 | The west service blocks are plain massing, as NOTES says, which is fine because trees hide them. North block and fan housing read right from Boundary St (louvred two-tier housing with a pipe rail along its top). |
| Stack | 4 | Position, height, open sooted flue mouth, white concrete, gallery with rail, and ladder to the gallery all match. But the shaft is 0.12–0.2 m too fat in radius along its whole height, and the lip is 0.15 m too wide (defect 2). The task asks for an accurate lip, so this counts. |
| Roofs | 4 | Corrugated hall roof, louvred monitor, SW penthouse and membrane roofs all fit the lidar. A small rooftop item NNE of the penthouse is missing (defect 5). |
| Ground contact | 5 | Skins run 0.05–5.7 m under the DEM. No floating doors; the annex stair foot and the louvres sit on the yard grade. |
| Model quality (web) | 5 | 11,495 tris, 8 meshes / 11 primitives after pack, 330 kB. Materials share names across heroes, `MAT_Glass` is the only glass, and every massing volume is closed with positive volume. The round-1 coplanar faces are gone. All detail objects carry `cm_collide = 0`. |
| Signage | 4 | `SIGN_1` "BELLEFIELD / BOILER PLANT" is a 5-face plain panel facing outward (+east) on the annex face, 0.04 m proud, left of the upper door, exactly where SV shows dark grey capitals applied to the wall. It still needs its `data/signs.json` style at integrate (defect 6). |

## Lidar metrics (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.9798 | ≥ 0.97 ✔ |
| roof_residual_median_abs | 0.094 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.255 m | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| cells_lidar_only_beyond_1m | 45 | trees NE of the north block (u −366…−359, v 176…188), the steam plume over the annex (z 2–8), hillside trees |
| worst cells | lidar 3.0 vs model 1.1–1.9 at world (−301…−299, −293…−291) | defect 3 |

### Stack, lidar against model, by height (circle fit of the returns in each 4 m band)

| z (band centre) | lidar r | model r | over |
|---|---|---|---|
| 4 | 2.66 | 2.775 | +0.12 |
| 12 | 2.54 | 2.675 | +0.13 |
| 24 | 2.39 | 2.525 | +0.14 |
| 36 | 2.23 | 2.375 | +0.15 |
| 48 | 2.08 | 2.225 | +0.15 |
| 52 | 2.00 | 2.175 | +0.18 |
| lip ring, 53.1–54.36 | returns r 1.54–2.18, median 1.90 | lip outer 2.225, flue r 1.65 | lip +0.15 |

The lidar taper is r ≈ 2.69 − 0.0137 (z − 2). The model uses 2.80 − 0.0125 (z − 2). The gallery fits: returns at
r 2.9–4.16, z 15–18.6, against the model's ring r 4.1 at z 15.0–15.6 with rail to 16.65. There is no second stack.
Nothing else in the lidar rises above z 16 except the hillside trees, which agrees with the 1907 chimney's 2010 demolition.

### Checked and cleared

- **Annex steam vents.** The lidar has no returns along either modelled vent (u −409.8, v 161.2, top 0.2 and
  u −405.4, v 162.6, top 1.2). But SV shows both pipes clearly: rusty, the fat one with a side gooseneck and steam
  coming off its top, both topping out about 1–2 m above the cornice. Thin vertical pipes simply get few returns, so the
  vents and the manifest's vent plume anchors stand. (SV colour is rust-brown, not galvanised. That is a nit.)
- **Annex upper roof.** Returns are flat at −14.0/−14.1 over u −410…−403.6, the same as the model. The −13.2 maxima
  around its edge are a ~0.8 m parapet curb.
- **Flat surface at −16.4…−17.0 over u −369…−361, v 144…154.** It stands 2.4–3 m over the yard grade (−19…−20.4), the
  spread is small, and it is outside the OSM outline: parked trailers or a yard canopy, not the plant.
- **Fan deck.** The deck is at 1.8–2.0, which matches. The sparse 3.0–3.5 maxima along v 170–171 and 176–177 are the pipe
  rail at +1.0, which is modelled.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. An elevated steel bridge / pipe gallery WNW of the north block, past the stack, is missing.**
- **Where:** u −377.0…−375.0 (2.0 m wide), v ≈177.2 (the fan deck's west edge, over the north-block roof) … ≥194 (it
  enters the hillside trees). Top ≈ −0.7 (point median; range −1.5…+0.3). The grade under it is −18.2 to −17.5, so it
  stands ~17 m up. World corners: (−300.79, −288.19), (−300.07, −286.33), (−315.75, −280.29), (−316.47, −282.16). It
  passes just NNE of the stack shaft (stack edge at u −376.6).
- **Evidence:** 10–25 returns per 1 m cell in a continuous 2-cell-wide band from v 178 to 193, all at −0.6…−0.8 median.
  It is flat and narrow, so it is not trees (the trees beyond v 193 run 5–13 with large spread). The model has nothing
  there: the raycast hits only `M_W_Shed` (−15.6) or misses. NOTES saw "a framed structure" joining the stack and the
  north block in the obliques. This is most likely a steam line or old coal-conveyor bridge heading up the museum slope.
  It is on the skyline from the `boundary-st-stack` viewpoint.
- **Fix:** in `massing.py`, add a closed box `M_PipeBridgeN`: u −377.0…−375.0, v 177.2…195.0, z −1.6…−0.4,
  `MAT_SteelGalv`. It then counts as a shadow source; it is out of reach, so collision does not matter. Optionally, in a
  `_BRIDGE_DETAIL` collection with `cm_collide = 0`: two 0.5 m pipes on top and a light truss on the sides, plus one
  steel bent down to the `M_W_Shed` roof (−15.6) at about v 190. Re-run verify: the 1 m cells at u −377/−376,
  v 186…192 should leave the lidar-only list.

**2. The stack is 0.12–0.2 m too fat in radius, and the lip 0.15 m too wide.**
- **Where:** `M_Stack` (MASSING), centre (−308.40, −287.95): model r = 2.80 − 0.0125 (z − 2). `F_Stack_mouth`
  (STACK_DETAIL): lip outer r 2.225, z 53.61–54.36.
- **Evidence:** the table above. All 13 bands from z 2 to z 54 are 0.12–0.18 m inside the model. The lip ring's
  returns reach at most r 2.18 (median 1.90). The plume effect lines up on the mouth, and the task asks for an accurate
  stack and lip.
- **Fix:** in `massing.py`, set the stack radius to r = 2.69 − 0.0137 (z − 2): 3.05 at the base −24, 2.00 at z 52, 1.98
  at the flue floor 53.9. Set the lip outer r to 2.08 (shaft + 0.10). Keep the flue inner r 1.65, the mouth z 54.36,
  `STACK_MOUTH` 53.9, the gallery r 4.1 and the ladder. Then rescale the ladder rails' standoff (`F_Stack_rail` inner
  r 2.95 → about shaft r + 0.15 at each height). Update the manifest note: "outer lip r 2.23" becomes "2.08". The
  centre and z of the plume anchor do not change.

### LOW

**3. The monitor (or the fan housing's south end) stops 2.4 m short.**
- **Where:** u −381.4…−379.0, v 172.5…177.3. `M_Monitor` ends at u −381.4 (eaves 2.72, ridge 3.02); north of that the
  model is the hall roof at 1.0–1.4 and the fan deck at 1.9.
- **Evidence:** dense returns at a median 2.8–3.0 in both 1 m columns u −381 and −380 across v 173…177 (17–30 points a
  cell). These are the verify worst cells at world (−301…−299, −293…−291), with a residual of 1.1–1.9 m.
- **Fix:** extend `M_Monitor` (and its louvres and posts) to u −379.0. It then butts onto the fan housing.

**4. The corbel table has plain brackets; SV shows an arched corbel table.**
- **Where:** `F_E_Hall`, `F_E_NorthBlock`, `F_S_Gable`, `F_W_Hall`, `F_N_NorthBlock`: the bracket row −3.25…−2.4
  (hall) and −7.65…−6.85 (north block).
- **Evidence:** in the yard-gate SV pano, zoomed, the band under the eave is a continuous row of small round-headed
  arches on short drops (Romanesque Revival), not separate long brackets. NOTES listed this as a known simplification.
  It reads at eye level along the whole east front.
- **Fix:** replace each bracket with an arched drop: two 0.2 m legs plus a semicircular head of 6–8 segments per 0.55 m
  pitch, cut as a 0.12 m-deep relief in the frieze plane (box UVs unchanged). This is about +6k tris over the 4
  elevations, still far under 60k. Or use 2 arches per 1.1 m to halve that.

**5. A small rooftop item NNE of the SW penthouse is missing.**
- **Where:** u −432…−429, v 180…182.5 on the hall's west slope (roof −0.5…−1.1 there), next to `M_RoofBoxSW`
  (u −435.0…−429.6, v 177…181, top 1.3).
- **Evidence:** returns peak at 1.4–2.2 in 6 cells while the roof around them is at −0.4…−1.1. This is the verify worst
  cell at world (−323, −336), lidar 1.85 against model −0.3.
- **Fix:** add a box or vent stack u −432.0…−429.0, v 180.0…182.5, top 2.0, `MAT_MetalPanel`, in `ROOFS` (or massing).

**6. `SIGN_1` needs its style (integrate step; shared file).**
- **Where:** `SIGN_1`, the annex's east face (v 147.16), u −411.0…−405.6, z −17.75…−16.45, text `BELLEFIELD\nBOILER PLANT`.
- **Fix:** at integrate, add a `data/signs.json` entry: dark grey letters (about #3a3a3a), no background, matching SV.
  The lane can't edit that file, and the manifest note already carries the instruction.

### Noted, not defects

- The annex's north face is tan brick in SV (from Boundary St), as modelled. Its east face looks lighter (cream) under
  the canopy shade; `MAT_BuffBrick` is acceptable.
- The annex vents are rust-brown in SV; they are modelled galvanised.
- The west elevation and the west service blocks are simplified, as NOTES says; trees hide them from every public view.
- A second exterior steel stair at the annex's north end (between the annex and the hall wall) shows in SV but isn't
  modelled. It is small and partly hidden.
- Plume anchors in the manifest note: stack mouth (−308.40, −287.95), z 54.36, flue r 1.65 (correct). Annex vents A
  (−297.64, −324.55, top 0.2) and B (−297.36, −319.94, top 1.2): confirmed by SV. The lidar plume over the annex has its
  lowest returns (z 0.6–1.1) over the hall's east slope at v 168–170 and rises to z 8 as it drifts east over the annex.
  That fits steam leaving short vents at about z 0–1 in an easterly wind.

## Fixes after review (round 2, export pass, 2026-12-03)

All fixes are scripted in `src/massing.py` and `src/facades.py` (facades.py re-execs massing.py, rebuilds, box UVs
1 unit = 1 m on every mesh, verify, save). Pre-fix copies: `src/*_r2pre.py.bak`. Check renders in `renders/review/after_r2/`
(`eave_close2`, `gable_rake2`, `bridge`, `mon_end`, `stack_mouth`, `ne`, `e_yard`, `stack_base`, `stack_top`, `roof`).

| # | Defect | Fix | Result |
|---|---|---|---|
| 1 | Missing elevated pipe bridge | `M_PipeBridgeN` (MASSING, `MAT_SteelGalv`): u −377.0…−375.0, v 177.2…**200.5**, z −1.6…−0.4. Extended past the review's v 195 because the DEM only reaches the bridge level at v ≈ 200 (−2.8 at v 200, +0.6 at v 202), so it now lands on the museum slope instead of stopping in mid-air. `F_PipeBridge_truss` (BRIDGE_DETAIL, `cm_collide = 0`): Warren truss in relief on both sides (8 panels), two insulated pipes on top (r 0.25 / 0.2). `F_PipeBridge_bent` (FACADE_W, collides): two columns to grade at v 190 plus a cross beam | Shadow source; on the skyline from Boundary St (`after_r2/bridge.png`) |
| 2 | Stack too fat, lip too wide | `stack_r(z) = 2.69 − 0.0137 (z − 2)` (3.05 at −24, 2.00 at z 52, 1.97 at the lip). Lip outer r **2.08** (was 2.225); flue r 1.65, mouth z 54.36, `STACK_MOUTH` 53.9 and gallery r 4.1 unchanged. Ladder rails now follow the taper at 0.15 m standoff | Manifest note updated (outer lip r 2.08) |
| 3 | Monitor 2.4 m short | `MON_U1` −381.4 → −379.0 (lidar 2.7–2.9 in the u −380 column). Fan shrouds moved to u −377.2 / −372.9 / −368.6 so the first ring clears the monitor end | The verify worst cells at (−301…−299, −293…−291) are gone |
| 4 | Plain brackets instead of an arched corbel table | `arched_corbels()`: per 0.55 m pitch a 0.2 m drop and a semicircular arch (6 segments, crown 0.08 under the frieze), a 0.15 m relief, on all four hall/north-block eaves and up both rakes of the south gable (level arches on drops that step up the rake, starting where they clear the horizontal frieze). All in one non-colliding mesh `F_CorbelTable` (CORBEL_DETAIL); a 1.5 cm slot between each drop and its arch keeps them separate small parts so the collider drops them as relief | Reads as a Romanesque arched corbel table (`after_r2/eave_close2.png`, `gable_rake2.png`); +6.6k tris |
| 5 | Missing rooftop box on the west slope | `M_RoofBoxW` (MASSING, `MAT_MetalPanel` / membrane top): u −432.0…−429.0, v 180.0…182.5, top 2.0 | The (−323, −336) worst cell is gone |
| 6 | `SIGN_1` style | Not done here (`data/signs.json` is shared). Manifest note says: dark grey (~#3a3a3a), no background | Open, for integrate |

After the fixes: `hero.mjs verify`: `iou_lidar_tolerant` 0.9798, roof median 0.093 m, p95 0.242 m, model-only 0,
lidar-only 45, `targets_missed` []. `hero.mjs stats`: 18,103 tris, 54 objects, 11 materials, glass naming ok, SHADOW 568 / 3,000,
COLLIDER 6,047 / 16,000 (relief-dropped, no collapse, no boxing). Pack (`--glass-id`): `public/models/bellefield_boiler_plant.glb`
474.1 kB, 8 meshes / 11 primitives, 18,093 tris, `pack.json` ok.

Plume anchors (manifest `note`): stack mouth centre (−308.40, −287.95), lip z 54.36, flue r 1.65, outer lip r 2.08;
annex vents A (−297.64, −324.55) top 0.2 and B (−297.36, −319.94) top 1.2 (unchanged).

---

# Round 1 (before the hibernation pause), kept for history

Round 1 found no HIGH defects. It found 2 MEDIUM (closed stack cap; missing breeching) and 4 LOW (sash frames coplanar
with glass; missing notch low roof; fan posts z-fighting with the deck; `SIGN_1` style). The export pass fixed 1–5; 6 is
open for integrate (round 2 defect 6). Round 1 said the stack radii "fit band by band (r 2.2 at z 40, 2.0 at z 50)".
That is not so: the model is r 2.3 at z 40 and 2.2 at z 50 (round 2 defect 2).

## Round 1 fixes (export pass, 2026-12-03)

All fixes are scripted: `src/massing.py` (re-run by `src/facades.py`), then `facades.py` re-run (rebuild, box UVs
1 unit = 1 m on every mesh, verify, save). Checked with `renders/review/after/` (`stack_mouth`, `breeching`,
`stack_top`, `obl315`) and `renders/review/audit_after_fix.txt`.

| # | Defect | Fix | Result |
|---|---|---|---|
| 1 | Closed stack cap | `M_Stack` now stops at `STACK_MOUTH` 53.9. New `F_Stack_mouth` (STACK_DETAIL, `cm_collide = 0`): a concrete lip band (outer r 2.225, z 53.61–54.36), its top annulus at 54.36 from r 1.65 out, the inner flue wall (r 1.65, 53.9–54.36, `MAT_MullionDark`, facing in) and a dark flue floor at 53.92 | Reads as an open, sooted flue (`after/stack_mouth.png`); model max z is still 54.36 |
| 2 | Missing breeching | `M_Breeching` (MASSING, `MAT_MetalPanel`), u −387.0…−381.0, v 182.25…186.0, z −11.8…−8.9, closed | Shadow + collider source; the "solid" lidar-only cell at (−385.7, 183.7) is now covered (45 lidar-only, was 46) |
| 3 | Sash frames coplanar with glass | `fill()`: frames run from `wb + 0.01` to `min(wb + 0.08, −0.01)` | The glass/sash coplanars are gone from the audit. One jamb contact is left (`F_S_Gable_sash` vs the gable reveal, back to back, invisible) |
| 4 | Missing notch low roof | `M_NotchLow` in `LOW`, u −391.5…−387.0, v 182.2…185.15, top −17.2 (painted brick like the other low volumes) | Done |
| 5 | Fan posts z-fight with the deck | posts run to `ftop + 0.02` | Gone from the audit |
| 6 | `SIGN_1` style | Not done here: `data/signs.json` is shared. The manifest `note` carries the instruction for integrate | Open, for integrate |

After the fixes: `hero.mjs verify`: `iou_lidar_tolerant` 0.9798, roof median 0.094 m, p95 0.255 m, model-only 0,
lidar-only 45, `targets_missed` []. `hero.mjs stats`: 11,495 tris, 49 objects, 11 materials, SHADOW 544 / 3,000,
COLLIDER 5,785 (no collapse). Pack (`--glass-id`): `public/models/bellefield_boiler_plant.glb` 330.3 kB, 8 meshes /
11 primitives, 11,485 tris, `pack.json` ok.

Plume anchors (also in the manifest `note`): stack mouth centre (−308.40, −287.95), lip z 54.36, flue r 1.65. The
annex vents are at (−297.64, −324.55) top 0.2 and (−297.36, −319.94) top 1.2.
