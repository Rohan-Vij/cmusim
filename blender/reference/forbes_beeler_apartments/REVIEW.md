# Forbes Beeler Apartments: independent fidelity review

Reviewer pass 3, 2026-12-03. I did not build this model and changed nothing in it: the .blend was never saved. Probes
ran in Blender `-b` with no `save_mainfile`:
- `renders/review/audit.py`: object audit, massing closure, buried glass, coplanar scan and lidar-only
  classification. Output in `audit.txt` and `lidar_only.json`.
- `renders/review/multi.py`: the review renders.
- Two scratch probes, not kept: a ray-pick of render pixels and a dump of the lobby skin faces.

Every render and the one Chrome session held a `render-lock.mjs` slot (owner `forbes_beeler_apartments`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (−5.49°):
`u = x cos + y sin` (east along Forbes), `v = −x sin + y cos` (north; Forbes face = low v). World (x, y) is given where
it helps. Model: `FORBES_BEELER_APARTMENTS` in `blender/forbes_beeler_apartments.blend` (100 mesh objects, 20,438 tris,
8 materials, `SIGN_1`), built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify forbes_beeler_apartments --accept-iou "<existing reason>"` and `hero.mjs stats
  forbes_beeler_apartments`, re-run 2026-12-03: identical to the facade pass.
- `src/_pts.npy` (ref.json points): a 1 m max-z / min-z grid over the core and its rooftop well, u 515–536,
  v −34…−6.
- WORKBENCH renders in `renders/review/` (REF hidden except the terrain):
  - Overviews: `top`, `obl000`…`obl315`, `roof`, `well`.
  - Eye level: `forbes_xq`, `forbes_xq_w`, `forbes_w`, `porch_330`, `porch_355`, `porch_20`, `market`, `beeler`,
    `beeler_n`, `court`, `entry`, `lobby_sw`, `lobby_e`, `core_se`, `hill_n`, `hill_ne`, `west`.
  - `forbes_w` looks along the S face, not at the W end: the pano stands E of the end wall.
- Google Street View, Nov 2024. Viewed only; nothing was saved or traced.
  - Forbes Ave pano `xqDs4bez…`, heading 0: the bar face between the W end and the 2nd oriel. I counted the windows.
  - Pano `dGPC1k_k…`, heading 330: the W segment of the bar.
  - Pano `GgDY2R6l…`, headings 330 (fov 50) and 345: the core, the glass stack, the white SE drum, the porch, the
    lobby, the court faces and the market.
  - Pano `2OapsoDB…`, heading 30: the market corner and the "scotty's market" letters.
  - Beeler St pano `ixQnyriG…`, heading 280: the Beeler face and the slot.
- Google satellite (top-down, 2026): the roofs, the core well and the lobby roof. Google 3D obliques could not be
  aimed reliably by URL this session, so the N (hill) faces rest on the facade pass's obliques. See the hill row below.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.04 m, p95 0.29 m, bias −0.04, 0 model-only cells. `model_max_z` 39.16 against DSM 39.97 (a tree). Bar, core, north band, east wing and tower sit on the lidar edges. Tolerant IoU 0.9447 misses the 0.95 gate; the waiver holds (classification below). No other OSM way or sim building overlaps the footprint (checked `public/data/buildings.json` with a 4 m buffer), so `hideProcedural` needs nothing extra. |
| Massing | 4 | Bar with the bowed W end, three study-bay oriels, the core one storey higher, the north band, the hipped east wing, the raised market tower with its curved SW corner, the lobby and the porch, all as in the satellite view and Street View. Two errors: the core's SE corner is a straight chamfer where the lidar and Street View show a convex white drum (defect 3), and the rooftop well has two units where it holds a bank of units (defect 2). |
| Forbes (S) face of the bar | 5 | `forbes_xq` matches pano `xqDs4bez`. Each run between the oriels is n n n W n n · n n. The W run is n n n W n n n. Three window rows (floors 2–4) over plain brick and the planting beds. Dark box surrounds, glass oriels with grey bands from the floor-2 sill to the parapet. Two columns between the 3rd oriel and the core, and one brick column at the glass stack. |
| Core and glass stack | 3 | The stack is right: four glass tiers, grey spandrels, sunshade ledges, grade to 35.4, canted corners. The greige panel above the bar is right. The white SE corner is a flat chamfer with an outlined blank panel at the top, and the real one is a full-height curved drum (defect 3). |
| Lobby, porch, entry | 2 | S face: glazing and the double doors are right, the canopy is correct in plan and height, and the green roof is in place. The lobby's E and W faces are wrong: an opaque dark wall with a 0.4–0.8 m glass sliver, and transom bars floating 0.4–1.4 m above the roof (defect 1). The canopy soffit is dark; the real one is warm wood (defect 7). |
| East wing (court + Beeler) | 4 | Court face: tall narrow windows on floors 2–4 and the market storefront under the walk canopy, as pano `GgDY2R6l` heading 20 shows. Beeler face: four rows where the street falls, with the glazed slot at the tower joint, as pano `ixQnyriG` shows. The light base course along the Beeler foot is missing (defect 8). |
| Market tower | 4 | Greige striated panel, curved SW corner, curtain wall in tiers with sunshade ledges, a plain panel strip E of the glass on the Forbes face, the panel band and thin canopy, and the storefront, all as pano `2OapsoDB` shows. I could not confirm how far the curtain wall runs N on the W face (defect 9). |
| Hill (N) faces and W end | 3 | Brick, floors 3–4 above the slope on the N faces, and the W end in brick with three window columns. These are plausible and agree with the lidar, but Street View does not reach them and I could not check them in Google 3D this session. Their rhythm is the builder's assumption (NOTES "Uncertain"). |
| Roofs | 4 | Bar, north band and wing standing seam falling away from the court, the hip line, parapets and coping, the green lobby roof and the porch canopy all match the satellite view. The core well is under-filled (defect 2). |
| Ground contact | 4 | `audit.py` found no buried facade glass. The only BURIED rows are massing glass below the DEM (`M_CoreBay`, `M_Lobby`), which the skins cover. Skins run 0.2–7 m below the DEM, so nothing floats. Exception: the lobby E and W glazing is held to the highest grade along each face, 2.6 m above the low end (defect 1). |
| Model quality (web) | 4 | 20,438 / 60k tris. 8 shared material names. Glass is named `MAT_GlassDark` / `MAT_GlassLight` (double-sided); opaque materials are back-face culled. SHADOW 638 / 3,000, COLLIDER 15,420 / 16,000. Every massing volume is closed. Every DETAIL / ROOF / SIGN object has `cm_collide = 0`. About 700 coplanar sill / reveal face pairs will z-fight (defect 4). |
| Signage | 5 | `SIGN_1` is a 3.0 × 0.48 m plain panel (12 tris) with `text` = "scotty's market". The wording and lower-case styling match pano `2OapsoDB`, and the panel sits on the greige band above the storefront. No other legible lettering, so no other `SIGN_`. |

## Lidar metrics

`hero.mjs verify forbes_beeler_apartments` (re-run 2026-12-03, unchanged):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.041 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.29 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.041 m | |
| iou_lidar (raw) | 0.8822 | |
| iou_lidar_tolerant | **0.9447** | ≥ 0.95 gate ✘ (waiver), ≥ 0.97 target ✘ |
| cells lidar-only > 1 m | 242 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 39.16 / 39.97 | |

The 15 worst roof cells are all in the core's rooftop well: world (518…522, −79…−75), grid u 521–527, v −28…−24.
The model there is 35.5 and the DSM 38.2–38.9. They are not well-floor smear. My 1 m grid of the raw points shows max z
37.9–39.0 with min z 35.5 in every cell of u 519.5–530.5, v −28.5…−24.5. The satellite view shows a bank of dark
mechanical units (about 2 rows of 4–5) inside the white screen. That is real equipment the model leaves out (defect 2).

My classification of the 242 lidar-only cells (`audit.py`, same masks as verify), all in the ring outside the
footprint:
- 159 multi-return (trees).
- 33 "solid" > 4 m. Almost all are sparse 1–9-point hits 5–13 m over grade at v +1.5…+6.7, N of the north band, in
  the wooded Penton Rd hillside. One is a smear cell at (568.8, −53.8) S of the tower.
- 27 DSM-only, with no points (crown edges, and the no-return cells in front of the glass stack).
- 21 low < 4 m: shrubs and lamps on the hill path at v −10…−3, two cells in front of the glass stack and the porch
  (u 527, v −38.7; u 532.3, v −30.2), and shrubs on the Beeler slope.

None is a missing part of the building, so the waiver reason stands. Adding the unit bank (defect 2) leaves these
counts unchanged and lowers the roof p95.

## Prioritized defects

### HIGH

**1. Lobby E and W faces: the glass is a thin sliver in a dark wall, and the transom bars float above the roof.**
- **Where:**
  - `F_Lobby_E1_skin` / `F_Lobby_E1_detail`: u 549.9, v −27.25…−18.25 (world ≈ (545.2, −75.3)).
  - `F_Lobby_W3_skin` / `F_Lobby_W3_detail`: u 533.5, v −27.25…−21.59, the lobby face in the notch under the core's
    SE corner (world ≈ (528.7, −75.3)).
  - Renders `lobby_e.png`, `court.png` (the dark rod above the canopy corner), `lobby_sw.png` and `core_se.png`.
- **Evidence:**
  - The skin dump has `MAT_GlassLight` only at z 22.85–23.68 on the E face and z 23.26–23.68 on the W face. The rest of
    each face is `MAT_MullionDark` from grade (DEM 20.26 at v −27, rising to 22.5 at v −19) to the roof.
  - The head bars are separate islands: E face z 25.60–25.68, v −27.25…−18.25; W face z 26.01–26.09. The lobby roof edge
    is 24.6–25.2, so the bars float 0.4–1.4 m in the air. A ray-pick of the "rod" in `court.png` / `lobby_e.png` hits
    `F_Lobby_E1_detail` at z 25.6.
  - The mullions are 0.4–0.8 m stubs.
- **Cause (`facades.py`):**
  - Line 829: `g = W.ground(w=1.0, fn=max) + 0.05` takes the highest grade along the whole sloping face as the sill.
  - Line 830: `zt = min(W.ta, W.tb) - 0.75` sets the head.
  - Line 841: the transom box at `g + 2.75`, which ends up above both `zt` and the roof.
- **Fix:**
  - Step the lobby glazing per 1.5 m panel. Each panel's sill is the max DEM under that panel + 0.05, so the E face
    steps from ~20.3 up to ~22.6. The head is the roof edge at that panel minus 0.25 (under the fascia), not
    `min(ta, tb) − 0.75`.
  - Draw the transom only when `g + 2.75 < head − 0.2`, and clamp it to the head otherwise.
  - Run the mullions over the full panel height.
  - The S face is unchanged by this, since its grade is flat.
  - If the E face is believed solid (NOTES: "whether the lobby's E face is all glass"), make it one material from
    grade to the fascia with no sliver. Either way, remove the floating bars.

### MEDIUM

**2. Core rooftop well: the mechanical unit bank is missing.**
- **Where:**
  - `M_CoreUnitW` / `M_CoreUnitE` (massing.py `CORE_UNITS`, lines 77–81). The well floor is 35.5 over u 518.6–531.2,
    v −28.9…−22.2 (world centre ≈ (520.6, −76.5)).
  - Renders `top.png`, `roof.png` and `well.png`.
- **Evidence:**
  - Raw lidar max z per 1 m cell: 37.9 along v −28.5 (u 519.5–527.5); 38.2–39.0 for v −27.5…−24.5 across
    u 519.5–531.5; mixed 35.5–38.3 at v −23.5…−22.5. Min z is 35.5 throughout, so units stand on the floor with gaps.
  - The satellite view shows a grid of dark units in the S half of the core inside the white screen.
  - The model has only a W unit (top 37.75; lidar says ~38.0 at u 519.5–522.5, v −21.5…−17.5) and a thin E unit
    (38.25).
- **Fix:**
  - Add a unit bank as 2 rows × 4 boxes, u 521.6–529.4, v −28.4…−24.4, top 38.60, with 0.3 m gaps.
  - Use `MAT_MetalPanel`. Put it in `_ROOF_DETAIL` with `cm_collide = 0`, or in the massing if the shadow should
    carry it.
  - Raise `M_CoreUnitW` to 38.0.
  - Re-run verify: the 15 worst cells and the roof p95 should drop.

**3. Core SE corner: a straight chamfer where the building has a convex, full-height white drum.**
- **Where:**
  - `CORE_RING` (massing.py line 72) chamfer (530.40, −30.48) → (533.60, −21.00).
  - The same edge in `M_CoreUpS` / `M_CoreUpE` (lines 363–364) and `M_CoreParapet`.
  - The skin `F_Core_E1_skin`: u 530.46–533.73, v −30.61…−20.94, white panel plus the glazed slot.
  - Renders `porch_330.png`, `core_se.png` and `porch_355.png`.
- **Evidence:**
  - Massing.py's own lidar edge fit is convex: u max 531.37 at v −30, 532.12 at −28, 532.98 at −25 and 533.47 at −22.
    The straight chamfer is up to 0.9 m inside it at v −28 (531.24 against 532.12) and 0.7 m inside at v −25.
  - Street View pano `GgDY2R6l`, heading 330, shows a curved off-white drum E of the glass stack, rising to the core
    parapet with a narrow vertical window strip.
  - In `core_se.png` the top of the chamfer shows an outlined blank rectangle. `M_CoreUpE` and `M_CoreUpN` are coplanar
    there with `M_CoreParapet` / `M_CoreBase` (audit COPLANAR rows at u 533.6).
- **Fix:**
  - Replace the chamfer in `CORE_RING`, `M_CoreUpS`, `M_CoreUpE` and the parapet ring with a polyline through the
    lidar points: (530.40, −30.48) (531.37, −30.0) (532.12, −28.0) (532.98, −25.0) (533.47, −22.0) (533.60, −21.0).
    Add 2–3 intermediate points if the arc needs smoothing.
  - Keep `MAT_WhitePanel` and the glazed slot (facades.py line ~670) on the middle facet.
  - Remove the internal coplanar faces at u 533.6 between `M_CoreBase`, `M_CoreUpN`, `M_CoreUpE` and
    `M_CoreParapet`.
  - This also narrows the lobby W-face notch of defect 1.

**4. Window sills z-fight with the skin reveal floors (about 700 coplanar face pairs).**
- **Where:** `audit.txt` COPLANAR rows (normal +z, 0.11 × 1.05 m overlaps, one per window):
  - `F_Bar_S0_skin`/`_detail`: 156.
  - `F_Bar_N2`: 120.
  - `F_Tower_W0`: 107.
  - `F_EW_E3`: 94.
  - `F_NB_N6`: 64.
  - `F_NB_S3`: 60.
  - `F_EW_W0`: 58.
  - `F_NB_N5`, `F_NB_W0`: 12 each.
  - `F_Core_S0`: 8.
  - `F_Bar_W4/W7/W10`: 6 each.
- **Cause:** facades.py `window()` line 552. The sill box top is at `za`, the same z as the skin's upward reveal floor
  (`rect_z(..., za, 1, ...)`, line 531), and the two overlap in depth.
- **Fix:**
  - Raise the sill box top to `za + 0.01` and the transom/glass bottom with it, or drop the reveal floor to
    `za − 0.01`.
  - Do the same for the head box bottom against the reveal ceiling at `zh`.
  - This is most visible from the hill path and from upper storeys of neighbours.

### LOW

**5. Other coplanar slivers.**
- Vertical slivers 0.03 m wide where the tower's skins and details meet:
  - `F_Tower_S2…S9_skin` against their `_detail`.
  - `F_Tower_E11/E12`.
  - `F_Tower_W1`.
  - The `F_Tower_S*_detail` ledges overlapping each other at the chord joints at 27.95, 25.54 and 24.02.
- `M_CoreUpS` / `M_CoreBay` (`MAT_WhitePanel`) against `F_Oriel_detail` (`MAT_MetalPanel`) at z 35.4, u 525–530,
  v −29.5…−32.
- `M_TowerParapet` against `F_Coping` at 38.97.
- Fix:
  - Offset the second face of each pair by 0.005–0.01 m.
  - At the chord joints, trim each ledge segment so it does not overlap its neighbour.

**6. Lobby roof colour.** The satellite view (2026) shows the lobby roof (u 533.6–549.8, v −27.5…−18) as dark grey,
not green. The CDFD source says "green roof over the 1st-floor main lobby", and sedum reads grey-brown in late-season
imagery. Keep `MAT_GreenRoof`; no change unless a summer image shows otherwise.

**7. Porch canopy soffit.** `M_PorchCanopy` / `F_Porch_detail` (u 533.6–550.5, v −34.8…−27.5) are all
`MAT_MullionDark`. Pano `GgDY2R6l` (heading 330/345) shows a warm wood soffit under a dark fascia. The material budget
(8) blocks a new material. Optional: give the soffit's down-facing faces `MAT_BuffBrick` so it reads warm. Otherwise
leave it as documented.

**8. Beeler face base course.** Pano `ixQnyriG` (heading 280) shows a light cast-stone / concrete base band about 1 m
tall at the foot of the Beeler brick face where the street falls. Location: `F_EW_E3_skin`, u 574.3–579.4,
v −40…−20. Optional: a `MAT_StonePanelGrey` band from grade to ~grade + 1.0 at the S end, added in `m_brick` for that
face.

**9. Tower W-face glazing extent (verify only).** The model wraps the curtain wall onto the W face only S of v −44.6,
with two slot-window columns N of it (`F_Tower_W0_skin`, u 556, v −45.9…−38.2). In pano `GgDY2R6l` (heading 345) the
glazing seems to continue some way N along the W face before the panel strip, but the view is too oblique to measure.
Check from the court (around u 545, v −42) in a closer pano. Extend the wrap if it reaches further N.

## Notes for the integrate step
- `SIGN_1`: add the facade pass's suggested `data/signs.json` style
  `{ "font": "sans", "colour": "#f4f4f2", "background": "none", "align": "center" }`. The letters in pano `2OapsoDB`
  are white lower-case sans on the greige band.
- `hideProcedural`: only way/1203786280. No other OSM way overlaps.
- After the fixes, re-run `hero.mjs verify` with the waiver reason above. The lidar-only count should stay 242.

## Fixes after review

Export pass, 2026-12-03. The fixes are scripted in `src/massing.py` and `src/facades.py`; the pre-fix copies are
`src/massing_prefix.py.bak` and `src/facades_prefix.py.bak`. To rebuild, run `blender -b blender/forbes_beeler_apartments.blend --python
blender/reference/forbes_beeler_apartments/src/facades.py`, which re-executes massing.py and then saves. Box UVs are
re-applied to every mesh (1 unit = 1 m). Re-audit: `renders/review/audit_after_fix.txt`. After-fix WORKBENCH renders
(under the render lock): `renders/review/after_fix/` (`lobby_e`, `court`, `core_se`, `porch_330`, `lobby_sw`, `well`,
`beeler`, `market`).

| # | Defect | Fix |
|---|---|---|
| 1 (high) | Lobby E/W glass sliver, floating transoms | The E and W faces now glaze in ~1.5 m panels. Each panel's sill is the highest grade under it + 0.05, never below the 20.30 floor, so the E face steps from 20.35 up to about 22.8. Each head is the roof edge at that panel − 0.25. Panels are separated by 0.08 m dark skin mullions that run the full height. A transom is drawn only where `sill + 2.75 < head − 0.2`. No floating bars remain (`lobby_e.png`, `court.png`). The S face under the porch is unchanged. |
| 2 (medium) | Core well unit bank missing | Added 2 × 4 `MAT_MetalPanel` units over u 521.6–529.4, v −28.4…−24.4 with 0.3 m gaps and top 38.60, on the well floor, in `F_Roof_detail` (`cm_collide = 0`). `M_CoreUnitW` raised to 38.00. The well cells have left verify's worst-cell list except one edge cell at v −28.7. |
| 3 (medium) | Core SE chamfer instead of the drum | `CORE_RING` now runs through the lidar edge fit with the polyline `CORE_DRUM` = (530.40, −30.48) (531.37, −30.0) (532.12, −28.0) (532.98, −25.0) (533.47, −22.0) (533.60, −21.0). `M_CoreUpS`, `M_CoreUpE` and `M_CoreUpN` are cut at the well's S and N edges on the drum, so they share edges and none of them sticks out past the drum. The old (533.6, −22.2) corner and its outlined blank panel are gone. The parapet ring follows `CORE_RING`. All drum facets and the E face are `MAT_WhitePanel`. The glazed slot sits on the middle facet (532.12, −28)–(532.98, −25) (`core_se.png`). |
| 4 (medium) | ~700 sill / reveal z-fights | In `window()`, the sill box top is now `za + 0.01` and the head box bottom `zh − 0.01`. The coplanar list no longer has any sill/reveal pair (60 rows before, 34 after; see below). |
| 5 (low) | Other coplanar slivers | At chord joints inside the tower curtain wall, a facet no longer repeats the previous facet's corner mullion or storefront mullion. Ledges, transoms, the base rail and the storefront canopy sit 12 mm higher on alternate facets. The striated-panel reveal strips are 12 mm proud, not 4 mm. The core-stack cap and the oriel caps stop 2 cm above the stack/bay tops. The coping's inner lip is 12 mm off the parapet's inner face. The remaining audit rows are massing faces hidden 0.10 m behind the skins (core base/upper/parapet, tower/parapet, bar/parapet), bbox false positives (oriel soffit band against the bay bottom), and 2–3 cm down-facing slivers at the storefront heads. |
| 6 (low) | Lobby roof colour | No change. `MAT_GreenRoof` is kept, per the CDFD source. |
| 7 (low) | Porch soffit | `M_PorchCanopy` is rebuilt with its underside in `MAT_BuffBrick`, so it reads warm like the wood. The fascia stays dark. There is still no 9th material. |
| 8 (low) | Beeler base course | A `MAT_StonePanelGrey` strip runs N of the slot on the Beeler face. It follows the grade to grade + 1.0, capped at R1 sill − 0.5 so it stays under the floor-1 sill panels, and it dies into the rising street about 6 m N of the slot. It is a 12 mm-proud detail (no collision). |
| 9 (low) | Tower W-face glazing extent | Not changed. It is unconfirmed, and no closer imagery was taken this pass. |

Not fixed: the hill (N) faces and the W end are still unchecked against imagery (scorecard row 8).

Verify after the fixes (`hero.mjs verify --accept-iou`, same waiver reason with the new count):

| Metric | Before | After |
|---|---|---|
| roof_residual_median_abs | 0.041 | 0.041 |
| roof_residual_p95_abs | 0.29 | 0.29 |
| iou_lidar_tolerant | 0.9447 | 0.9449 (gate waived) |
| cells lidar-only / model-only | 242 / 0 | 241 / 0 |

Budgets (`hero.mjs stats`, `pack`):
- 20,588 visual tris before packing, 20,576 after.
- 8 materials, packed to 8 meshes / 8 primitives, 639.3 kB.
- SHADOW 700 / 3,000.
- COLLIDER 15,389 / 16,000: render-minus-relief, walk zone exact, upper part decimated, not collapsed.
- Pack `ok: true`.

`hideProcedural`: none. Only the hero's own way/1203786280 overlaps the footprint. `public/data/buildings.json` was
re-checked: East Campus Garage, which has its own hero, lies SW, and way/544174217, way/544174442 and way/544174515 are N and E of the building.
For the integrate step, `SIGN_1` still needs its `data/signs.json` style (see above). That file is shared, so this lane
did not write it.
