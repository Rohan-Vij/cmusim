# Crawford Hall: independent fidelity review

2026-12-12. I did not build this model and changed nothing in the .blend. Every probe ran in Blender `-b` without
saving. Renders and the Chrome session held a `render-lock.mjs` slot (owner `crawford_hall`).

Frame from NOTES.md: grid G, origin world (-738, 216), rotated +43.45° CCW. `x = -738 + u cos − v sin`,
`y = 216 + u sin + v cos`. u runs SW → NE along Bigelow Blvd; v runs SE (courtyard, Langley) → NW (Bigelow).
Model: `CRAWFORD_HALL` in `blender/crawford_hall.blend`, 27 mesh objects, 5,876 tris, 8 materials, no signs.
University of Pittsburgh, not CMU: the manifest needs `"cmu": false`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run now (numbers below).
- Read-only probes in `renders/review/`:
  - `probe.py`: object inventory with world and (u, v) extents, materials and custom props.
  - `probe2.py`: builds `COLLIDER_CRAWFORD_HALL` in memory with `kit/proxies.py`, then walks the approaches in 0.1 m steps
    (down-rays from z + 1.8 against max(DEM, collider)). It also fires horizontal rays into the three doors and rays at
    DEM + 0.05 m against all four faces to find a floating base.
  - `probe3.py` / `probe4.py`: coplanar overlapping faces between different objects or materials (z-fight
    candidates). `probe4.py` is the exact point-in-polygon version.
- Headless WORKBENCH renders in `renders/review/` (made by `multi.py`): `top`, `obl000…obl315`, eye-level `sv_bigelow`,
  `sv_bigelow_sw`, `sv_tennyson`, `sv_court`, `stair_foot`, `ramp`, `ramp_low`, `link_sw`, `ruskin`, `ne_stoop`, and
  aerials `air_se`, `air_roof`, `air_nw`. Two more come from `render_view.py`: `doors2` (eye on the landing at 17.6)
  and `sw_end`. (`doors.png` from `multi.py` is a bad camera: its eye is inside the landing.)
- Google imagery, viewed only (nothing saved or traced):
  - Google 2D satellite top-down.
  - Google 3D obliques from the SE (heading 320), SW (45), NE (225) and NW (135), about 80–95 m up.
  - Street View: 179 Tennyson Ave (Sep 2022), looking NE up the courtyard walk at the S corner, stair, well and link
    curtain wall, and looking NW up Tennyson Ave at the SW end.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.02 m, p95 0.17 m. iou_osm 0.894. The model top is 39.30 (stacks), against a DSM max of 38.96 in the footprint. The 10 model-only cells are all the SE planter wall, which raw lidar shows, so they are a threshold artefact (defect 8). The IoU gate miss comes from trees and Langley, not from the model (NOTES "IoU"). |
| Massing | 5 | Matches Google 3D from all four sides and the top-down. The 4-storey bar and the set-back dark-roofed top storey have red terrace decks that are wide on the long sides and nearly nil at the NE end. The light deck box sits at the SW end, the red hatch about 64 % along the bar (the top-down measures u ≈ 7.9, the model 8.3), and 4 vents. The white penthouse with two rust stacks and the duct run sits at the NE/SE corner over the link. Minor rooftop height misses are listed under defect 7. |
| NW facade (Bigelow Blvd) | 4 | 17 slots on a 3.2 m module between wide end piers. The NW oblique counts 17–18 and agrees. The V-faced piers, slot recess and plain top band read right. The per-floor spandrels inside the slots can't be confirmed from imagery (in Nov 2024 the sidewalk had a construction fence). |
| SE facade (courtyard) | 4 | 13 slots up to the link, the same as the SE oblique. The tall concrete base course at the S corner, the well with its low parapet, the stair with three rails, and the planter wall with planting on top all match the Sep 2022 pano. The two door pairs at the foot of slots k=1 and k=2 come from a Pitt photo. Their widths and recess depths are unconfirmed (the builder says so). |
| SW end (Tennyson Ave) | 2 | **Wrong:** the model has 3 full-height glazed slots (v −4.75 / −1.55 / 1.65). The real end wall has no windows. Both the SW oblique (Google 3D, heading 45) and the Tennyson Ave pano show 4–5 blank V-faced limestone panels with shadow creases between them, no glass. The model's end wall is also flat apart from the slots, so it lacks the V-panel relief. The slot glass z-fights with the core face (defect 1). |
| NE end and link (Ruskin Ave) | 4 | The NE end has 3 slots left of centre, a service door pair with a 6-riser stoop and a rail, and a flush plinth. The link carries a 4-column grey curtain wall with spandrel bands, as in the NE oblique and the courtyard pano (the glazed bay is visible at the end of the walk). Slot spacing on the NE end is only roughly confirmed (defect 10). |
| Roofs / rooftop | 4 | The fascia caps, membranes, penthouse louvres and stacks are good. Minus one: the 4 vents are smaller than the lidar bumps, the NE half of `M_PenthouseHi` is 0.5 m low, and the stack caps z-fight (defects 5, 7). |
| Ground contact | 5 | `probe2` horizontal rays at DEM + 0.05 m found **0 gaps** along all four bar faces and the link's NE face. The stair foot (13.73) sits on DEM 13.70–13.78. The ramp's low end (14.87 at u 4.0) meets DEM 14.84. The NE stoop foot (14.90) meets the Ruskin walk (14.89). No floating or buried door in any eye-level render. |
| Entrances & street | 4 | Collider walks, all passing: SE stair lanes at u −23.1 / −22.6 / −20.2 go 13.6 → 16.00 with max riser 0.22 m. The 1:20 ramp at v −9.4 and v −10.2 goes 14.85 → 16.00 with max step 0.011 m. The NE stoop goes 14.90 → 16.00 with max riser 0.19 m. Horizontal rays stop at both SE door leaves (u −23.1 / −19.9, v −8.7, z 17.0) and at the NE door (u 29.77). The rails don't block the lanes, and the planter wall stops a walker coming from the courtyard (a guard, as intended). Minus one: which SE door is the main entrance is unconfirmed, and Pitt's R3A renovation (new first-floor ADA entrance) is not represented. That is correct for the 2021–24 imagery but worth a note in the manifest. |
| Neighbour joins | 3 | `M_Link` / `M_Penthouse` run to v −15.95. Langley's hero (`blender/reference/langley_hall`, not yet registered) models its `M_NorthLink` up to Crawford's outline line (Crawford v ≈ −14.5) with a **35.40** roof. Crawford's penthouse roof is **35.42**. Once Langley lands, the two roofs overlap 2 cm apart over u 14.6..28.2, v −15.95..−14.5 and will z-fight (defect 3). |
| Model quality (web) | 4 | 5,876 / 60k tris. `SHADOW` 304 / 3000, `COLLIDER` 3,750 / 16k. 8 shared material names, glass `MAT_Glass`. Normals are consistent (no backface holes in the renders). Minus one for the coplanar pairs `probe4` found: SW slot glass on the core face, NW glass with mullions, stack tops, and a concrete/membrane face in the well (defects 1, 4, 5, 6). |
| Signage | 3 | There are no `SIGN_` panels. NOTES mentions a "1968" datestone at the S corner (the plain square in `sw_end.png`), but it has no `text` (defect 9). The Pitt post sign belongs to the landscape. |

## Lidar (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.8061 | gate ≥ 0.95 ✘, target ≥ 0.97 ✘ (trees + Langley, waiver text in NOTES "IoU") |
| iou_lidar / iou_osm | 0.7075 / 0.8935 | |
| roof_residual_median_abs | 0.02 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.17 m | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 10 | 0 ✘: all planter wall (see defect 8) |
| cells_lidar_only_beyond_1m | 346 | trees on Tennyson Ave, the SE courtyard and Bigelow Blvd, and Langley's roof plant (`src/iou_cells.py`) |
| model_max_z / DSM max | 39.30 / 38.96 | ✔ (stack tops; 0.34 m over the DSM, which under-samples 1 m stacks) |

Worst roof cells: model 34.40 against lidar 34.71–35.30 at (−749, 207/208), (−750, 207/208), (−741, 214/215),
(−740, 214/215), (−755, 203), (−754, 204), (−734, 218), (−735, 219) and (−732, 219). These are the footprints of
`M_RoofVent_1..4` and the edge of `M_RoofHatch`: each vent shows as 2–3 lidar cells at 34.7–35.3, but the model vents
are 0.8 m hexagons. At (−717, 222) and (−716, 221), u ≈ 19.4, v −10.1..−11.5, the model is 36.10 against lidar
36.56–36.67, the NE half of `M_PenthouseHi`.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The SW end (Tennyson Ave) has three invented glazed slots. The real end wall is blank V-faced panels.**
- **Where:**
  - `F_FACADE_SW`: the `MAT_Glass` and `MAT_MetalPanel` slot faces at u −31.10..−31.50, v −4.75 / −1.55 / 1.65,
    z 16.30–29.90, world about (−761.7, 195.8), (−759.5, 193.5), (−757.3, 191.1).
  - The matching `F_WINDOW_DETAIL` mullions and spandrel bars at u ≈ −31.18.
  - The SW branch of the slot loop in `src/facades.py` ("SW assumed the same" in NOTES).
- **Evidence:**
  - The Google 3D oblique from the SW (heading 45) shows the whole SW end as 4–5 light vertical panels with shallow
    creases and no dark slot.
  - The 179 Tennyson Ave pano (Sep 2022), looking NE and looking NW up Tennyson Ave, shows the same: blank limestone
    panels over the tall concrete base course.
  - `sw_end.png` and `sv_tennyson.png` show the model's 3 slots instead.
- **Collateral:** `probe4` finds the SW slot glass coplanar with `M_Bar`'s SW core face (normal (−0.73, −0.69, 0),
  e.g. (−761.73, 195.79, 23.1) and (−757.33, 191.14, 23.1)), so it z-fights.
- **Fix:** in `facades.py`:
  - Drop the slots, glass and window detail on the SW face.
  - Dress the end with the same V-faced pier relief the long faces use: about 5 panels of ≈ 3.8 m across v −9.08..10.05,
    with the apex on the measured line u −31.50 and the creases 0.12 back. No recess to the core.
  - Keep the base course and the datestone.
  - Remove the NOTES line "SW assumed the same".

**2. `hero.mjs verify` fails the IoU gate. Export needs the waiver, and the manifest needs `cmu: false`.**
- **Where:** `node scripts/hero.mjs verify crawford_hall` exits 2 (`iou_lidar_tolerant 0.8061`). Crawford Hall is
  University of Pittsburgh.
- **Fix:**
  - Run export/pack/manifest with the `--accept-iou` text from NOTES "IoU": "361 lidar-only cells, none Crawford
    structure (src/iou_cells.py): 232 tree crowns …; masked tolerant IoU 1.000, 0 model-only cells, roof median 0.02 m".
  - In that text, say the 10 model-only cells are the SE planter wall (defect 8). Today it says 0.
  - Make sure `data/heroes/crawford_hall.json` has `"cmu": false`.

**3. Join with the Langley Hall hero: coplanar penthouse roofs once Langley is registered.**
- **Where:**
  - `M_Penthouse` (u 14.60..28.85, v −15.95..−8.50, top **35.42**), its `F_ROOFS` cap, and `M_Link` (v to −15.95).
  - Langley's `M_NorthLink` (Langley u −380.85..−365.30, v 644.50..646.30, top **35.40**) is Crawford u ≈ 12.6..28.2,
    v ≈ −16.3..−14.5.
  - The overlap is u 14.6..28.2, v −15.95..−14.5, world around (−712, 218)…(−722, 207), with the tops 2 cm apart.
- **Evidence:** Langley NOTES ("Volumes" and "Uncertainties": modelled only to v 646.3 = Crawford's outline) and
  Crawford NOTES ("the link overlaps Langley's procedural volume by ~1.4 m").
- **Fix:** take the shared line as Crawford v = −14.5:
  - Trim the SE edge of `M_Link`, `M_Penthouse`, `M_PenthouseHi` and the penthouse caps / louvres in `F_ROOFS` to
    v −14.5. Langley's NorthLink fills v −16.3..−14.5 up to 35.40, and Langley's bar fills it up to 30.75.
  - `M_Stack_B` (v −14.66..−13.74) may stay.
  - If Langley is never registered, leave the volumes as they are. In either case, re-run verify afterwards: lidar
    cells at v < −14.5 will then count as Langley's.

### LOW

**4. NW slot glass is coplanar with mullion faces.**
- **Where:** `F_FACADE_NW` (`MAT_Glass`) and `F_WINDOW_DETAIL` (`MAT_MullionSilver`), normal (−0.69, 0.73, 0), at
  (−726.38, 240.41, 23.1) and (−740.32, 227.21, 23.1): the slots at u ≈ 22.9 and u ≈ 3.7, mid-storey.
- **Fix:** in `facades.py`, offset those mullion or spandrel-bar faces 5 mm outward from the glass, or drop the face
  that lies on the glass.

**5. The exhaust stack tops z-fight.**
- **Where:** the `F_ROOFS` top-band caps (`MAT_RoofMembraneDark`) are coplanar with the tops of `M_Stack_A` (−717.76, 218.85)
  and `M_Stack_B` (−716.18, 217.11) at 39.30.
- **Fix:** raise the cap tops to 39.31, or delete the `M_Stack_*` top faces under them. Don't change the 39.30
  massing height.

**6. A coplanar face in the S-corner well.**
- **Where:** `F_FACADE_SE`, `MAT_Concrete` against `MAT_RoofMembraneDark`, normal (0.69, −0.73, 0), at
  (−749.86, 186.72, 13.13). This is the well between the S corner and the landing planter.
- **Fix:** delete the duplicate face, or inset the membrane (floor / liner) 5 mm.

**7. Rooftop units are under-sized against the lidar.**
- **Where:**
  - `M_RoofVent_1..4` (0.8 m hexagons, tops 35.1–35.3): each shows as 2–3 lidar cells at 34.7–35.3. See the worst
    cells above.
  - `M_PenthouseHi`: lidar 36.56–36.67 at u ≈ 19.4, v −10.1..−11.5, against a model of 36.10.
- **Fix (optional):**
  - Make the vents about 1.2–1.5 m square or round fan units with the same tops. The top-down shows light round
    objects of about that size.
  - Raise the NE part of `M_PenthouseHi` (u 18.5..20.0) to 36.6, or add a 0.5 m plant box there.
  - Re-check verify. It only moves the worst cells.

**8. The planter wall is the target's 10 model-only cells. No model change.**
- **Where:** world (−742..−738, 196..199) and (−733..−732, 205..206). This is the planter wall, v −11.3..−12.5,
  top 16.60.
- **Why:** raw lidar shows the wall (tops 16.55–16.66). It stands 2.0–2.5 m over the courtyard DEM, between verify's
  model threshold (2.0) and its structure threshold (2.5).
- **Fix:** put the explanation in the export report / waiver text. Don't lower the wall.

**9. The "1968" datestone has no `text`.**
- **Where:** the square panel on the S-corner base course (lower right of `sw_end.png`), part of `F_FACADE_SE` /
  `F_FACADE_SW`.
- **Fix:** if the builder read "1968" in imagery, split it out as `SIGN_1`: a box of ≤ 48 tris, 1–2 cm proud, with
  `text` = "1968". At integrate, add a `data/signs.json` style `{ "font": "roman", "effect": "carved" }`. If it was not
  legible, give it a note text "(datestone, illegible)", or leave it plain.

**10. The NE-end slot positions are only roughly confirmed.**
- **Where:** `F_FACADE_NE`, slots at v −4.75 / −1.55 / 1.65 (left of centre seen from Ruskin Ave).
- **Evidence:** in the NE oblique (heading 225) the three slots sit about 26 / 48 / 74 % across the end face from
  the E corner, which would be v ≈ −4.1 / 0.1 / 5.1. The NOTES quote the Ruskin Ave pano for the left-of-centre
  placement.
- **Fix:** re-check the Aug 2021 Ruskin Ave pano. If the slots are spread across the face, move them to about
  v −4.3 / 0.5 / 5.3 and keep the door and stoop on the middle one. Otherwise leave them.

## Notes for the export pass

- Re-run `hero.mjs verify` and `stats` after defects 1, 3 and 4–6. Defect 1 removes 3 glass slots and their detail,
  and the V-pier relief adds back a few tris.
- After the SW change, check that the walk tests still pass (`renders/review/probe2.py`). They only cover the SE and
  NE approaches, so they should not change.
- Manifest: `"cmu": false`. Two viewpoints, both from Street View positions:
  - Tennyson Ave courtyard walk at world (−752, 175), heading 35: the S corner, stair, planters, link curtain wall.
  - Ruskin Ave at (−705.3, 247.0), heading ≈ 220: the NE end, service stoop, link glazing, penthouse and stacks.
  Add a source note on the 2024 R3A renovation (https://www.r3a.com/work/pitt-crawford-hall/).

## Fixes after review (export pass, 2026-12-12)

All fixes are scripted: `src/massing.py` and `src/facades.py` (backups `src/*_preexport.py.bak`). Re-run with
`blender -b blender/crawford_hall.blend --python blender/reference/crawford_hall/src/facades.py`.

| defect | sev | outcome |
|---|---|---|
| SW end invented slots | medium | **Fixed.** No slots, glass or window detail on the SW face. 5 blank V-faced limestone panels (3.67 m, apex on u -31.50, creases 0.12 back) between 0.40 m corner strips owned by the NW/SE faces' flat end piers, with the base course, top band and coping. The glass/core z-fight went with the slots. NOTES no longer says "SW assumed the same". Checked in `renders/export/sw_end_wb.png`. |
| IoU gate | medium | **Waived.** verify, export and pack ran with `--accept-iou` (text in `hero/_waiver.txt` and the manifest). `src/iou_cells.py` now uses the trimmed link and gives 232 tree crowns, 91 Langley, 31 Bigelow street trees, 21 DSM-only and 10 SE planter cells. Masked tolerant IoU is 1.000. The waiver says the 10 model-only cells are the SE planter wall. The manifest has `"cmu": false`. |
| Langley join (35.42 over 35.40) | medium | **Fixed.** `M_Link`, `M_Penthouse`, the link curtain walls and pier, and the penthouse cap and louvres stop on Langley's outline line. `massing.py v_lang(u)` is the Langley hero's v 646.3 in this grid: -14.42 at u 12.59 to -14.57 at u 28.14, 0.55 deg off the u axis. A plain -14.5 would leave a 0.07-0.15 m gap or overlap. The Langley-end cap overhangs are removed. `M_PenthouseHi` (36.10) keeps the lidar edge at -15.0 so the stacks stay where the raw returns put them. It is 0.7 m above Langley's roof, so its top does not z-fight. Its base dips 0.12 into the roofs below so no seam shows. |
| NW glass vs mullion "coplanar" | low | **No change needed.** The mullion front sits 0.051 m in front of the glass when measured against the glass normal. probe4's bucket key uses each face's own normal. On 5 cm wide faces at world coordinates around 700 m, float32 normal error moves n·p by centimetres, which produced the false match. |
| Stack caps coplanar | low | **Fixed.** `M_Stack_A/B` massing stops at 39.25. The facade caps (38.95-39.30) give the 39.30 top. Model max z is still 39.30. |
| S-corner well coplanar | low | **Fixed.** The well floor is inset 0.25 m inside its parapet walls. probe4 now reports only the false NW pair above. |
| Rooftop units small | low | **Fixed (partly).** Vents are now 1.3 m across (r 0.65). `M_PlantBox` (u 18.6..20.0, v -11.7..-9.9, top 36.62) is added on the housing. The worst verify cells are still at the vents (34.4 vs 34.7-35.2), because the lidar units are larger or offset. Roof median and p95 are unchanged (0.02 / 0.16). |
| model-only 10 cells | low | **Explained** in the waiver and NOTES. No model change. |
| 1968 datestone | low | **Fixed.** It is now `SIGN_1` (10 tris, 2 cm proud, `text` "1968", `cm_collide` 0, in `CRAWFORD_HALL_SIGN_DETAIL`). The pack keeps it as its own node. At integrate, add the `data/signs.json` style `{font: roman, effect: carved}`. |
| NE slot spacing | low | **Not changed.** Moving the slots needs a re-check of the Aug 2021 Ruskin Ave pano. The builder's pano reading stands. |

After the fixes, `hero.mjs verify --accept-iou` exits 0: roof median 0.02 m, p95 0.16 m, iou_lidar_tolerant 0.7936
(was 0.8061; the Langley strip the link no longer covers adds 8 lidar-only cells), iou_osm 0.9076, model-only 10, max z 39.30.
Targets still missed: iou 0.7936 and model-only 10, both explained above. `hero.mjs stats`: 5,632 tris, 8 materials,
shadow 316, collider 3,648 (no collapse). Pack: 188.9 kB, 8 meshes, 8 primitives, 5,622 visual tris, SIGN_1 kept, ok.
Manifest viewpoints: courtyard-stair (-737.5, 183.4, heading 316.5), bigelow-blvd (-760.4, 225.1, 136.5) and
ruskin-ave (-706.9, 242.7, 226.5). All three are on open ground (DSM ≈ DEM). Sources: Wikipedia CLC, R3A, USGS 3DEP.
