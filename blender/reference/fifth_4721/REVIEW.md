# 4721 Fifth Avenue (`fifth_4721`, OSM way/545283494): independent fidelity review

Reviewer pass 3, 2026-12-09. I did not build this model and I changed nothing in it. The .blend was never saved: every
check ran from read-only scripts (Blender `-b`, no `save_mainfile`). The renders and the Chrome session each held a
`render-lock.mjs` slot (`fifth_4721`), released after each burst.
Plan numbers are in grid G from NOTES.md (TH = 5.49 deg, u east along Fifth Ave, v north):
`x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`. Model: `FIFTH_4721` in `blender/fifth_4721.blend`
(43 mesh objects, 10,102 tris, 7 materials), built by `src/massing.py` + `src/facades.py`.

**CMU status:** CMU's University Communications & Marketing building (CMU building list, CDFD page). Keep `cmu` at its
default (true). The OSM name "Campus Design and Facility Development" is outdated; use the manifest name
**4721 Fifth Avenue**.

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run into scratch without the waiver so the gate shows. The numbers match
  `hero/verify.json` and `hero/stats.json` exactly.
- `renders/review/audit.py` → `renders/review/audit.txt`: world bounds of all 43 objects in G, materials and culling,
  `cm_collide`, `text`, lowest vertices against the bilinear DEM, massing manifold check, buried-glass check (none),
  a coplanar scan of face pairs from different objects/materials, and my own classification of the 242 lidar-only cells
  (`renders/review/lidar_only.json`).
- Raw-point (`src/_pts.npy`) slices: the W wall strip u -56.5..-52.4, v 300-314; the attic roof around the rooftop units
  (0.5 m bins); the modelled chimney footprint; the E and W gaps.
- WORKBENCH renders in `renders/review/` (`renders/review/multi.py`): `top`, 8 obliques `obl000`-`obl315` (70 m out, 55 m
  up), and eye-level `s_front`, `entrance`, `porch`, `sw`, `se`, `e_gap`, `w_gap`, `w_stair`, `nw`, `ne`, `n_rear`, and
  `roof`. A back-face-culled set `cull_*.png` (porch, se, nw, ne, roof, obl180, sw) checks for flipped normals.
- Google imagery, viewed only and never saved: the satellite top-down; 3D obliques from the S (heading 0), W (80-90),
  N (180), E (268) and NE (215); Street View Apr 2023 pano `DatNmHxY9a_j-ReFgvyzRQ` (the builder's square-on front
  match) and Sep 2026 from 4705 Fifth (in full leaf, it hides the W face).

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.08 m, bias -0.06, **0 model-only cells**, model max 19.95 vs DSM 20.13. The IoU gate is missed (0.7926), and I checked the explanation myself (Lidar metrics): no lidar-only cell lies inside or on the building. |
| Massing | 4 | The Google top-down and obliques agree on the plan: a three-storey front range with a full-width attic, the attic's E block running back to the one-storey NE wing, the low W-rear block with its roof terrace, and the rear shed against the W-rear N face. The W-rear N face and the wing's N face read right. Off: rooftop unit positions (defect 5). |
| S facade (Fifth Ave) | 5 | It matches the Apr 2023 pano bay for bay. Seven bays at ±5.0/7.4/9.8 and six attic windows, with the inner pair half behind the raking cornice as in the photo. The two oriels with hoods are on bays 2/6, plus the dark louvred basement openings, the stone base and water table, the dentil cornice, the frieze band and the attic band. `SIGN_1` is on the base by the SE corner, where the pano shows a small dark plaque. |
| Portico & entrance | 4 | Four Tuscan columns, triglyph frieze, pediment, balustrade panels, 9 risers between cheek blocks, three rails, and the black glazed double door with transom in a stone surround. All read right in `porch.png` / `entrance.png`. The frieze is dark bronze, not the photo's blue-grey (accepted in NOTES). The portico roof is mid-grey; Google shows it light grey (nit). |
| E facade | 3 | The Google E oblique (heading 268) shows **7** window columns on floor 2 and the attic. The model has 6 at a 3.06 m pitch. The floor-1 bay window is canted and sits near the S third, not at v 296.8 (defect 1). |
| Hidden faces (W, rear) | 3 | Window counts here are assumed, as NOTES says. The rear wing and the shed match Google N/NE. The lidar shows an **exterior steel stair (fire escape) on the W-rear wall** that is not modelled (defect 2). |
| Roofs | 3 | The low-roof terrace railing, the terrace housing, the sloped housing and the RTUs are all broadly where Google shows them. Off: a chimney the lidar contradicts (defect 3), RTU1 is 1 m too far E, a pipe run is missing (defect 5), and the NE wing roof is dark and ribbed in Google, not light membrane (defect 6). |
| Ground contact | 4 | All massing reaches 1.0-1.9 m below the DEM, and the skins 0.35-1.1 m below. The steps, cheek blocks and portico detail sit on grade (bottom − DEM = 0.00..0.01). The shed and the rear door are on grade. The exception is the three W basement louvres on the S face, which start 0.11 m under grade (defect 7). |
| Model quality (web) | 4 | 10,102 / 60k tris and 7 materials, all shared names. `MAT_GlassDark` is the only glass and is double-sided; the rest are culled. Back-face-culled renders match the normal ones, so there are no flipped faces. No degenerate faces, and the massing is manifold. SHADOW 268 / 3,000, COLLIDER 4,863 / 16,000, `stats` ok. **Lettering rule: compliant.** `SIGN_1` is a 12-tri box with a `(...)` note and `cm_collide = 0`; there are no modelled letters. Two small sliver z-fights (defect 8). |

## Lidar metrics

`hero.py verify fifth_4721` (re-run 2026-12-09 into scratch, without the waiver):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.08 m | <= 0.15, met |
| roof_residual_p95_abs | 0.84 m | <= 1.0, met |
| roof_bias_median | -0.06 m | |
| iou_lidar (raw) | 0.7044 | |
| iou_lidar_tolerant | 0.7926 | gate 0.95 missed, target 0.97 missed (vegetation and neighbours, see below) |
| iou_osm | 0.8324 | OSM outline ~0.9 m W / 1.3 m N of the lidar building (NOTES) |
| cells lidar-only > 1 m | 242 | |
| cells model-only > 1 m | **0** | 0, met |
| model_max_z / dsm_max | 19.95 / 20.13 | |

My classification of the 242 lidar-only cells against the raw returns (`renders/review/audit.txt`, `LO` lines):
- 151 multi-return cells (p90-p10 spread > 1.5 m), i.e. tree crowns: the front lawn trees S of the portico, the crowns
  NW and N of the rear, and the street-side trees.
- 46 low cells, 2.5-4 m above grade:
  - the clipped shrub strip along the W wall (u -55.4..-54.2, v 282-300)
  - a hedge / planting line in the E gap (u -22.8..-21.8, v 287-310)
  - a flat ~2.7 m structure 3.6-6.6 m W of the W wall at u -59..-56, v 305-308 (an enclosure or shed between this
    building and Fifth Neville; not part of 4721)
- 32 "solid" cells > 4 m:
  - front-lawn crown tops at u -54..-39, v 278-283, 5-9 m above grade, sparse, never at roof height
  - the crown N of the rear (u -54..-48, v 315-319)
  - 3 cells at u -58.7..-57.5, v 309-311, flat at 14.8-14.9: the edge of the neighbour roof (13.8-14.9) N of Fifth
    Neville, not a tree as NOTES says, and not this building
- 13 cells have DSM values only (smear).
- **None of the 242 lies inside the model footprint.** The waiver text in `hero/verify.json` is accurate in
  substance; the export can pass it to `--accept-iou` unchanged. One optional precision: "80 tree crowns NW" also
  includes 3 cells of the neighbour roof edge.

The p95 of 0.84 m is not only DSM smear at RTU edges. Part of it is RTU1 sitting 1 m E of the real unit, plus the
missing pipe run (defect 5).

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The E face has 7 window columns, not 6, and the floor-1 bay window is canted, at the wrong bay.**
- **Where:**
  - `F_E_skin`, `F_E_detail` (`FACADE_E`, `TRIM_DETAIL`) and the bay window in `F_Oriels`.
  - In `facades.py`: `E_BAYS = [287.60 + 3.06 * k for k in range(6)]` and `E_BAYWIN = E_BAYS[3]` (v 296.78). The bay
    window boxes are around world (-54.5, 292.9).
- **Evidence:** Google 3D oblique from the E (heading 268, tilt 52, square-on to the E face). The face spans v 285.3 to
  305.1.
  - Floor 2 and the attic each show **7** windows. Scaled along the face, they sit at about v 287.4, 290.2, 292.6,
    295.0, 297.2, 299.7 and 303.2 (±0.5). The pitch is ~2.4 m, with a wider gap before the last.
  - Floor 1 shows a **three-sided canted** bay window spanning about v 291.1-294.7 (centre ~292.9, ~3.4 m wide over
    the angled sides). It also shows 4 flat windows at about v 287.7, 296.9, 299.3 and 302.7.
  - At grade near the S end (v ~287-290) there is a wide dark basement opening (an areaway or door).
  - The model instead has 6 columns at 3.06 m and a 2.6 m square box bay at v 296.78.
- **Fix:**
  - Re-space `E_BAYS` to the 7 positions above (W_BAYS follows E_BAYS, so give W_BAYS its own list, see defect 2).
  - Move the bay window to vc ≈ 292.9 and make it canted: a 2.0 m front plane at bu1, with two 45° side lights back to
    the skin, over a 3.4 m base. Keep the corbel and the hood.
  - Drop the floor-1 windows of the columns the bay covers.
  - About +150 tris.

**2. The exterior steel stair (fire escape) on the W-rear wall is not modelled.**
- **Where:** against `F_W_REAR_skin` (`FACADE_W`), on the W face at u -53.65..-52.54:
  - an upper landing at v 304.3..306.8, z **11.20**, centred at world (-82.1, 299.0)
  - one flight descending N from v 306.9 (z 11.0) to v 310.4 (z 7.75)
  - a level piece at 7.75 over v 310.0..310.8
  - Beyond v 311 a tree crown (11.9-12.4) hides the rest down to grade (4.3).
- **Evidence:**
  - Raw points (`src/_pts.npy`): 40 returns at 11.18-11.27 (σ ≈ 0.03 m) in a 1.1 m strip against the wall over
    v 304.3-306.8. That is a hard horizontal surface, not foliage.
  - Then a straight run falling 11.0 → 10.6 → 10.1 → 9.8 → 9.4 → 9.1 → 8.7 → 8.4 → 8.0 → 7.75 over v 306.9-310.4,
    which is a 42° stair.
  - All of it sits within one cell of the wall, so verify's dilated masks do not flag it.
  - The landing is level with the floor-2 window sill (11.24) of the column at v 305.96, which is the exit onto it.
  - Google 3D from the W shows a dark diagonal on the N end of the W face, but Fifth Neville and the trees block it, so
    it can't be confirmed from imagery.
- **Fix:**
  - In `facades.py`, add a `F_FireEscape` object in `MAT_DarkBronze` (or a shared dark steel material) under
    `<SLUG>_FACADE_W`, with the rails in `TRIM_DETAIL` (`cm_collide = 0`):
    - a 1.1 × 2.5 m grated landing slab at 11.20 (0.08 thick) on two brackets
    - a stringer pair + 20 treads from 11.20 down to 7.75 over v 306.8-310.4
    - a lower landing at 7.75 (v 310.0-311.0)
    - a last assumed flight turning down to grade inside the tree shadow (to v ~313.5, grade 4.3), or a drop ladder
    - 1.07 m rails
  - Turn the floor-2 window at v 305.96 into a door from 11.20 to ~13.6.
  - About +300 tris. Note it in NOTES as lidar-derived.

### LOW

**3. The chimney behind the pediment is contradicted by the lidar and by the pano geometry.**
- **Where:** `F_Roof` (`ROOFS`): `gbox(rf, -41.38, -40.93, 290.25, 290.70, ..., 19.50, BRICK)` + cap to 19.60, at
  world (-68.75, 285.2). It is the first `worst_cells` entry in verify (model 19.6 vs DSM 18.34).
- **Evidence:**
  - 24 raw returns over u -41.8..-40.5, v 289.6-291.4 all lie at 18.3-18.4 (the roof membrane), with 9 of them inside
    the 0.45 m footprint's neighbourhood. A 1.3 m brick stack would return at 19.5.
  - From the Apr 2023 pano (eye ~6.4 at v ~242), the sight line grazing the 18.78 front parapet is already at ~20.3 by
    v 290.5. A 19.60 stack there could not show over the parapet, so the stack in the photo stands much further N.
    It is probably one of the chimneys / the tall stack on the buildings across Clyde St / Ellsworth Ave, which Google
    3D shows behind this building on the same line.
- **Fix:** delete the two chimney boxes (-20 tris). Update NOTES.

**4. The rear NE-wing roof material, and its edge.**
- **Where:** `M_NEWing` top, `MAT_RoofMembrane` (light, 0.82), u -42.2..-26.88, v 304.8..311.95, z 11.1→10.7.
- **Evidence:**
  - Google 3D from the N and NE: the wing roof is dark grey-brown with ribs running N-S (standing seam or a dark ribbed
    sheet), with a light coping rim on all exposed edges.
  - NOTES itself says "the imagery shows a dark membrane".
- **Fix:**
  - Give the wing top `MAT_MetalRoof` (already in the file, so no new material).
  - Add a 0.15 m coping (`MAT_Limestone`) on the wing's N and E edges at the roof line.
  - About +24 tris.

**5. RTU1 sits 1 m too far E, RTU3 overhangs E, and a pipe / duct run on the attic roof is missing.**
- **Where:** `M_RoofUnit1` (u -32.6..-30.4, v 292.2..296.6) and `M_RoofUnit3` (u -33.0..-30.4, v 299.4..302.6), around
  world (-59.5, 290.0).
- **Evidence:** a 0.5 m raw-point map of the roof (max z per bin):
  - RTU1's top (19.8-19.9) covers u -33.5..-31.5, v 291.5..296.5. Model u -32.0..-30.4 is roof (18.3), so 57 % of the
    returns inside the model RTU1 are at roof level.
  - The RTU2+RTU3 block reads as one unit at u -37.5..-31.0, v 298.5..302.4. Model RTU3 runs to u -30.4 / v 302.6
    over bare roof.
  - A narrow continuous line at 19.3-19.4 runs N-S at u -30.0..-29.5 from v 292 to 302.5 (pipes / conduit on
    sleepers, ~1 m high), absent from the model.
  - Google 3D from the E shows several condensers with 4 fans each and a light-blue glazed top on the sloped housing
    (`M_RoofHatch`). That housing is probably a skylight, so its slope could be `MAT_GlassDark`, but that is optional.
- **Fix:**
  - In `massing.py` set RTU1 to u -33.5..-31.5, v 291.5..296.5 and RTU3 to u -33.0..-31.0, v 299.0..302.3.
  - Add a 0.5 × 10.5 m box at u -30.0..-29.5, v 292.0..302.5, top 19.35 (`MAT_MetalPanel`; it is small, so it can go
    in `F_Roof`).
  - Re-run verify: the p95 should drop.

**6. The NE wing roof has no edge detail.** This is covered by the coping in defect 4. A separate note: the low W-rear
roof parapet top (15.65) and the E-LOWBLOCK skin are right.

**7. The three W basement louvres on the S face start below grade.**
- **Where:** `F_S_skin` / `F_S_detail`, the louvres at u -50.1 / -47.9 / -45.6, z 4.53-5.73. Grade there is 4.64-4.65
  (DEM at v 284.6). The E louvres are fine (grade 4.0-4.5).
- **Evidence:**
  - The bottoms are 0.11 m under the terrain, so each louvre is clipped by the ground.
  - The Apr 2023 pano shows a stone strip under every basement opening.
- **Fix:** louvre bottom = `max(4.53, gzu(u, V_SKIN - 0.6) + 0.20)`, the same rule the other faces use. 0 tris.

**8. Two small sliver z-fights between different materials.**
- **Where and evidence:**
  - (a) `window(..., sill=True)`: the stone sill box spans w OFF-0.02..OFF+0.07 with its top at z0. That puts its top
    in the same plane as the brick reveal bottom (`skin()`, w G_W..OFF) over a 2 cm strip across every sill. The scan
    hits are in `F_S_skin`, `F_E_skin`, `F_W_skin`, `F_W_REAR_skin`, `F_N_REAR_skin`, `F_N_WING_skin` and
    `F_N_ATTIC_skin`, mostly at z 6.87.
  - (b) `oriel_s()`: the side faces of the glass box (`"xX"` at u0 / u1) share a plane with the side posts at u0 / u1
    (`MAT_GlassDark` vs `MAT_Limestone`, 0.10 × 2.34 m per post, 13 hits). The E bay window has the same pattern
    (glass `"yY"` vs side posts at bv0 / bv1).
- **Fix:**
  - (a) Start the sill at w = OFF (`W.box(W.mb, a-0.08, b+0.08, OFF, OFF+0.07, ...)`), or skip the reveal's bottom
    face when there is a sill.
  - (b) Inset the side glass by 0.01 (u0 + 0.01 / u1 - 0.01), or build the glass box `"y"` only and let the posts plus
    0.01-inset side panes close it.

### Open questions (not defects)

- **E side at grade:** Google 3D (heading 268) shows a light, rounded canopy against or near the E wall at about
  v 298-302. The lidar shows a 2.7-3.9 m-high strip in the E gap. This could be the covered bike storage from the 2016
  renovation article, which NOTES assigns to the rear shed. A Street View or photo from the Fifth & Clyde plaza would
  settle it. Leave it unmodelled until then.
- **W face column count:** the model has 8 columns (the E rhythm plus v 305.96 / 309.02). Google from the W is blocked
  by Fifth Neville. Once defect 1 changes E_BAYS, give the W face its own list, `W_BAYS`. Keep the current positions,
  with v 305.96 as the fire-escape door.
- **W-rear N face:** Google N shows the floor-2 windows as two wider (possibly tripartite) openings rather than 3
  singles at u -50.3 / -47.1 / -43.9. At that resolution this is acceptable.

### Not defects / accepted

- The IoU gate miss is vegetation, a neighbour roof edge and DSM smear, which I verified above. Use the
  `hero/verify.json` `iou_waiver` text at export.
- These coplanar pairs are same-material or hidden, so they cause no flicker:
  - parapet copings shared between skins (`F_S_skin`/`F_E_skin`/`F_W_skin`/`F_N_ATTIC_skin`/`F_W_ATTIC_skin`, all
    `MAT_Limestone`)
  - massing faces shared between `M_Body`/`M_Attic`/`M_AtticParapet`/`M_LowParapet`/`M_NEWing` (brick to brick,
    behind the skins)
  - the underground bottoms of `M_Body`/`M_NEWing`/`M_RearShed`
  - the bottoms of `M_RoofUnit2`/`M_RoofUnit3`
  - the dentil course and bed moulding where walls meet (limestone to limestone)
- The diagonal light streaks in `porch.png` are WORKBENCH stencil-shadow artifacts, not geometry: `cull_porch.png` is
  identical, and the runtime uses `SHADOW_FIFTH_4721`.
- `SIGN_1` is a `(...)` note, which is correct for an illegible plaque.
- Left out, and acceptable: the front lawn, trees, shrubs and the blue emergency phone (landscape); the frieze colour
  (dark bronze for blue-grey); the column entasis detail.
- For the integrate step, expect `tree_hero_clash.py` hits from:
  - the front-lawn crowns over the steps / porch front (u -54..-39, v 278-283)
  - the NW crown over the W-rear block and the fire-escape foot (u -56..-52, v 311-314)
  - the crown N of the shed (u -54..-48, v 315-319)

## Fixes after review (export pass, 2026-12-09)

All in the re-runnable scripts (`src/massing.py`, `src/facades.py`; pre-fix copies `src/*_preexport.py.bak`). Box UVs
(1 unit = 1 m) are re-applied to every mesh by `facades.py`. Check renders: `renders/export/` (e_gap, w_stair, nw, ne,
roof, obl090), made with `renders/review/multi.py` under the render lock.

| # | Defect | Fix |
|---|---|---|
| 1 (medium) | E face 6 columns, square bay at v 296.8 | `E_BAYS` = 287.40 / 290.20 / 292.60 / 295.00 / 297.20 / 299.70 / 303.20 (floor 2 + attic on all 7). Floor-1 flat windows only on 287.4 / 297.2 / 299.7 / 303.2. The bay window is now canted at v 292.9: a 3.4 m base on the skin, a 2.0 m front 0.70 m out and 45-degree side lights, with a corbel, a stone base and head, a metal hood, four corner posts, a front mullion and meeting rails. A 2.6 m dark basement opening at v 287.5-290.1 replaces the two S basement windows. `W_BAYS` is its own list (old positions). |
| 2 (medium) | Fire escape missing | `F_FireEscape` (`FACADE_W`, collides: landings, treads, stringers, brackets, posts) plus `F_FireEscape_rails` (`TRIM_DETAIL`, `cm_collide = 0`), all `MAT_DarkBronze`. Upper landing at 11.20 (u -53.65..-52.54, v 304.3..306.8), a 19-riser flight N to a 7.75 landing (v 310.4..311.6), then an assumed 19-riser flight N to grade 4.28 at v 315.45. 1.07 m rails. The floor-2 window at v 305.96 is now a door (11.20-13.95, transom, lintel). |
| 3 | Chimney contradicted | Deleted. |
| 4 / 6 | NE wing roof light, no edge | `M_NEWing` top is `MAT_MetalRoof`. `F_WingCoping` (`ROOFS`) adds a limestone coping on the E and N edges that follows the roof slope (roof + 0.15) and also hides the massing wall above the wing's cornice band at the S end. |
| 5 | RTUs misplaced, pipe missing | A 0.5 m raw max-z map put RTU1 at u -33.5..-31.5, v 291.5..296.5; RTU2 at u -37.5..-33.9, v 298.0..301.4 (19.60); RTU3 at u -33.5..-31.0, v 298.5..302.5 (19.75, not 19.60). `M_RoofPipe` is 0.25 m wide at u -29.87..-29.62, v 292.0..302.5, top 19.35 (narrow, because the p50 of those bins is roof). The `M_RoofHatch` slope is `MAT_GlassDark` (skylight). |
| 7 | S louvres under grade | Basement openings take grade as max(DEM 0.6 m out, DEM 1.2 m out) + 0.20. The three W louvres now start at ~4.85. |
| 8 | Z-fights | Sills, lintels and the door surround start at w = OFF, so they no longer share a plane with the reveals. The oriel glass box is inset 0.01 m from its side posts. The new canted bay has no coplanar glass and stone faces. |

Not changed (open questions): the possible E-gap canopy, the W column count, and the W-rear N window shapes.

After the fixes, `hero.mjs verify` (same waiver, cell count updated to 234): roof median 0.08 m, p95 0.84 m, bias
-0.04, `iou_lidar_tolerant` 0.7995 (was 0.7926), 0 model-only cells, model max 19.95. `stats`: 10,742 tris,
7 materials, SHADOW 280, COLLIDER 5,377 (not collapsed). Pack: 7 meshes / 7 primitives, 10,730 tris, 307.4 kB,
`ok: true`.
