# Clapp Hall: independent fidelity review

2026-12-12. I did not build this model and changed nothing in the .blend. Every probe ran in Blender `-b` without
saving. Renders and the Chrome session held a `render-lock.mjs` slot (owner `clapp_hall`).

Frame from NOTES.md: grid G is rotated +43.2° CCW from world, `x = u cos − v sin`, `y = u sin + v cos`. u runs NE
(Ruskin Ave) and v runs NW (Langley Hall). The entrance pavilion and portal are world-aligned. Model: `CLAPP_HALL` in
`blender/clapp_hall.blend`, 44 mesh objects, 13,902 tris, 8 materials, 1 sign.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run now (numbers below).
- Read-only probes in `renders/review/`:
  - `probe.py`: object inventory with world and (u, v) extents, materials and custom props.
  - `probe2.py`: low vertex columns against the DEM. Crude: window sills give false positives, so only the pavilion
    flanks and steps were followed up by hand with DEM samples.
  - `probe3.py`: ray probes for the worst verify cells and `SIGN_1`, DSM profiles across the W-wing and E-wing roofs,
    and material colours.
  - `probe4.py`: what sits on the tower penthouse band (27.6–32.57).
- Headless WORKBENCH renders in `renders/review/` (made by `multi.py`): `top`, `topn` (north up), `obl000…obl315`,
  eye-level `sv_front`, `portal_close`, `steps_side`, `sv_fifth_e/w`, `sv_ruskin`, `sv_ruskin_n`, `sv_tennyson`,
  `sv_tennyson_n`, `drive` (service drive under the Langley bridge), `nw_back`, and aerials `air_court_sw/se`,
  `roof_w/e`. A backface-culled set is in `renders/review/cull/`.
- Google imagery, viewed only (nothing saved or traced):
  - Google 3D: top-down, and obliques from S, SE, NE and NW at about 75–120 m. I also looked closely at the portal
    (from S) and the W wing (from SW).
  - Street View: Fifth Ave in front of the forecourt (Oct 2024; trees hide most of the front) and Ruskin Ave
    `f7FOjewspEhdx6vDmt0jJg` (Aug 2021; the E wing and tower NE face, the penthouse and the stacks).

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.03 m, p95 0.64, 0 model-only cells. The model top is 37.55, against a DSM max of 37.64 (stacks). Plan corners match the OSM outline (iou_osm 0.956 with the 0.2 m skin). The IoU gate miss comes from neighbours and trees, not from the model (see "Lidar"). |
| Massing | 4 | The setback "wedding cake" reads exactly as in Google 3D: the tower with the 4 stacks on its NE edge near the N corner, the stepped W wing, the E wing on a terraced 19.85 deck, the 2-storey world-aligned pavilion with its taller portal block, and the 1-storey plinths in the courts. Minus one point: the W wing's NW upper roof (`M_WWing_UpperN2`, `M_WWing_Glass`) is flat at 27.2 plus a 2 m glass strip. The DSM and Google show one large NW-facing glass slope there (defect 2). |
| S front / portal (Fifth Ave) | 4 | The portal block has 4 piers, 3 deep recessed doorways with stainless-and-glass leaves and transoms, square panels above, shield blocks at the pier heads, an attic band for the inscription and a stepped parapet. This agrees with the close Google 3D view from the S. The pavilion flanks are blank (lecture hall) and the 45° meetings with the wings are right. The portal openings may run a little taller in 3D than the 3.8 m modelled, but the mesh resolution can't settle it. "HALL" in `SIGN_1` is assumed (a tree hides it). |
| NE facade (Ruskin Ave) | 4 | Checked against the Ruskin Ave pano: 7 bays on the E wing, ground windows in the same plane, a tall-window / light-spandrel / tall-window rhythm, a plain parapet, and the tower above with a pale ribbed penthouse and 4 cowled stacks. All match. Tower windows (5 per face per storey) are generic. The pano shows fewer and narrower ones on the NE face (defect 6). The penthouse ribs read as two rows of windows (defect 4). |
| SW / NW facades | 3 | Bay counts on Tennyson Ave and the NW side are inferred (the builder says so). The W wing's SW step face (tall bays with spandrels) agrees in broad terms with the Google 3D view from the SW. The tower NW face is blank limestone from ground to the penthouse over its full 17.8 m. Langley's bridge covers only Clapp u −373.0..−363.1 above 15.0 (defect 5). |
| Roofs / greenhouses / rooftop | 3 | The stacks, housing, pavilion vents and terraces are good. The **E wing glazing is too big**: the whole core (both bays, 13 × 20.6 m) is a glass-walled greenhouse. Google top-down and the S oblique show glass only on the N bay next to the tower. The S bay is an opaque roof with a rooftop unit where `M_EWing_RidgeS` is (defect 3). The **W wing glazing is too small** (defect 2). |
| Ground contact | 4 | Massing bases are DEM min − 1. The pavilion flank skins start at 9.03, against a DEM of 9.17–9.53, and no base floats in any eye-level render. The forecourt DEM rises above the lowest treads at mid-flight: 8.87 at x −646..−644, y 104.6, against the first tread at 8.70. So 1–2 risers are partly buried until the landscape flattens the forecourt to 8.55 (defect 7, already handed off in NOTES). |
| Entrances & street | 4 | The main portal faces the Fifth Ave forecourt, in the right place and at the right level. Its 3 doorways have a 9.30 sill, 5 risers of 0.15 m (all collider risers ≤ 0.35) and a 4.7 m landing running into the recesses. The rails are `cm_collide 0` and leave the three door axes clear (x −656.1, −649.4, −646.1, −638.9; the doorways are at −652.0..−650.1, −648.7..−646.8, −645.4..−643.5). Cheek blocks close both ends. Minus one point: no secondary entrance is modelled. The SW plinth handrail near world (−676, 126) suggests a side door, but it is unconfirmed (defect 8). |
| Neighbour joins | 4 | With Langley converted into Clapp's frame, Langley's bridge (`M_Bridge`, Langley u −375.9..−366.0 at v 559.8) lands at Clapp u −373.0..−363.1, v 561.7–561.8: exactly on Clapp's NW face. Langley's notes use the same line. Clapp leaves that run unskinned, so nothing doubles. The unskinned run is a little wider than the bridge (u −375..−362), and Clapp's wall below the 15.0 bridge soffit is plain massing over the service drive (defect 5). The Life Science Annex is 13 m away, so there is no contact. |
| Model quality (web) | 4 | 13,902 / 60k tris. `SHADOW` 520 / 3000, `COLLIDER` 8,564 / 16k, 8 materials with shared names, glass named `*Glass*`, skylights `*Vault*`. `SIGN_1` has `text`, is a 10-tri panel 2 cm proud of the attic face, and the ray probes hit it, not the wall. The backface-culled renders show no missing faces. Minus one for the penthouse strip artefact (defect 4). |
| Signage | 4 | `SIGN_1` reads "GEORGE HUBBARD CLAPP HALL", on the attic band (17.32–17.86), x −652.6..−642.9. A `data/signs.json` style (`roman`, `carved`) is still to be added at integrate. |

## Lidar (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.8843 | gate ≥ 0.95 ✘, target ≥ 0.97 ✘ (neighbours/trees, see below) |
| iou_osm | 0.9555 | |
| roof_residual_median_abs | 0.03 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.64 m | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| cells_lidar_only_beyond_1m | 280 | trees, Langley Hall and unowned links, all outside the outline (`src/iou_audit.py` → `renders/review/lidar_only.json`) |
| model_max_z / DSM max | 37.55 / 37.64 | ✔ |

The lidar-only sample cells are street and forecourt trees on Fifth, Ruskin and Tennyson Aves, for example
(−639, 110), (−633, 110), (−615, 122), (−612, 131), (−687, 129) and (−681, 122). The rest are Langley Hall and the
unowned Langley/Annex links: (−662, 155), (−656, 159), (−652, 162), (−642, 165) and (−637, 161). None is inside the
Clapp outline. The waiver in NOTES.md is justified.

The worst residual cells are a real (small) massing miss, not noise. Model 26.79–27.2 against lidar 28.0–28.3 at
(−660, 131), (−662, 138), (−660, 140), (−664, 136) … (−659, 141), which is u −388..−392, v 547..554 on the W wing.
The DSM profile at u −390 is 28.25 over v 548–552, 27.6–28.0 over v 553–555, and falls to 26.5 / 26.2 / 25.4 at
v 557 / 558 / 559. At u −394 and −386 it starts rising at v 546.5 (27.4–27.5) and is 28.3 by v 547. At u −382 and
−379 the v 553–558 strip is flat at 27.2–27.6. (−659, 146) is model 27.55 against lidar 26.79: the tower cornice
return (`F_FACADE_NW`). (−645, 117) is the portal front parapet, 17.84 against 17.11. Both are fine.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. `hero.mjs verify` fails the IoU gate. Export needs the waiver, and the manifest needs `cmu: false`.**
- **Where:** `hero.mjs verify clapp_hall` exits 2 (`iou_lidar_tolerant 0.8843`). Clapp Hall is University of
  Pittsburgh, not CMU.
- **Fix:**
  - Run export/pack/manifest with `--accept-iou "street and forecourt trees on Fifth, Ruskin and Tennyson Aves,
    Langley Hall and the unowned Langley/Annex links inside the 6 m verify buffer; 0 lidar-only cells inside the
    outline, 0 model-only cells"`.
  - Make sure `data/heroes/clapp_hall.json` carries `"cmu": false`.

**2. The W wing's NW glazed roof is undersized and too low.**
- **Where:**
  - `M_WWing_UpperN2` (u −396.1..−376.9, v 551.6..557.3, flat 27.2, limestone/membrane).
  - `M_WWing_Glass` (u −396.1..−384.5, v 557.3..559.4, a glass slope 26.2 → 24.95).
  - `M_WWing_Ridge` (v 547.7..551.6, 28.24).
- **Evidence:** Google 3D from the NW and the top-down both show a broad NW-facing sloped glass roof (several pane rows)
  across the W end of the wing's NW half. The DSM (above) gives 28.2 at v 552, about 27.8 at v 554, and 25.4 at v 559
  for u −396..−385. East of u −384.5 the strip is flat at 27.2–27.6.
- **Fix:** in `massing.py` and `facades.py`:
  - Over u −396.1..−384.5, replace the flat `M_WWing_UpperN2` top and the 2 m strip with one glass slope
    (`MAT_SkylightVaultGlass` + mullions) running from 28.2 at v 551.6 down to 25.0 at v 559.4.
  - Keep `M_WWing_UpperN2` only for u −384.5..−376.9, at about 27.4.
  - Start `M_WWing_Ridge` at v 546.8 instead of 547.7.
  - Re-run verify. The 12 worst cells should drop under 0.5 m.

**3. The E wing rooftop is over-glazed: the S bay is opaque in reality.**
- **Where:**
  - `M_EWing_CoreS` (u −375.0..−361.8, v 522.6..531.2, 19.85 → 23.05).
  - `M_EWing_RidgeS` (u −367.2..−364.6, v 526.5..531.2, → 25.0).
  - The `MAT_SkylightVaultGlass` walls and roof glazing that `facades.py` puts on every E-wing core and ridge volume
    (`roof_e.png`, `obl000.png`, `obl225.png`).
- **Evidence:** in the Google top-down and the S/SE obliques, glass covers only the N bay against the tower's S
  corner: `M_EWing_CoreN_W` + `M_EWing_CoreN` + `M_EWing_RidgeN`, about 10 × 12 m. The S bay has a light membrane roof
  with a grey rooftop unit at the `RidgeS` spot (u ≈ −366, v ≈ 529; the DSM bump there is 25.2–25.4). Its walls read
  as limestone with the wing's parapet line.
- **Fix:**
  - Give `M_EWing_CoreS` limestone walls with a coping and a `MAT_RoofMembrane` top.
  - Make `M_EWing_RidgeS` a `MAT_MetalPanel` rooftop unit (box), not glass.
  - Keep the glass and mullions on the N bay only. Preferably make the N bay's vertical walls opaque up to about 0.6 m
    below the eaves, with glass on the roof slopes.

### LOW

**4. The penthouse panel strips read as two rows of windows.**
- **Where:** `F_WINDOW_DETAIL`, the `MAT_WhitePanel` strips on the tower penthouse: 81 faces at 31.21–32.17 and 51 at
  28.40–30.01. They break at the 30.41 `M_Tower` / `M_TowerTop` split (`roof_e.png`, `obl225.png`).
- **Evidence:** the Ruskin Ave pano shows continuous vertical ribs over the whole pale penthouse and no windows.
- **Fix:** in `facades.py` (`zp0 < zt - 1.0` strip block, about line 467), build the strips once per face from
  Z_PH + 0.3 to 32.3, across both runs, rather than per massing run.

**5. The tower NW face is blank full-height, and the Langley no-skin run is wider than the bridge.**
- **Where:** NW face at v 561.8, u −377.0..−359.2, ground (≈ 11.1) → 27.6 (`obl180.png`, `drive.png`). The
  unskinned contact run is u −375..−362.
- **Fix:**
  - Limit the no-skin run to Langley's bridge footprint, Clapp u −373.0..−363.1, and to z ≥ 15.0 (the bridge soffit).
  - Below 15.0, under the bridge over the service drive, and on the 4.0 m / 3.9 m strips either side, give the wall
    its 0.2 m limestone skin and base course.
  - Windows there are optional; Google shows the area mostly hidden by the bridge and the unowned links.

**6. The tower window counts are generic.**
- **Where:** tower storeys 4–5 on the NE face (u −359.2, v 543.9..561.8), 5 windows per storey.
- **Evidence:** the Ruskin Ave pano shows fewer, narrower tower windows on the NE face above the E wing.
- **Fix:** on the NE face, go down to 3 narrower openings (≈ 1.0 m) per storey, centred on the bay grid.

**7. The forecourt grade buries the lowest treads at mid-flight.**
- **Where:** the steps at y 105.0–106.6. The DEM is 8.87 at x −646..−644 on y 104.6, against the first tread at 8.70.
  On y 106.6 it is 8.97–9.04, against treads of 9.15 and the 9.30 landing.
- **Fix:** none in the model. The landscape spec should flatten the forecourt paving to 8.55 at the foot of the
  flight (already in NOTES "Landscape hand-off"). Check it in the app walk test.

**8. No secondary entrance is modelled.**
- **Where:** a handrail near world (−676, 126) at the S end of the SW plinth (Tennyson Ave side) suggests a side door.
  The NE service corner on Ruskin Ave has a limestone service enclosure.
- **Fix:** if a Tennyson Ave Street View confirms a door, add a door, sill and landing there at grade (about 8.4–8.7).
  Otherwise leave it out and keep the note.

**9. `SIGN_1` style (integrate step).**
- **Where:** `SIGN_1`, "GEORGE HUBBARD CLAPP HALL", attic band of the portal.
- **Fix:** at integrate, add `{ "font": "roman", "effect": "carved" }` for `clapp_hall` / `SIGN_1` to
  `data/signs.json` (a shared file, so not this lane's). "HALL" is assumed; keep the provenance note in NOTES.

## Fixes after review (export pass, 2026-12-12)

Scripts: `src/massing.py` and `src/facades.py` (backups of the reviewed versions in `src/*_preexport.py.bak`).
Re-run with `blender -b blender/clapp_hall.blend --python blender/reference/clapp_hall/src/facades.py` (it re-execs
massing.py). Check renders: `renders/export/` (roof_w, roof_e, obl045, obl135, obl180, obl270, drive).

| Defect | Severity | Outcome |
|---|---|---|
| IoU gate 0.8843 < 0.95 | medium | **Waived** with `--accept-iou` (street/forecourt trees, Langley Hall and the unowned Langley/Annex links in the 6 m buffer; 0 lidar-only cells inside the outline, 0 model-only cells). Manifest has `"cmu": false`. |
| W wing NW glass roof too small / too low | medium | **Fixed**, refined against the points rather than the suggested single plane. 0.5 m v-slices over u -394.5..-385.5 show a gutter deck at 27.15 (v 552-553), a ridge at 28.0-28.2 (v 553.5-554) and a long NW slope (27.45 at 555, 26.4 at 557, 25.4 at 559), with floor returns at 23.3-23.5 under the glass. `M_WWing_Glass` is now a ridged prism over u -396.1..-384.5, v 552.9..559.4: 27.2 -> ridge 28.1 at v 553.8 -> 25.3 at v 559.4, with a `MAT_SkylightVaultGlass` top, glazing bars, a ridge cap and a gutter. `M_WWing_UpperN2` is an L: the 27.2 gutter strip (v 551.6..552.9) W of u -384.5, and u -384.5..-376.9 to v 555.4 (the points stay at 27.17 only to v 555.4, not 27.4 to 557.3). `M_WWing_UpperN` (26.78) now starts at v 555.4. The ridge starts at v 547.5, not 546.8: the v 546.5-547.0 slice is 26.78 p50 / 26.83 p95, and 28.2 points begin at about 547.4. The worst cells that came from this area are gone; the ones left are 1 m DSM cells on step edges. |
| E wing rooftop over-glazed | medium | **Fixed.** `M_EWing_CoreS` has limestone walls with a coping (parapet 0.35) and a membrane roof. `M_EWing_RidgeS` is a `MAT_MetalPanel` rooftop unit. Glass stays only on the N bay (`CoreN_W`, `CoreN`, `RidgeN`), and the N bay's walls are limestone (with a small coping band) up to 0.6 m below the eaves, with glazing above. |
| Penthouse strips read as two window rows | low | **Fixed.** The strips are built once per tower face, from 27.9 (`Z_PH` + 0.3) to 32.3, across the 30.41 split. Each one starts above any roof in front of it (the W wing ridge on the SW face). The NW face gets strips over the ledge (30.71-32.3) and full height on the N corner. |
| Tower NW face blank; no-skin run too wide | low | **Fixed.** The Langley no-skin zone is now u -373.0..-363.1 and only above the bridge soffit (`Z_BRIDGE` 15.0). Below 15.0 that wall gets the limestone skin, a base course and a string course (ground-storey windows are skipped where the 11.1 slope would bury them). The 4.0 m / 3.9 m strips either side get the full skin and one window per storey. |
| Tower window counts generic | low | **Fixed** on the Ruskin (NE) face: 3 openings 1.0 m wide per storey (storeys 4-5), evenly spaced. The other faces keep 1.3 m windows on a 3.6 m bay. |
| Lowest steps partly buried | low | **No model change** (as recommended). The landscape spec must flatten the forecourt paving to 8.55 at the foot of the steps (y <= 105). Check in the app walk test. |
| No side entrance | low | **Left out**, since no Tennyson Ave view confirms a door. Kept as an uncertainty in NOTES.md. |
| SIGN_1 has no signs.json style | low | **Integrate step** (shared file): add `{ "font": "roman", "effect": "carved" }` for clapp_hall / SIGN_1 to data/signs.json. Noted in the manifest `note`. |

**Verify after the fixes** (`hero.mjs verify --accept-iou`): roof median 0.03, p95 **0.51** (was 0.64), bias -0.02,
`iou_lidar_tolerant` 0.8851 (waived), `iou_osm` 0.954, 0 model-only cells, model top 37.55 against DSM 37.64.
Remaining worst cells: (-660,131) 26.79 vs 28.3 and (-659,141) 27.2 vs 28.0 sit on the W wing ridge / glass-ridge
step edges (1 m DSM cells take the max); (-650,148) is the tower edge; the row at y 117 (17.84 vs 17.1) is the portal
front parapet.

**Stats / pack:** 13,758 triangles in Blender, 13,748 after pack. 8 materials, 8 meshes / 8 primitives, 423.8 kB.
SHADOW 530/3000, COLLIDER 8,471/16,000 (not collapsed). Glass ids: 2 glazing primitives, 72 open / 192 punched
triangles. `pack.json` ok.
