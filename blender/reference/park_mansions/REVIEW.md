# Park Mansions: independent fidelity review

2026-12-12. I did not build this model and changed nothing in the .blend. Every probe ran in Blender `-b` without
saving. Renders and the Chrome session held a `render-lock.mjs` slot (owner `park_mansions`).

Model: `PARK_MANSIONS` in `blender/park_mansions.blend`, 35 mesh objects, 23,745 tris, 8 materials, no `SIGN_*`.
OSM way/544174646, 5023 Frew St, 10 storeys, 1926. Not CMU: the manifest needs `"cmu": false`.

Identity: confirmed. The Google 2D satellite at 40.44055, -79.94097 labels the building "Park Mansions". It stands on
Frew St, between the Highmark Center (W) and Schenley Park (S/E), and has the four corner pavilions, the E light court
and the W recess of the model plan. The lane note "Squirrel Hill side near Forbes/Wightman" is wrong, as NOTES says.

All coordinates are grid G (u, v) from NOTES (rotated −19.2°) unless marked world. Edge numbers are the `OUTLINE` edge
ids in `src/facades.py` (0 = SW pavilion S face, CCW).

Evidence:
- `hero.mjs verify` and `hero.mjs stats`, re-run now (numbers below). verify ran without a waiver, as it did before I
  started, so `hero/verify.json` is still `ok: false` on the IoU gate. The export pass sets the waiver.
- Read-only probes in `renders/review/`:
  - `probe.py`: object inventory in G (extents, materials, custom props).
  - `probe2.py`:
    - Builds `COLLIDER_PARK_MANSIONS` in memory with `kit/proxies.py`.
    - Walks the main E door (5 lanes), the W terrace door (3 lanes), the garage (3 lanes) and the W terrace edges.
    - Fires horizontal rays into each door.
    - Checks the base for gaps at DEM + 0.05 and looks for glass at or below grade on all 28 edges.
  - `probe3.py`: first render-mesh hit (object, material, depth) of horizontal rays into each door and into the S middle.
- Headless WORKBENCH renders in `renders/review/` (`multi.py`):
  - Overviews: `top`, `obl000…obl315`.
  - Eye level: `s_front`, `s_base`, `e_door`, `e_door_close`, `e_court`, `e_face`, `n_garage`, `n_face`, `w_terrace`,
    `w_face`, `se_corner`, `sw_corner`, `ne_corner`.
  - Roof and aerials: `roof`, `pav_se`, `air_w`.
- Google imagery, viewed only (nothing saved or traced):
  - The 2D satellite top-down.
  - 3D obliques looking N at the S front (heading 19), WNW at the E face and light court (289), ESE at the W face (109),
    and SSW at the N face and garage (199).
- The facade pass's Street View (Sep 2022, S front) and user photospheres (Apr 2024, E drive and N ramp) are described
  in NOTES. I did not re-open them. The defects below do not depend on them.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.05 m, p95 0.34 m, bias −0.02 over 356 cells, 0 model-only cells. Model max 72.40 against a DSM max of 72.24 (the vent). iou_lidar_tolerant 0.833 misses the gate only on the W tree belt, the S shrub bed and the NE trees, which NOTES and `src/iou_cells.py` explain. The worst cells (66.47 against 67.0–67.4) sit 1–2 m inside the parapet ring near the N middle and the SE pavilion. They are parapet or coping returns and do not affect the median. |
| Massing | 5 | Matches the top-down: the 51 × 22 m slab with four corner pavilions, the 3.3 m E light court with the low entrance pavilion, the stepped W recess and the W terrace. The roof matches too: the spine of two penthouse blocks with the taller centre stair head, plus the two chimneys. All are visible in the 109 and 199 obliques at about the modelled sizes. |
| S facade (Frew St) | 4 | The 19-heading oblique matches: pavilions with one window unit per floor and a stone attic, two triples per floor in the middle, two two-storey stone-framed windows over a low row, and a stone base. Minus one: the middle's top floor reads as a continuous stone band with a row of about 8 windows. The model has two brick triples under a thin stone band (defect 4). |
| N facade (garage) | 3 | The 199 oblique matches: 6 rows of triples plus the top row, two tall windows, a white base, and the garage opening about 2.7 m W of centre (model 522.8, oblique ≈ the same). But the garage door does not render: the stone skin covers it (defect 3). Defect 4 (top band) and defect 6 (floor-1 row) apply too. |
| E facade (drive, light court) | 3 | The bays, the two-storey stone base with lozenges, the light court's window columns, the frontispiece with cartouche, the tall pair, the three small windows and the copper marquee on tie rods are all good (`e_court`, `e_door`). But the main door does not render: the frontispiece's front face runs across it (defect 1). |
| W facade (Highmark side) | 3 | The 109 oblique matches the pavilion column groups (±1 column) and the stone top storey on the pavilions over a brick middle. But the french door onto the terrace is hidden behind a solid stone slab (defect 2), and the terrace has an open 3.7 m drop on its E edge (defect 5). |
| Roofs / rooftop | 4 | Spine blocks, light copings, small windows, roof doors, chimney caps, parapet ring and pavilion end bands are all present. Minus one: Google 3D shows small verdigris caps on the pavilion corner piers. The model has a flat copper slab over the whole 1.6 m end band and each pier (defect 7). |
| Ground contact | 4 | `probe2`: 0 base gaps on all 28 edges at DEM + 0.05. The base follows the ≈6 m fall from SE to NW, and basement windows show where the grade drops. Glass within 0.3 m of grade appears only for the glass-block areaway lights (by design) and for the floor-1 windows at the high SE corner, which are clipped to grade + 0.20 (defect 8). |
| Entrances & street | 2 | The geometry of all three approaches is right, but **none of the three doors is visible** (defects 1–3). Collider walks on the main E door: drive 35.10–35.20, one riser to the landing at 35.35 (max rise 0.15 m), and the rays stop at u 535.58, the frontispiece face, so the player stops 0.16 m in front of the door. The W door's two 0.175 steps (35.35 → 35.525 → 35.70) climb, and the rays stop at u 516.53, the face of the stone slab. Garage: the ramp at 31.6–32.0 meets the wall at v −315.84 (skin), no lip. The W terrace has no stair to grade, which is unknown from imagery (NOTES). |
| Model quality | 4 | 23,745 / 60k tris. Shadow 604 / 3k. Collider 14,566 / 16k, which leaves only 1.4k headroom. 8 shared material names, and glass is `MAT_Glass`. No `SIGN_*` (nothing legible, per NOTES; correct). One small risk: each lozenge's brick inset sits only 2 mm in front of its stone face (defect 9). |
| Signage | n/a | No legible lettering in any view. |

## Lidar (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.8333 | gate ≥ 0.95 ✘, target ≥ 0.97 ✘ (trees and shrubs; waiver as in NOTES) |
| iou_lidar / iou_osm | 0.7432 / 0.8139 | |
| roof_residual_median_abs | 0.05 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.34 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.02 m | |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| cells_lidar_only_beyond_1m | 246 | W tree belt, S shrub bed, NE trees (`src/iou_cells.py`) |
| model_max_z / DSM max | 72.40 / 72.24 | ✔ |

`hero.mjs stats`: ok. 23,745 tris, 35 objects, 8 materials, shadow 604, collider 14,566, glass naming ok, signs ok.

## Prioritized defects

### HIGH

**1. The main entrance door is invisible: the frontispiece's front face covers it.**
- **Where:**
  - `src/facades.py`, main entrance: `EF.box(en, B0, B1, 0.0, 0.18, Z_LAND, E_PAV_PARAPET + 0.25, LIME, sides="FLRT")`.
    It is one box with one front face at w 0.18 across s DC−2.0 … DC+2.0, z 35.35 … 45.40.
  - Door at G (535.40, −342.05) = world (393.1, −499.1).
  - Render `e_door_close.png`.
- **Evidence:**
  - `probe3`: rays at z 35.6 / 36.6 / 37.6 / 38.6 into the door hit `E_Entrance` / `MAT_Limestone` at u 535.58 across
    v −342.55 … −341.55.
  - The renders show a plain stone panel between the pilasters. The dark double door (`EF.quad` at w 0.02), its glazed
    panels and its pulls sit 0.16 m behind that face.
  - The reveal boxes (`sides="R"/"L"/"D"`) were clearly written for an opening that the frontispiece box then closes.
- **Fix:**
  - Build the frontispiece as three boxes:
    - s B0 … DC−0.95, full height.
    - s DC+0.95 … B1, full height.
    - s DC−0.95 … DC+0.95, from Z_LAND + DH (37.75) to the top.
  - The existing reveal boxes and door quad then show in a 0.16 m reveal.
  - Keep the door quad in `E_Entrance` (collided), so the walk stops at the door plane (u ≈ 535.42).
  - Re-run `renders/review/probe2.py`. Expected: rays stop at u ≈ 535.42 and the landing walk is unchanged (rise 0.15).

**2. The W terrace french door is invisible: the stone "surround" is a solid slab over it.**
- **Where:**
  - `src/facades.py`, W vestibule:
    `VEST_W.box(vs, s_d - 0.75, s_d + 0.75, 0.0, 0.22, zt_t, FL[1] + 2.60, LIME, sides="FLRT")`.
  - Door at G (516.75, −337.85) = world (376.9, −489.0).
  - Renders `w_terrace.png` (blank light panel in the vestibule) and `air_w.png`.
- **Evidence:** `probe3` rays at z 35.9–37.8 hit `W_Vestibule` / `MAT_Limestone` at u 516.53 (w 0.22). The white frame
  (w 0–0.04) and the glass (w 0.05) are behind it.
- **Fix:**
  - Make the surround a frame: two jambs at s_d ± (0.55 … 0.75) and a head from FL1 + 2.40 to FL1 + 2.60, each w 0 … 0.22.
  - Start the two steps at w 0.22, or keep them, since they sit below the sill.
  - The door glass stays at w 0.05, and the white frame becomes the visible door.

**3. The garage door is invisible: the tower skin runs across the door opening.**
- **Where:**
  - `src/facades.py`: edge 16 (N middle) skin, together with the garage block (`N_GarageFront`, `GD0`/`GD1` =
    u 524.30 / 521.30).
  - Door at world (389.8, −470.3), grade 31.98.
  - Render `n_garage.png`: a light limestone rectangle where the dark door should be.
- **Evidence:** `probe3` rays at z 32.3 / 33.3 / 34.2 hit `T_Facades` / `MAT_Limestone` at v −315.84 (w 0.14). The dark
  door quad is at w 0.02 and the slat detail at w 0.02–0.06, both behind it.
- **Fix:**
  - Add a void to edge 16 for the garage door: `VOIDS[16] = [(min(GD0, GD1), max(GD0, GD1), g_g + 2.40)]`. Compute GD0,
    GD1 and g_g before `skin()` runs, or put in the values directly.
  - `skin()` then leaves the door cell open. The floor-1 small windows (36.4+) are not affected.
  - The door quad at w 0.02 then reads in a 0.58 m deep opening in the white concrete front. That matches the dark
    opening in the 199 oblique.
  - Check that the collider still blocks at the door quad (it is in `N_GarageFront`, collided).

### MEDIUM

**4. The S and N middle top floor: the real top storey is a stone band with a row of about 8 windows, not two brick triples.**
- **Where:**
  - `src/facades.py`: edges 2 (S middle, u 519.85–532.10, v −366.02) and 16 (N middle, v −315.98).
  - The floor-10 openings come from the `LAYOUT` "T" groups (k = 10, z 64.00–65.60). `Z_BAND0`/`Z_BAND1` are 65.75–66.35.
  - World centres: S middle (393.0, −511.5), N middle (408.9, −470.7).
- **Evidence:**
  - In the 19-heading oblique (S) and the 199-heading oblique (N), the top row of the middle is a continuous light stone
    band from the 10th-floor sill to the parapet.
  - It holds a row of about 8 evenly spaced windows (pairs) and lines up with the stone attics of the pavilions.
  - The 6 rows below it hold the triples, as modelled.
- **Fix:**
  - On edges 2 and 16, make `mat_at` return LIME from FL[10] + 0.55 (≈63.70, about level with the pavilion `Z_ATTIC`
    63.80) up to Z_BAND1.
  - Replace the two floor-10 triples with 4 evenly spaced pairs ("P", half-width 1.10 → narrower at 0.85, centres at
    L·(k + 0.5)/4). Keep sill and head.
  - This is a small change in the skin. Check the collider (1.4k headroom).

**5. The W terrace's E edge is an unguarded 3.7 m drop into the W recess.**
- **Where:**
  - `M_TerraceW` (u 514.28–516.75, v −343.20–−330.20, top 35.35).
  - Its E edge at u 516.75 is open from v −343.20 to −339.10, between the terrace's S balustrade and the vestibule
    (world ≈ (375.8, −492.1)).
  - Balustrade code: `src/facades.py`, "W terrace". It only builds the S (v −343.20) and W (u 514.28) edges.
- **Evidence:**
  - `probe2` walks E from the terrace at v −342.5 / −341.0 / −339.5 and drops from 35.35 to 31.65–31.71 at u 516.8–517.0.
  - The DEM in the recess is 31.84–31.92.
  - The S and W edges correctly stop the walk at the balustrade (blocked at 36.33).
- **Fix:**
  - Add the same balustrade run (plinth, rail, end blocks in `W_TerraceBalustrade`; balusters in RAIL_DETAIL) along
    u 516.75, v −343.20 … −339.10, outward +u.
  - The return of the S balustrade then closes into the vestibule's S face.
  - If imagery later shows a stair down into the recess here, model that instead. NOTES lists terrace access as unknown.

**6. N (and S) middle floor-1 row: the real row has about 6–7 small windows. The model has 2 pairs.**
- **Where:**
  - `src/facades.py`, the `e in MIDDLE` branch: `for off in (-0.75, 0.75)` under each tall window. That gives 4 lights
    per face, at FL1 + 0.70 … + 1.70.
- **Evidence:**
  - In the 199 oblique the N middle shows a continuous row of small windows over the garage front, spread across the
    width, between the two tall windows as well as under them.
  - The S Street View described in NOTES shows "low windows at the shrub bed". The count was not given there.
- **Fix (N face at least):** put the small windows on a regular pitch across the middle: 6 lights at
  L·(k + 0.5)/6, 0.9 m wide. Keep the S face as is unless Street View shows otherwise.

### LOW

**7. Pavilion tops: the copper covers whole end bands and piers. The real copper is small caps on the corner piers.**
- **Where:**
  - Massing `M_Pav{SW,SE,NW,NE}_End` (1.6 m deep bands to 68.10) and `M_Pav*_Pier` (to 68.20). Their tops are
    `MAT_CopperRoof`.
  - Render `pav_se.png`.
- **Evidence:** the 109 and 199 obliques show small verdigris caps on the pavilion corners. The band between them is
  light stone. NOTES (massing) asked the facade pass to make this change, and it was not done.
- **Fix:** in `facades.py` (not the massing, so verify does not change), put a thin limestone cap slab over each band
  and pier top (+0.02, so it is not coplanar). Then add four small copper caps (≈0.9 × 0.9 × 0.35 m, a shallow pyramid
  or box) on the outer corners of each pavilion.

**8. Floor-1 windows at the high SE corner are clipped to grade + 0.20.**
- **Where:**
  - Edge 4 (SE pavilion S face, s 2.3–2.8): glass from 36.83–37.13.
  - Edge 5 (SE pavilion E face, s 1.3–5.8): glass at 36.56–37.33.
  - Grade at both is 36.6–37.1, against FL1 + SILL = 36.55.
  - Render `se_corner.png`.
- **Fix (optional):** where `add_open` clips more than 0.25 m off a floor-1 window, drop that window or turn it into an
  areaway light like the E drive. A sash sitting on the mulch reads wrong. Floor 1 is about 1.3 m below the SE grade, so
  the real building probably has areaways or no windows there.

**9. Lozenge brick insets are 2 mm in front of their stone faces.**
- **Where:** `diamond()`: the stone front at w0 + 0.050, the brick inset at w0 + 0.052. This applies to every lozenge
  in `T_WindowDetail` and `E_EntranceDetail`.
- **Fix:** move the inset to w0 + 0.065 (or recess it by building it at w0 + 0.03 with the stone face cut). 2 mm will
  shimmer in the runtime depth buffer beyond about 60 m.

**10. `hero/verify.json` is `ok: false`.** Expected. The export pass must run verify / export / pack / manifest with
`--accept-iou` and the NOTES reason (246 lidar-only cells: W tree belt, S shrub bed, NE trees).

## Notes for the export pass

- Fix 1–3 first. Without them the building has no visible door from any street.
- Collider headroom is 1.4k tris. The door fixes remove more skin than they add. Put the new trim and the copper caps in
  `*_DETAIL` collections or mark them `cm_collide = 0`. Defect 4 adds windows, so re-check `hero.mjs stats`.
- After the fixes, re-run `renders/review/probe2.py` and `probe3.py`:
  - The main door ray must stop at u ≈ 535.42 on the dark door (not limestone).
  - The W door ray must stop on the white frame or glass at u ≈ 516.71.
  - The garage ray must stop on the dark door at v ≈ −315.96.
  - The terrace E-edge walk must block at the new rail.
- Suggested manifest viewpoints (open paving; check that DSM ≈ DEM):
  - The E drive, head-on at the main door: G (546, −342) = world ≈ (403.1, −502.6), heading ≈ 289.
  - Frew St at the S front: G (526, −392) = world ≈ (367.8, −543.2), heading ≈ 19.
  - The N ramp at the garage: G (523, −303) = world ≈ (394.3, −458.1), heading ≈ 199.
- Manifest: `"cmu": false`. Sources: apartments.com building page and USGS 3DEP lidar (NOTES). Leave the architect out
  (unverified).

## Fixes after review (export pass, 2026-12-12)

All fixes are in `src/facades.py` (re-runnable, saves the .blend). The massing is unchanged, so the lidar numbers and
the shadow proxy are unchanged. `src/probe_pav.py` is a read-only helper that prints the pavilion band and pier extents.

| # | Defect | Fix | Check |
|---|---|---|---|
| 1 | Main E door hidden | The frontispiece is now three boxes: s B0..DC−0.95 and DC+0.95..B1 full height, DC±0.95 from the door head (37.75) up. The reveal, lintel and pilasters are unchanged. | `probe3`: rays at z 35.6–37.6 hit `E_EntranceDetail` dark leaves / glass at u 535.44–535.47. `probe2` collider ray stops at u 535.42 (door quad). Landing walk: max rise 0.15. Render `renders/export/e_door_close.png` shows the double door. |
| 2 | W terrace french door hidden | The surround is now a frame: jambs at s_d ± (0.55..0.75) and a head FL1+2.40..2.60, w 0..0.22. Both 0.175 steps are kept. | `probe3`: rays hit `W_VestibuleDetail` white frame (u 516.67) and glass (516.72). The collider ray stops at u 516.70. Render `w_terrace.png`. |
| 3 | Garage door hidden | `VOIDS[16]` = the door cell (u 521.30–524.30, to grade + 2.40), computed before `skin()`. The garage block reads `GAR_U` / `GAR_Z`. | `probe3`: rays at z 32.3–34.2 hit `N_GarageFront` / `MAT_MullionDark` at v −315.96. The collider ray stops at v −315.96. Ramp walk: no lip (rise 0.003). Render `n_garage.png`. |
| 4 | S / N middle top storey | `mat_at`: S/N middle is limestone from `Z_ATTIC` (63.80, the pavilion attic line) up. Floor-10 triples replaced by 4 evenly spaced pairs ("p", half-width 0.85) at L·(k+0.5)/4. | Render `n_face.png` / `s_front.png`: a continuous stone top band in line with the pavilion attics. |
| 5 | W terrace E edge open (3.7 m drop) | Third balustrade run along u 516.75, v −342.88..−339.10 (outward +u), abutting the S rail's end block and the vestibule. Plinth, rail and end blocks are collided; balusters are in RAIL_DETAIL. | `probe2` terrace E-edge walks at v −342.5 / −341.0 / −339.5 now block at the rail (36.33). The S and W edges still block. |
| 6 | N middle floor-1 row too sparse | N face: 6 small lights 0.9 m wide at L·(k+0.5)/6 over the garage front. The S face keeps its 2 pairs under the tall windows. | Render `n_face.png`. |
| 7 | Pavilion tops all copper | `R_PavilionCaps` (ROOFS_DETAIL, `cm_collide` 0): a limestone cap +0.02 over every end band and pier top, and 12 small verdigris caps (1.0 / 0.9 m box + shallow pyramid). Each pavilion gets one on each end-face corner, over the coping, and one on its pier. Extents come from the massing objects. | Render `pav_se.png`. |
| 8 | Floor-1 sashes on the mulch at the SE corner | `add_open` drops a window clipped by grade more than 0.25 m, or more than 0.10 m for full sash groups (S/P/T). Dropped: edge 4 single and edge 5 single + triple (floor 1, SE corner). The S middle low windows at the shrub bed (Street View) are kept. | `DROPPED` printout. |
| 9 | Lozenge inset z-fight | Inset moved from w0+0.052 to w0+0.065. | |
| 10 | verify `ok:false` | `hero.mjs verify --accept-iou "<vegetation reason>"`; the waiver is in `metrics.iouWaiver`. | verify.json `ok: true`, `gate_missed` []. |

After the fixes:
- verify: iou_lidar_tolerant 0.8333 (waived: trees and shrubs), roof median 0.05 m, p95 0.34 m, bias −0.02, 0
  model-only cells. Targets missed: iou only.
- stats: 24,221 tris, 36 objects, 8 materials. Shadow 604 / 3k. Collider 14,908 / 16k. Glass naming ok, no signs.
- pack: `public/models/park_mansions.glb`, 742 kB, 8 meshes / 8 primitives, `--glass-id` (8 open / 826 punched),
  `hero/pack.json` ok.
- manifest: `data/heroes/park_mansions.json`, `cmu: false`, no `hideProcedural` (no other OSM building inside
  the footprint), 3 viewpoints (E drive at the main door, Frew St S front, the garage ramp from Tech St), sources.

Note: `probe2`'s `wdoor` / `mainE` "walks" are heightfield probes that cast down from z+1.8. They cannot see a wall
taller than that, so they pass "through" the vestibule and the pavilion. The horizontal collider rays above are the
wall check.
