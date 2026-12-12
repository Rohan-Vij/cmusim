# Bellefield Presbyterian Church bell tower: independent fidelity review

2026-12-12. I did not build this model and changed nothing in the .blend. Every probe ran in Blender `-b` without
saving. Renders and the one Chrome session held a `render-lock.mjs` slot (owner `bellefield_church_tower`).

Frame from NOTES.md (TH 20.0°, origin (−539.40, 203.00)): `u` runs ENE along the Fifth Ave (S) face and `v` runs NNW
along the N Bellefield Ave (W) face. `x = −539.40 + u cos − v sin`, `y = 203.00 + u sin + v cos`. Model:
`BELLEFIELD_CHURCH_TOWER` in `blender/bellefield_church_tower.blend`, 48 mesh objects, 14,370 tris, 7 materials, no signs.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run now (numbers below).
- Read-only probes in `renders/review/`:
  - `probe.py`: object inventory, extents in (u, v), DEM at the base.
  - `probe2.py`: same-facing coplanar faces, and clearance to `public/models/bellefield_towers.glb` imported in place.
  - `probe3.py` / `probe4.py`: winding and orientation per connected component.
  - `probe5.py`: ray-parity normal test on `M_Shaft`.
- I re-ran the builder's `src/classify.py` (read-only) and spot-checked the lidar-only sample cells against DSM − DEM.
- A lidar point analysis of the turret (`src/_pts.npy`) by height band.
- Headless WORKBENCH renders in `renders/review/` (made by `multi.py`, with `bellefield_towers.glb` imported):
  - `top`, `obl000…obl315`, the four Street View eye-level views, `portal_close`, `steps_side`, `ne_gap`, `top_gap`,
    `crown` and `belfry_s`.
  - The same views with backface culling in `renders/review/cull/`. That is what a single-sided glTF material shows.
- Two **matched Street View cameras** (`svmatch.py`, made from the pano lat/lon through `pipeline/config.to_local`, with
  the same heading, pitch and vertical fov): `sv_portal_match.png` and `sv_sw_match.png`.
- Street View, viewed only (nothing saved or traced):
  - `rh7RWkweeNXNsdY2Mcn95w` (Fifth Ave in front of the portal, Dec 2024), wide and zoomed onto the belfry and gallery.
  - `bzzuajGfai6RSms8Weqmkw` (Fifth / N Bellefield corner, Nov 2024), wide and zoomed onto the SW turret and the W
    and S ground stages.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Deck residual median 0.04 m, p95 0.05, 0 model-only cells. The turret crown top is 46.13, against a lidar maximum of 46.15. In the matched Fifth Ave camera, every stage line falls within a few pixels of Street View: turret top, parapet, gallery, belfry hood and lancets, 3-light band, gable apex, portal arch, door and steps. Only the IoU gate is missed, and only because of neighbours (see "Lidar"). |
| Massing | 5 | 6.17 × 6.04 m shaft, crenellated parapet (rim median −0.05 after the crenels were cut), cornice, engaged SW turret with corbel and crown, and stepped buttresses at NW, NE and SE. Pass 1 under-sized the turret in my first impression from the near-corner pano. The matched `sv_sw_match` camera settles it: the turret is about 70 px wide at portal level in both the model and Street View. The lidar crown points spread to r 0.84–0.95 at 46.1, which agrees with the model's r 0.92. |
| S facade (Fifth Ave) | 4 | Matches Street View: a centred pointed portal with a red double door, traceried tympanum, jamb colonnettes and a gabled hood rising almost to the 3-light band; the band on a corbelled shelf; a belfry of two louvred lancets with an oculus under one pointed arch; a gallery of 4 arches under the corbel table. Missing: the carved lattice (diaper) frieze between the belfry hood and the gallery sill, and the belfry arch's several moulded orders (defect 3). |
| W facade (N Bellefield Ave) | 4 | A pointed traceried window over a pair of small square-headed lights, the 3-light oriel band, belfry and gallery all match `bzzuajGf…`. In Street View the two small lights are separate openings below the traceried head, with a sill line between them; the model puts them inside one recess (defect 5). |
| N and E facades | 4 | The N band shelf (22.2–22.5) and the belfry hood apex (34.6) are lidar-confirmed. The ground-stage lancets on N and E are assumed, because neither face is visible at grade (behind the Towers lobby and the maple). That is a reasonable, plain choice. |
| Turret & crown | 4 | Full-height round turret with string rings, slit lights on the SW facet, a corbel flare and a 4-merlon crown, plus the gargoyle placed on the three 42.7 m lidar returns. Street View shows the same silhouette above the parapet. |
| Roofs / parapet | 4 | Crenels are cut (sill 43.08, merlons to 43.63), with dressed copings. Street View shows about 4 merlons per face, as modelled. The deck is flat membrane at 42.83. |
| Ground contact | 5 | Every wall, buttress and the turret run to 9.09, below the lowest DEM under the footprint (9.77 at the SW corner, 10.16 at the NE). The plinth top at 10.70 shows 0.55–0.93 m of water table, which is right for the falling grade. The step foot is at 9.63 against a DEM of 9.60–9.68, so nothing floats or is buried. |
| Entrances & street | 4 | The only public door (S portal) is centred, as Street View shows. Sill 10.80, landing 10.78, recess floor 10.80. `Entrance_S_Steps` has 6 risers of 0.191 m, and the first riser off the paving is 0.14–0.22 m, so every collider riser is ≤ 0.35. The handrail is `cm_collide 0` and blocks nothing. The flight reaches 2.65 m into the sidewalk, and the Fifth Ave curb is 8.2 m from the door (`streets.json`). Minus one point: the stone cheek walls / flanking blocks at both ends of the flight are missing and nobody owns them (defect 2). |
| Interface with `bellefield_towers` | 5 | With the Towers glb imported in place, the minimum clearance is 1.26 m (`M_Cornice` NE corner to the slab at 40.95), then 1.43 m (corbel table) and 1.55 m (parapet). There is no BVH overlap. No Towers geometry lies inside the tower-plus-steps plan box. The Towers manifest has `hideProcedural: []` and documents that it does not hide this tower. This hero replaces the procedural box through its own key `way/104206036`, so no `--hide` is needed. |
| Model quality (web) | 4 | 14,370 / 60k tris. `SHADOW` 2896 / 3000 (tight), `COLLIDER` 8630 / 16k. 7 materials named as on other heroes. `MAT_StainedGlass` is the only glass and is double-sided. The culled renders show no missing faces: louvres, tracery, door, jambs and copings all render from outside. Same-facing coplanar faces occur only underground (z 9.09) or inside the parapet (merlon bottoms at 43.06), and as two 0.06 m² slivers per corner at the coping/merlon junction (43.09): invisible. Small debt: 20 zero-area faces and 8 inward-facing slivers (0.02 m² in total) in `M_Shaft` (defect 6). The diagonal streaks in the Workbench renders are its stencil-shadow artefact on the non-manifold `Trim_*` detail. The runtime shadow comes from the massing proxy, so they do not apply. |
| Signage | n/a | The tower has no signs, which is correct. The blue interpretive sign on a post in the E plaza belongs to the landscape. |

## Lidar (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.4812 | gate ≥ 0.95 ✘, target ≥ 0.97 ✘ (neighbours, see below) |
| roof_residual_median_abs | 0.04 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.05 m | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| cells_lidar_only_beyond_1m | 69 | all neighbours or vegetation |
| model_max_z / lidar max | 46.13 / 46.15 | ✔ |

I re-ran `src/classify.py` and checked the samples myself (DSM − DEM). The cells at (−539…−533, 206…211) are DSM
41.1–42.6, which is 31–32.6 m above grade: the Bellefield Towers slab and curve. The cells at (−537…−531, 196…202) are
DSM 18–24, 11–14 m above grade, with irregular heights: the maple E/SE of the tower and the Fifth Ave street tree.
(−542, 207) is 2.6 m above grade: the hedge. With them excluded, `iou_lidar_tolerant` = **1.0000**. **The IoU miss is
fully explained.** The model leaves no lidar surface of the tower uncovered and adds nothing the lidar lacks.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. `hero.mjs verify` fails the IoU gate. Export, pack and manifest need the waiver, and the manifest needs `cmu: false`.**
- **Where:** `hero.mjs verify bellefield_church_tower` exits 2 (`gate_missed: iou_lidar_tolerant 0.4812`). The 25 m²
  footprint sits inside verify's 6 m band together with the Towers slab, the plaza maple, the street tree and the hedge.
  Separately, `hero.mjs manifest` never writes `cmu`. `build_buildings.py` honours `"cmu": false` only when the manifest
  carries it, as the other non-CMU heroes do (for example `bellefield_towers`).
- **Fix:**
  - Run the export chain with `--accept-iou "Bellefield Towers' slab and curve (40 cells) and the plaza maple, Fifth Ave
    street tree and hedge (29) lie inside verify's 6 m band around this 25 m2 footprint; excluding them
    iou_lidar_tolerant = 1.0, 0 model-only cells"`.
  - After `hero.mjs manifest`, add `"cmu": false` to `data/heroes/bellefield_church_tower.json`.
  - Keep `hideProcedural` empty.
  - Use the NOTES viewpoints `fifth-ave-portal`, `fifth-bellefield-corner` and `fifth-ave-east`.
  - Add the sources from NOTES.

**2. The cheek walls / flanking blocks of the front steps are missing, and nobody owns them.**
- **Where:** `Entrance_S_Steps` (FACADE_S), u −2.1…3.87, v −6.07…−3.42, z 9.09…10.78. The ends of the flight are
  open-sided. The landing's W end (u −1.60) leaves a 0.25 m notch to the turret base (u −1.85). The bottom treads are
  straight where Street View shows them flaring round the turret.
- **Evidence:** Street View `bzzuajGf…` shows a dressed stone block / cheek wall at the E end of the flight, at the
  height of the landing, against the hedge. NOTES hands "the low stone curb or cheek walls" to the landscape. But
  `data/landscape/bellefield_fifth.json` says "Bell-tower steps … not modelled" and has no cheek wall, so neither side
  builds them. The entrance is the hero's main sidewalk view.
- **Fix:**
  - In `facades.py`, add `Entrance_S_Cheek_E`: a stone block u 3.37…3.87, v −4.42…−3.42, z 9.09…11.15
    (`MAT_SandstoneDressed` cap 0.08 m), collide on. The landing is 1.0 m deep, so the block sits beside it and does not
    block the flight.
  - Add a sloped cheek wall `Entrance_S_Cheek_W` along u −2.1…−1.75 from the landing down to the foot. It closes the
    notch to the turret and stops the player at the open side.
  - Keep every riser ≤ 0.35 and do not narrow the treads.
  - Optional: wrap the two lowest treads round the turret base on a 3–4 segment arc.
  - Re-check that `steps_side` and `portal_close` still read, and that `SHADOW` stays ≤ 3000: the cheeks are facade
    objects, not massing, so they should not count.

### LOW

**3. The carved lattice frieze and the belfry's moulded orders are missing (S, and by symmetry the other faces).**
- **Where:** between the belfry hood apex (34.60) and the gallery string course (36.82–37.07) on each face. The belfry
  arch is `Trim_*` and `Tracery_*`, 27.55 → 34.30.
- **Evidence:** zoomed Street View `rh7RW…` (Dec 2024). Just under the gallery sill is a band about 0.8–1.0 m tall of
  carved diaper / lattice panels, a little proud of the wall. The belfry arch has two or three receding moulded orders on
  clustered jamb colonnettes, not one archivolt and hood. The gallery arches are deep and stand on clustered colonnettes.
- **Fix:**
  - In `facades.py`, add a `<SIDE>` frieze panel z 35.70…36.70, 0.04 m proud, spanning the face between the turret and
    the NE/NW returns. Do it as a relief of small diamond lozenges (`MAT_SandstoneDressed`) in `TRIM_DETAIL`
    (`cm_collide 0`), about 2–3k tris for all 4 faces.
  - Add one more receding order (offset 0.12, depth 0.10) to the belfry `arch_ring`.
  - The massing does not change.

**4. The shadow proxy is at 2896 / 3000.**
- **Where:** `SHADOW_BELLEFIELD_CHURCH_TOWER` is built from the massing (35 objects). Its openings are real holes in
  `M_Shaft`.
- **Fix:** none needed now. Any massing addition for defect 2 or 3 must go into facade or detail collections, not
  `_MASSING`. Otherwise run `hero.mjs stats` before export.

**5. On the W window, the small lights should sit below the traceried head as separate openings.**
- **Where:** `Tracery_W` / `Trim_W` and the W hole in `M_Shaft`, u −3.05, v −1.4…0.7, z 11.85–16.20. The lights are at
  12.05–13.05, inside the one pointed recess.
- **Evidence:** Street View `bzzuajGf…`, zoomed. A pointed window filled with fan tracery, then a stone sill line, then
  two small square-headed openings divided by a colonnette, lower down.
- **Fix:** put a 0.15 m stone transom/sill band across the recess at about 13.25 (a dressed `box`), so that the head
  reads as a separate window over the pair of lights. Optionally give the tympanum and the W head a foiled fan pattern
  (radiating lights with cusped heads) in place of the 7- and 6-spoke wheels. This is cosmetic.

**6. `M_Shaft` has slivers.**
- **Where:** `M_Shaft` has 20 zero-area faces, at the 3-light band lintel z 20.75, the gallery springing z 37.10, the
  portal springing 13.45 and the belfry sill 27.85, on all faces. It also has 8 inward-facing slivers (0.02 m² in
  total), the largest at (u 0.28, v −2.96, z 33.46) in the S belfry arch soffit. 36 edge pairs have mixed winding.
- **Fix:** in `wall()`, dissolve degenerate faces (`bmesh.ops.dissolve_degenerate(dist=1e-4)`) before `to_mesh`, then
  `recalc_face_normals` on the shaft. It is invisible now, but it keeps the collider and shadow clean.

**7. Landscape overlaps at the tower base (integrate step / landscape owner; not a lane file).**
- **Where:** `data/landscape/bellefield_fifth.json`.
  - `bell_tower_bed_wall` (planter edge, 0.45 m) starts at (u 2.92, v −1.91), 0.2 m inside the E face (u 3.12).
  - `bell_tower_bed_e` (planting) covers u 2.92…3.24 against the E face and the NE buttress (u 3.12…3.57,
    v 1.87…2.62).
  - `bell_tower_hedge_bed` (boxwood / yew mulch) runs along the W face at u ≈ −3.12 and contains the NW_W buttress
    footprint (u −3.5…−3.05, v 1.87…2.62).
  - The `fifth_n_walk_corner` paving hole is the OSM outline (5.2 × 4.8 m), which is smaller than the tower. That is
    harmless: the paving is hidden under the walls.
- **Fix (landscape):** start the planter wall at u 3.60 (clear of the buttress) and clip both beds 0.1 m off the face and
  buttress lines, so that no shrub spawns inside stone. At integrate, also run `tree_hero_clash.py --hero
  bellefield_church_tower`. Only `t4174` (−526, 197, r 7.7) is within 14 m, and its crown stops about 10 m short of the
  SE buttress, so I expect 0 clashes.

### Noted, not defects

- The procedural box `way/104206036` (top 43.38) is replaced through the hero's own key. The Towers' iouWaiver already
  lists the bell tower's 27 cells.
- The handrail (`cm_collide 0`) has a top post on the landing in front of the right portal jamb. It does not block the
  door.
- The maple E of the tower (lidar canopy DSM 18–24 at (−532…−531, 198…202)) has no entry in `public/data/trees.json`
  near the tower. That is a landscape question, not this hero's.

## Fixes after review (export pass)

All fixes are in `src/facades.py`; the pre-export copy is `src/facades_preexport.py.bak`. Re-run with
`blender -b blender/bellefield_church_tower.blend --python blender/reference/bellefield_church_tower/src/facades.py`.
Check scripts that don't save: `src/check_export.py` (shaft topology, new parts) and `src/check_towers_clearance.py`
(distance to `public/models/bellefield_towers.glb`). Renders are in `renders/export/`: `entrance.png`, `steps_sw.png`,
`steps_se.png`, `frieze_s.png` and `w_window.png`.

| # | Defect | Fix |
|---|---|---|
| 1 | IoU gate; manifest `cmu` | Verify ran with `--accept-iou` and the waiver text from this review. 69 lidar-only cells (Bellefield Towers 40, trees and hedge 29); `iou_lidar_tolerant` 0.4812 waived, `roof_residual_median_abs` 0.04, p95 0.05, `cells_model_only_beyond_1m` 0, `model_max_z` 46.13. The cheek walls add no cells. Manifest: `"cmu": false` added by hand, `hideProcedural` [] (the tower replaces its own OSM box), plus viewpoints, sources and a note with the landscape hand-off. |
| 2 | Steps have no cheek walls | `Entrance_S_Cheek_W` and `Entrance_S_Cheek_E` (FACADE_S, both collide, 46 tris each). Each one is a flat block beside the landing, tucked 0.05 m into the wall (W, which closes the turret notch) or the E-face SE buttress (E), plus a sloped block down the flight. The inner edge follows the widening treads (u −1.55 → −2.05 on W and 3.32 → 3.82 on E), so every tread end is buried in stone and the treads keep their full width (u −1.55..3.32 at the landing). The cheeks are 0.45 m thick and their tops run from 11.15 at the landing to 10.03 at the foot (0.40 over the paving), under a 0.08 m dressed cap. Landing 10.78, sill 10.80, 6 risers of 0.191 m: all unchanged. |
| 3 | Missing diaper frieze; belfry arch has one order | `Trim_Frieze` (TRIM_DETAIL, `cm_collide` 0, 1,812 tris): on each face, a dressed panel at 35.70–36.70, 0.03 m proud, with 0.08 m fillets above and below and two staggered rows of lozenges (0.30 m pitch, 0.035 m relief). It stops clear of the turret, and the S and N panels wrap the corners. Belfry: two more receding orders, an archivolt at the reveal edge (offset −0.02..0.08, w −0.06..0.02) and an inner order on the jamb colonnette capitals (offset −0.16..−0.04, w −0.18..−0.08), in `Trim_*`. |
| 4 | Shadow budget tight | Nothing new is in MASSING. `SHADOW` is still 2896/3000. |
| 5 | W window lights inside one recess | A dressed transom band across the recess at 13.14–13.30 (0.16 m proud of the back plane), with a drip at 13.10–13.15, in `Tracery_W`. The pair of lights now reads as separate openings under the traceried head. The spoked wheels were kept (cosmetic, optional). |
| 6 | `M_Shaft` slivers / winding | `MB.mesh(clean=True)` for the shaft triangulates the n-gons, runs `dissolve_degenerate` and flips the longest edge of each remaining collinear sliver (5 slivers, at the band lintel 20.75 and the gallery springing 37.10, with the shape kept), and then, because the shaft is a closed manifold, runs `recalc_face_normals`. Result: 0 zero-area faces, 0 non-manifold edges, 0 mixed-winding edges, and a signed volume of +1204.73 m³, unchanged. |
| 7 | Landscape overlaps | Not a lane file. It is carried in the manifest `note` for the landscape owner at integrate: start `bell_tower_bed_wall` at u 3.60, and clip `bell_tower_bed_e` / `bell_tower_hedge_bed` 0.1 m off the faces and buttresses. Also run `tree_hero_clash.py --hero bellefield_church_tower` at integrate. The new E cheek ends at u 4.27 at the foot, v −6.12..−3.37. |

**After the fixes:** `hero.mjs stats` ok. 17,594 tris (was 14,370), 7 materials (glass `MAT_StainedGlass`), `SHADOW` 2896/3000,
and `COLLIDER` 10,162/16,000 (was 8,630; the frieze panel and fillets are kept as detail panels; not collapsed). The pack
gives `public/models/bellefield_church_tower.glb` at 598.4 kB: 7 meshes / 7 primitives, glass-id 70 punched triangles, ok.
Clearance to the `bellefield_towers` glb is still 1.256 m at the minimum (NE cornice), with the frieze 1.50 m clear and the
cheek walls 6.2 m clear.
