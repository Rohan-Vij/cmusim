# Oakland Post Office: independent fidelity review

Reviewer pass 3, 2026-12-12. I did not build this model, and I changed nothing in it. The .blend was never saved: every
probe and render ran from scripts in Blender `-b` with no `save_mainfile`. Scripts:
- `renders/review/audit.py`: object audit, massing closure, buried-glass check, coplanar scan and lidar-only
  classification, adapted from the beeler_5126 review. Output goes to `renders/review/audit.txt` and
  `renders/review/lidar_only.json`.
- `renders/review/probe.py`: door sills against the DEM, plus the dock-door, NW-window and SW-door face planes.
- `renders/review/multi.py`: the renders.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `oakland_post_office`). This is a USPS
building (`cmu:false`).

Frame: grid G from NOTES.md, rotated +53.4° about the world origin: `u = x cos + y sin`, `v = -x sin + y cos`. +u runs
NE (S Bouquet St to Yarrow Way) and +v runs NW (truck lot to Joncaire St). Model: `OAKLAND_POST_OFFICE` in
`blender/oakland_post_office.blend` (51 mesh objects, 2,678 tris, 8 materials, `SIGN_1` and `SIGN_2`), built by
`src/massing.py` and `src/facades.py`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, both re-run. They give the same numbers as the facade pass.
- Raw lidar (`ref.json`, 43,752 points), profiled in G:
  - the SE end strip of the front block in 1 m u bins;
  - every return above 5.5 m near the front block (flagpole search);
  - the rooftop units against `M_FrontUnit1`, `M_FrontUnit5` and `M_MainUnit`;
  - the 355 lidar-only cells, classified against raw points and neighbour rings.
- WORKBENCH renders in `renders/review/`, with REF hidden except the terrain:
  - `top`;
  - 8 obliques `obl000`–`obl315` (55 m out, 45 m up; the number is the world heading the camera looks toward);
  - eye level: `front` (head-on across Bouquet), `front_se`, `front_nw`, `entrance`, `nw_doors`, `dock`,
    `dock_close`, `tip`, `ne_side`, `nw_side`.
  - `lot_ne` fell into the slope below the lot and shows nothing useful.
- Google Maps 3D, viewed only (nothing was saved or traced): top-down, and obliques from the SW (heading 45), NE (225)
  and SE (315).
- Google Street View, viewed only:
  - 345 S Bouquet, Nov 2022: head-on to the main face.
  - 362 S Bouquet, Mar 2025: the SE end, flagpole, canopy and lot. Box trucks block the dock doors.
  - 344 Joncaire St, Mar 2025: the tip garage door and the NW face.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.04 m, p95 0.16 m, 0 model-only cells. The worst DSM cells are edge cells beside the rooftop units, which sit on their raw returns: Unit5 returns u -807.64..-804.85, v 172.91..175.06, z 5.37–5.42 (model -807.85..-804.85, 172.6..175.1, top 5.40). Unit1 is 5.31–5.34 against 5.33, and MainUnit 2.58–2.66 against 2.65. The edge lines hold to ±0.15 m (NOTES). The Google top-down and the 3D obliques show the same 7-sided plan, front strip, chamfered Joncaire tip and SE canopy. |
| Massing | 4 | **Matches Google 3D:** a two-storey front block on Bouquet, a lower work-room deck behind it, the chamfered tip, and the flat dock canopy SE of the work room with the LLVs parked along it. **Lidar:** the SE end strip confirms the 4.4 deck runs to u -804, with the canopy at 2.07 SE of v 150.1. **Missing:** the raked coping at the rear of the SE end wall (2025 SV), a small item. The flagpole is in the wrong place (defect 1). |
| SW / S Bouquet St elevation | 5 | Checked against the Nov 2022 pano: every bay matches. **Upper floor:** 8 single windows, 1 two-light window and 2 glass-block panels. **Ground floor, NW to SE:** single blue door, wide blue door, window, two-light storefront, glass block wide / narrow / wide / narrow, the aluminium public door with transom, then the recessed SE bay with its door. **Heights,** scaled from the pano (34.7 px/m between parapet and sidewalk): upper sill 2.16 / head 3.31 (model 2.17 / 3.33), ground heads -0.18 (model -0.11), lettering band -0.03..1.00 (`SIGN_1` 0.04..1.05). The emblem plaque sits over the storefront's right end and the lettering spans glass blocks 1–2, as modelled. |
| SE end, dock and canopy | 3 | **Right:** the canopy (dark fascia, knee braces, posts on the SE edge) and the dark grey lower band. **Flagpole:** wrong (defect 1). **Dock doors:** not seen in any imagery (box trucks park in front of them in 2025, and the canopy hides them from above). Their count and size are the facade pass's estimate. **Post 5** stands in front of dock door 3 (defect 2). |
| NW, NE and Joncaire tip | 4 | **Tip (344 Joncaire, 2025):** white-painted brick, one wide garage door with a rusted lintel and brick jambs (about 3.2 × 2.8 m against the model's 3.0 × 3.0), and ivy on the faces. **NW face:** blank except a row of small, tall, high windows, as modelled. **NE face:** hidden by the Yarrow Way woods in every view, so the 5 clerestory windows and the otherwise blank wall can't be checked either way. |
| Roofs | 4 | Dark membrane on both decks, parapets at the lidar heights (front 4.75, work room 1.52), rooftop units on their returns, vents and hatch. The Google top-down shows the MainUnit inside its checkerboard of roof patches. Minus the flagpole on the roof (defect 1). |
| Ground contact | 4 | The BURIED list is empty: no glass face is below grade. Every wall runs 0.6–8 m below grade. **Bouquet doors** are within 0.08 m of the sidewalk: NW doors -3.72 / -3.68 against grade -3.75 / -3.80, public door -3.04 against -3.03..-3.07, recessed bay -3.01 against -3.00..-3.04. **Dock door 3** leaves a 0.05–0.38 m strip of wall above the DEM dip at the wall (defect 3). **Tip door:** its foot is 0.11 m into the DEM, which is harmless. |
| Entrances & street | 5 | **Present, in place, at grade, matching the 2022 pano:** the public door, the recessed-bay door, both NW blue doors, the 3 dock doors, the SE service door (EST) and the Joncaire garage door. **No steps are needed,** since the sidewalk is within 0.08 m of every Bouquet sill. **Recesses** (the 0.30 m SE bay and the door reveals) are open to the door leaf, and the leaves collide (`F_SW_Doors` in the collider). Nothing blocks the approach: no rail, no lip over 0.1 m. The collision walk itself is left to the integrate step. |
| Model quality (web) | 4 | **Budgets:** 2,678 / 60k tris and 8 materials, so 8 packed meshes (at the budget, no room for a ninth). SHADOW 268 / 3,000 and COLLIDER 1,664 / 16,000. **Materials:** glass is `MAT_Glass` / `MAT_GlassBlock`. Every material is back-face culled; the glass setting is the exporter's concern. **Geometry:** all 20 massing volumes are closed (0 non-manifold edges, positive volume), there are no degenerate faces, and detail objects carry `cm_collide = 0`. **Coplanar faces:** only same-material sills and one 1 cm dock-lite offset (defect 5). The rest of the COPLANAR list is hidden faces (parapet bottoms on the decks, wall-slab tops under the parapets) or audit artefacts (world-axis boxes on the 53.4° grid, frames 5 cm proud of the glass). |
| Signs | 4 | `SIGN_1` is a 12-tri box with `text` `UNITED STATES POST OFFICE` / `OAKLAND STATION` / `PITTSBURGH PENNSYLVANIA`, the real wording and line order. It sits where the 2022 pano shows the letters. `SIGN_2` is the emblem plaque, with a `(...)` note only, which is right because it isn't legible. A `data/signs.json` style (raised, silver-white) is still needed at integration. |

## Lidar metrics

`hero.mjs verify oakland_post_office`, re-run 2026-12-12:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.04 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.16 m | ≤ 1.0 ✔ |
| iou_lidar (raw) | 0.7129 | |
| iou_lidar_tolerant | **0.7915** | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.921 | |
| cells lidar-only > 1 m | 355 | see below |
| cells model-only > 1 m | 0 | 0 ✔ |
| model_max_z / dsm_max | 11.36 / 6.26 | the flagpole, which the lidar doesn't resolve (see defect 1) |

My classification of the 355 lidar-only cells (`renders/review/lidar_only.json`): all are in the 6 m ring, none is
inside the footprint, and none is post-office structure.

| Class | Cells | What it is |
|---|---|---|
| multi-return, spread > 1.5 m | 179 | tree crowns: the Yarrow Way woods (NE), the Joncaire slope (N), street trees |
| crown > 14 m above ground | 19 | the same woods on the slope |
| inside 343 S Bouquet (way/535897328) | 58 | the neighbour against the front block's NW party wall |
| 343 S Bouquet roof outside its OSM ring | 21 | flat roof at 2.9–3.4 (spread ≤ 0.2) at v 178–184, u -813..-798 |
| Joncaire / Yarrow slope vegetation | 33 | z -2..-11 over ground -13..-16, 2–7 m beyond the tip and NE walls; trees in the 2025 Joncaire pano |
| S Bouquet utility pole and wires | 16 | u -818..-814: the pole and transformer by the S corner (returns to 9.7 m) and the wires along the face |
| parked trucks in the lot | 9 | flat 3.0–3.5 m returns at u -810..-806, v 139–142 |
| lot NE edge / Yarrow slope | 8 | retaining edge, guard rail and brush at the canopy's NE end |
| DSM only | 12 | interpolation |

**The waiver is justified.** Suggested reason: "355 lidar-only cells, none post-office structure: 198 tree crowns
(Yarrow Way woods, Joncaire slope, street trees), 58 inside 343 S Bouquet (way/535897328) plus 21 of its roof outside
OSM, 33 vegetation on the Joncaire / Yarrow slopes beyond the walls, 16 utility pole / wires on Bouquet, 17 parked
trucks and the lot edge, 12 DSM-only; 0 model-only cells; roof median 0.04 m".

## Prioritized defects

No HIGH defects. The footprint, heights, roof, bay layout, wording and entrances are right.

### MEDIUM

**1. The flagpole is on the roof at the S corner. The real one is wall-mounted on the SE end wall, set back from Bouquet.**
- **Where:** the flagpole and base plate in `F_Roof_Details` (`OAKLAND_POST_OFFICE_ROOF_DETAIL`), at world
  (-605.66, -562.26), G (-812.5, 151.0), from the deck 4.43 to 11.36.
- **Evidence, SV 362 S Bouquet (Mar 2025):** the pole runs down in front of the SE end wall well below the parapet line
  to a thicker sleeve and bracket at about two-thirds wall height. It is not on the roof: a roof pole would end above
  the parapet line from that low camera. Scaled from the wall (sidewalk to parapet = 7.8 m), the sleeve base is at
  about z 1.9 and the top at about z 8.5 (±1 m).
- **Evidence, Nov 2022 head-on pano:** the pole projects at 0.89 of the corner's offset. That fits u ≈ -810.3 on the
  SE wall, not the S corner (0.96).
- **Lidar:** no returns along either candidate pole, so the lidar doesn't decide it.
- **Fix:** in `facades.py`, move the pole to G (-810.3, 149.85), world about (-603.4, -561.2), 0.25 m off the SE wall
  (v 150.10).
  - Run it from z 1.9 to about 8.5, with a 0.16 m sleeve from 1.9 to 3.0.
  - Add two `MAT_TrimDark` wall brackets at z 2.1 and 3.2.
  - Drop the roof base plate.
  - Keep `cm_collide = 0`. It is above head height, so it never blocks the sidewalk.
  - After the move, `model_max_z` falls to about 8.5.

### LOW

**2. Canopy post 5 stands in front of dock door 3.**
- **Where:** `M_CanopyPost5` (`OAKLAND_POST_OFFICE_MASSING`), G u -791.66..-791.41, v 148.0..148.25, world about
  (-590.8, -547.1).
- **Problem:** dock door 3 spans u -794.4..-791.4 at v 151.3. The post sits 2.8 m out from the door and 0.25 m inside
  its width, so a truck can't back square into the door. NOTES marks the post layout as assumed, and no imagery shows
  this post (trucks and the canopy hide it).
- **Fix:** move the post onto the work-room wall line at the jog, G (-790.35, 150.25), where it doesn't block the door
  and still carries the NE corner of the canopy with a short beam. Or drop it and let the canopy NE edge cantilever
  from Post4 and the wall. This touches the massing (shadow source); re-run verify afterwards.

**3. Dock door 3 leaves a strip of wall showing over the DEM.**
- **Where:** `F_SE_Dock_Doors` / `F_SE_Dock_DoorDetail`, door 3 at world (-594.01, -546.49). The sill and leaf bottom
  are at -3.21; the opening is in `F_SE_Dock_Wall`.
- **Problem:** at the wall line the DEM is -3.26 (W jamb), -3.41 (centre) and -3.59 (E jamb), against -3.04 1.5 m out.
  That leaves a 0.05–0.38 m strip of `MAT_PaintedMasonry` under the door, over a terrain dip at the wall. The dip is
  probably DEM interpolation against the building.
- **Fix:** lower door 3's opening, leaf and jamb guards to -3.55, so terrain covers the rest wherever it is higher.
  Or add a 0.3 m concrete apron in the landscape hand-off. Doors 1 and 2 are within 0.03 m of grade and are fine.

**4. The raked coping at the rear of the SE end wall is not modelled.**
- **Where:** the SE end of the step between the front block (4.75 parapet) and the canopy / work-room level, about
  u -805..-803.8, v 150.1. NOTES "Remaining uncertainties" already lists it.
- **Evidence:** in SV 2025 the SE wall's top runs down diagonally at the rear, from the parapet towards the canopy roof.
  The lidar keeps the deck at 4.4 to u -804, so this is a coping or wing wall, not a roof change.
- **Fix:** optional. Add a small `MAT_Stucco` wedge on the step wall's SE end, from (u -804.6, z 4.75) down to
  (u -803.8, z 2.1), 0.3 m thick.

**5. Same-material coplanar faces and small offsets (nits).**
- **Sills:** the `F_SW_Sills` tops at z 2.17 lie on the `F_SW_Wall` window-reveal bottoms (both `MAT_Stucco`,
  17 hits). `F_NW_Sills` / `F_NE_Sills` do the same on the wall reveals (both `MAT_PaintedMasonry`). Same colour, so
  any flicker is invisible. Optional fix: sill top = opening bottom + 0.01.
- **Dock vision lites:** the lites (`MAT_Glass`, v 151.30) sit only 1 cm in front of the leaf face (`MAT_MetalPanel`,
  v 151.31) on all three dock doors. Fix: move them to 151.29 (2 cm), or cut them into the leaf.
- **Recessed SE-bay door:** the leaf (`F_SW_Doors`, u -813.59, v 151.17..152.75) is 4 cm proud of the recess wall
  (u -813.55), and a blue sliver shows past the dark frame on its NW edge (`renders/review/entrance.png`). Fix: set
  the leaf 2 cm behind the frame's face, inside the frame width.
- **Door colour:** the SE-bay door is dark brown / maroon in SV 2025 and blue in 2022. The model uses blue, which is
  acceptable. Recolouring it would need a ninth material, so leave it.

**6. Site items (landscape and integration, not this hero):**
- **Bouquet sidewalk:** the USPS collection boxes by the public door and the SE bay; the utility pole with transformer
  by the S corner and the wires (16 lidar-only cells).
- **Truck lot:** the blue-fenced dumpster enclosure between the sidewalk and the canopy; the lot apron at the dock,
  and the guard rail at its NE drop (defect 3).
- **Joncaire St:** the apron in front of the garage door.
- **Trees:** the Yarrow Way woods overhang the NE face, and the Joncaire slope trees stand by the tip. Run
  `tree_hero_clash.py --hero oakland_post_office` and shrink `r` where a crown runs into the NE wall. These are real
  trees: don't remove them unless a trunk is inside the footprint.

## Notes for the export lane

- **Verify gate:** run `hero.mjs verify oakland_post_office --accept-iou "<reason>"` with the reason above. The roof
  targets pass. The IoU miss is all neighbour, trees, wires, trucks and slope vegetation.
- **Fix order:** defect 1 (flagpole) first; it is a `facades.py` change in `F_Roof_Details` and doesn't touch the
  massing. Then 3 (door 3 sill) and 5 (nits). Then 2 (post 5), which touches the massing, so the shadow proxy changes
  slightly. 4 is optional. Then, in order:
  1. re-run `facades.py`, which re-execs the massing;
  2. `verify --accept-iou …`, `stats`, `export`, `pack`;
  3. `renders/review/audit.py`. BURIED must stay empty.
- **Budgets:** materials are at 8 / 8. Don't add a material: brackets and a coping wedge reuse `MAT_TrimDark` /
  `MAT_Stucco`. Tris (2.7k / 60k) and collider (1.7k / 16k) have plenty of room.
- **Manifest:** name "Oakland Post Office", `cmu: false`. `sources`: USGS 3DEP lidar and the USPS location page.
  Google imagery is reference only.
- **Integrate:** add a `data/signs.json` entry for `SIGN_1` (`effect: raised`, silver-white letters on the grey
  band). Use the eye-level viewpoint across Bouquet at about G (-826, 164), world about (-624, -565). The main-entrance
  walk starts on the sidewalk at G (-816, 155.1) heading +u to the public door. The sidewalk is within 0.05 m of the
  sill, so no step is needed.

## Fixes after review (export pass, 2026-12-12)

All fixes are scripted: `src/massing.py` (post 5) and `src/facades.py` (everything else; it re-execs the massing and
saves). Re-run with `blender -b blender/oakland_post_office.blend --python blender/reference/oakland_post_office/src/facades.py`.

| # | Defect | Fix | Check |
|---|---|---|---|
| 1 (medium) | Flagpole on the roof at the S corner | Wall-mounted on the front block's SE end wall at G (-810.30, 149.85), world (-603.4, -561.2), 0.25 m off the wall. Pole z 1.90-8.50 (r 0.06 to 0.04) with a finial, a 0.16 m `MAT_TrimDark` sleeve z 1.90-3.00, and two `MAT_TrimDark` wall brackets with plates at z 2.10 and 3.20. Roof base plate removed. Still `cm_collide = 0` (`F_Roof_Details`). | `renders/fix/front_se.png`, `renders/fix/dock.png`; `model_max_z` 11.36 to 8.66 |
| 2 (low) | Canopy post 5 in front of dock door 3 | `M_CanopyPost5` moved to G u -790.70..-790.45, v 149.45..149.70: at the jog corner, 0.3 m in front of the work-room E wall, 1.0 m clear of door 3 (u ≤ -791.4) and inside the canopy's NE edge. Base -4.60 (DEM -3.36 / -3.50). The canopy's NE edge is carried by post 4, this post and the wall. | `renders/fix/dock.png`; massing closed, verify unchanged |
| 3 (low) | Strip of wall under dock door 3 | Each dock opening now runs down to the lowest wall-line DEM (jambs and centre) minus 0.02; the door head, slats and lites stay referenced to the grade 0.6 m out. Sills: -2.92 / -3.09 / -3.56 (door 3 was -3.21). | audit: `F_SE_Dock_Doors` bottom 0.30 below DEM at its lowest |
| 4 (low, optional) | Raked coping at the SE end of the step wall | **Not done.** The lidar holds the deck at 4.4 to u -804 and shows no wing wall past the step, so the wedge's extent can't be placed from data; the review rated it optional. | |
| 5.1 | Sill tops coplanar with the reveal floors | Sill top = opening bottom + 0.01, and the sill runs 0.04 m into the reveal (`Elev.sill`). | audit: the 17 SW and 5 NE sill coplanar hits are gone; 2 same-material NW hits remain (invisible) |
| 5.2 | Dock vision lites 1 cm off the leaf | 2 cm proud, trimmed to sit between the slats (grade + 1.72..1.96). | audit: the dock lite coplanar hit is gone |
| 5.3 | Recessed SE-bay door leaf 4 cm proud, blue sliver | Leaf 2 cm in front of the recess wall and inset 2 cm inside the frame on each side; frame at the leaf plane. | `renders/fix/entrance.png` |
| 5.4 | Door colour (brown in 2025) | Kept blue (no ninth material), as the review suggested. | |
| 6 | Site items | Left for landscape / integrate: collection boxes, utility pole and wires, dumpster enclosure, lot apron and guard rail, Joncaire apron, Yarrow Way trees (`tree_hero_clash.py --hero oakland_post_office`, shrink `r`), `data/signs.json` style for `SIGN_1` (`effect: raised`, silver-white letters). | |

**After the fixes**
- `hero.mjs verify --accept-iou "<review reason>"`: ok. Roof median 0.04 m, p95 0.16 m, IoU tolerant 0.7915 (waived), 0
  model-only cells, `model_max_z` 8.66.
- `hero.mjs stats`: ok. 2,852 triangles, 8 materials, shadow 268 / 3,000, collider 1,734 / 16,000, not collapsed.
- `renders/review/audit.py` (output in `renders/review/audit_after_fix.txt`): no BURIED glass; all massing closed.
- Pack: `public/models/oakland_post_office.glb`, 105.5 kB, 8 meshes / 8 primitives, 2,828 triangles, `ok: true`.
- Manifest `data/heroes/oakland_post_office.json`: `cmu: false`, no `hideProcedural` (the neighbour at 343 S Bouquet,
  way/535897328, is a separate building), three eye-level viewpoints, the IoU waiver.
