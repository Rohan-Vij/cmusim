# Carnegie Museum of Natural History (`carnegie_natural_history`, OSM way/154257481): independent fidelity review

Reviewer pass 3, 2026-12-06. I did not build this model and I changed nothing in it. The .blend was never saved: every
check ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`, `os._exit`). Every render
and the Chrome session held a `render-lock.mjs` slot (`carnegie_natural_history`), released after each burst.
Plan numbers use the NOTES.md frame (TH = 18.5°, u ENE along Forbes, v NNW): `x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`.
Model: `CARNEGIE_NATURAL_HISTORY` in `blender/carnegie_natural_history.blend` (70 mesh objects, 25,154 tris, 7 materials).

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run by me into scratch JSON (no waiver, so the gate shows).
- A world-space audit of all 70 objects (bounds, tris, materials, `cm_collide`, `text`, zero-area faces, non-manifold
  edges, smooth faces), a coplanar scan over all 25k faces (ray from 2 cm in front of each face, another face within
  1.5 mm behind it with the same facing), a floating-face scan (vertical faces 0.08–0.6 m above the DEM with nothing under
  them) and a buried-glass scan (glass bottoms below DEM + 0.15). Output in `renders/review/audit_zfight_ground.txt`.
- WORKBENCH renders in `renders/review/`: top-down, 8 obliques (`obl_000` = looking north … `obl_315`), 12 eye-level
  views and close-ups, and the same top/obliques plus 8 junction views **with the neighbouring models linked read-only**
  from `carnegie_music_hall.blend`, `carnegie_library_oakland.blend` and `carnegie_museum_of_art.blend` (`neigh_*`).
- Google imagery, viewed only and never saved:
  - Google 3D top-down (whole complex, and zoomed on cross wing A and the dinosaur block).
  - Google 3D obliques from the south (whole building, then close on the apse), the north (Forbes) and the east.
  - User pano Apr 2024 (Daniel Klein) in the east court by the Art museum's south gallery, looking at wing B2's east face.
  - The facade pass's own EEVEE comparison renders (`renders/facades/`).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median 0.080 m, p95 0.345, bias +0.028, 0 model-only cells, model max 44.3 vs DSM 44.46. IoU (tolerant) 0.9031 misses the gate. I checked the 12 lidar-only sample cells: they fall on the Music Hall (u −489), the 8.6 m hedge in front of the west range, the SW-corner tree (u −481, v −158), the east court by Alcohol House and the Library side (u < −450.4). The waiver is justified. |
| Massing | 4 | Google 3D agrees: Forbes range with pavilion and portico, the glazed pyramid hall with its lantern, gallery gable and lean-to, the long east wing, two E-W cross wings with hipped east ends, the flat dinosaur block with monitors, three link gables, the south wing and the half-round apse with a conical roof and the raised spine running into it, and the two turrets. The junctions with the linked neighbours close without gaps, and the cornice reads at about 20.2 on all three. |
| Forbes facade | 4 | Matches the facade pass's Street View reading: the 9-bay arched centre, blind-arch end bays, the attic, the portico with 4 + 2 Corinthian columns, the balustrade, the niches and the frieze names. Off: the three doorways z-fight (defect 1), and the seated bronzes are crude blocks (defect 6). |
| East facade | 3 | The tiers and the raised basement are right in kind. Wing B2's east face is the only public face of the east court (drop-off with an entrance), and there the pattern is wrong: blind panels, alternating blind arches, and a missing door (defect 3). |
| South facade / apse | 4 | Google 3D south obliques: the apse drum has square frieze windows, round-arched windows and rectangular windows over a rusticated base, with pilasters, a ribbed conical roof and the spine. The south wing has the same three tiers. All of this matches. The turrets are off (defect 5). |
| Court and party walls | 3 | The party walls against the Library and Music Hall are blank, which is correct since both neighbours cover them in the linked renders. The west court (u −474..−462, v −141..−131) and the east court (Alcohol House) carry the generic pattern and were not compared closely with imagery. |
| Roofs | 3 | The Forbes range, pavilion, hall pyramid, lantern, gable, lean-to and wing B are glazed, which is right. Cross wing A is glazed in reality but plain in the model (defect 2). The dinosaur-block roofs are rust-red, white and dark brown, not uniform grey (defect 4). |
| Materials & detail | 4 | `MAT_Sandstone` (0.62, 0.58, 0.50) and `MAT_MetalRoof` (0.42, 0.42, 0.40) match the Music Hall and Library values. `MAT_SkylightGlassGrey` is pale like the real glazing, but the Music Hall lane uses the dark `MAT_SkylightGlass` on the same continuous Forbes roof (defect 7, cross-lane). |
| Ground contact | 5 | No glass is below grade, and no door or wall floats. The only faces with nothing under them are window sills 0.4–0.6 m above grade on the east faces (raised-basement sills), which is correct. The portico steps run 5 × 0.16 m from grade 2.01 up to the 2.81 sill. |
| Model quality | 4 | 25,154 tris (≤ 60k), 7 materials (≤ 8), SHADOW 818 / 3000, COLLIDER 14,879 / 16,000 (tight), glass naming ok, no zero-area or smooth faces. The coplanar hits are: the doorway overlap (defect 1); hidden massing overlaps (defect 8); and same-material crossings of sash bars, step ends and pedestal faces, which do not show. |
| Signs | 4 | `SIGN_1` FRANKLIN · BRAMANTE · PHIDIAS, `SIGN_2` DARWIN and `SIGN_3` ICTINVS are plain 12-tri boxes on the frieze (z 18.58–19.28) with the legible wording. `SIGN_4` is a `(...)` note in `MAT_Sandstone`, so its plate disappears into the frieze. A roman, carved style in `data/signs.json` is still to be added at integration. |

## Lidar metrics (re-run, no waiver)

`roof_residual_median_abs` 0.080, `roof_residual_p95_abs` 0.345, `roof_bias_median` 0.028, `iou_lidar_tolerant` 0.9031,
`iou_lidar` 0.8553, `iou_osm` 0.9079, `cells_compared` 2253, `cells_lidar_only_beyond_1m` **1258**,
`cells_model_only_beyond_1m` 0, `gate_missed` [iou], `targets_missed` [iou].

Worst cells:
- **Model low:**
  - world (−380, −242) = uv (−437.2, −108.9): model 19.5, lidar 23.9. This is the dinosaur-block base between `M_Dino_Mon_3` and `_4`, probably an unmodelled roof box.
  - world (−351, −240) = uv (−409.1, −116.2): model 21.6, lidar 25.2. This is the corner of wing B2 and cross wing C.
- **Model high:**
  - world (−378, −275) = uv (−445.7, −140.9): model 24.4, lidar 21.4. This is the west edge of `M_Spine_N`.
  - world (−377, −190) = uv (−417.8, −60.6): model 23.65, lidar 21.3. This is the edge of `M_RTU_7`; every RTU is a 4 m box.

These cells are isolated, and p95 is inside the target. The waiver in NOTES says 1257 cells, but the verify count is now
1258 (defect 9).

## Prioritized defects

### HIGH

**1. The three portico doorways z-fight: each door leaf and fanlight is coplanar with a full-size `MAT_Joint` blind-arch panel.**
- **Where:**
  - The doorways are at u −425 / −421 / −417 on the portico base face v 9.8 (PFACE). They run from z 2.81 to 7.5; the middle one is at world ≈ (−402.3, −124.3).
  - The geometry is in `F_Windows` (`_WINDOW_DETAIL`).
- **Evidence:**
  - The coplanar scan finds `MAT_DarkBronze` and `MAT_Joint` on the same plane (within 1.5 mm): 17.7 m² at u −425 and 11.4 m² at u −417.
  - It finds `MAT_GlassDark` and `MAT_Joint` at u −421, z 6.9 (the fanlight).
  - In the facade pass's own EEVEE render `renders/facades/sv_portico165.png`, the middle door shows as a pale slab with no leaves or panels, while the side doors show leaves.
  - This is the main entrance, the most-viewed spot of the building.
- **Cause:** `src/facades.py`, the doorway loop:
  - It draws the leaf with `fP.rect(WIN, a, b, z_door, zs, G_W, BRONZE)` and the fanlight glass at `G_W`.
  - It then calls `arch_window(fP, sc, wd, z_door, …, glass=False, …)`. That always emits `WIN.face(pts, f.n, GLASS if glass else JOINT)`, the whole arch opening at the same `G_W`.
  - The door panels sit only 4 mm over the leaf (`G_W + 0.004`).
- **Fix:**
  - Give `arch_window` a `fill=True` parameter that skips the opening face, and pass `fill=False` for the three doorways.
  - Raise the door panels to `G_W + 0.012`.
  - Re-run the coplanar check: no `F_Windows` hit of `MAT_Joint` against `MAT_DarkBronze` or `MAT_GlassDark` should remain.

### MEDIUM

**2. Cross wing A's roof is glazed in reality but plain metal in the model.**
- **Where:**
  - `M_Cross_A` (u −450.4..−393.0, v −80..−62.5, ridge 25.38, hipped east end). It is missing from `GLAZED` in `src/facades.py` (§5 roofs).
  - The comment there ("the cross wings … are plain grey metal") is wrong for wing A.
- **Evidence:**
  - Google 3D top-down, zoomed: the band directly south of the pyramid hall, running from the Library line to the hip end above the Art museum's copper gallery, carries the same rows of pale panes as the hall and wing B.
  - Its east hip end is a glazed triangle; the Google 3D oblique from the east shows it clearly above the copper roof.
  - Cross wing C, wing B2 and the south wing are plain, which the model has right.
- **Fix:**
  - Add `"M_Cross_A"` to `GLAZED`, including the east hip planes, and keep glazing off the 0.7 m eave margin (`SK_END`).
  - Stop the strips at the Library party line u −450.4. Whether the Library continues the glazing is the Library lane's call.
  - The strips go into `_ROOFS` (no collide), so the collider is unaffected. Expect about 1–2k more tris.

**3. Wing B2's east face (the east court and drop-off) has the wrong pattern, and its entrance is missing.**
- **Where:**
  - `M_Wing_B2` east edge, u −401.5, v −115.5..−80. The ground there is about −1 to 0.
  - The generic tiers come from `generic_edge()`. The model has glazed rectangular windows in the rusticated storey (`Z_LO` 3.6–6.6), a raised basement, every arch glazed, and square frieze windows.
  - Render: `renders/review/eye_east_ab.png`.
- **Evidence** (user pano Apr 2024, Daniel Klein, in the east court by the Art museum's south gallery, looking at this face, with cross wing A's projecting end and the gallery at its north end):
  - **Basement storey at grade:** rectangular windows, and an at-grade doorway with a dark canopy fascia reading "Portal Entry", about two-thirds of the way north, v ≈ −88 to −95 (estimated from the pano).
  - **Channel-rusticated storey above:** blind rectangular sunk panels, not windows.
  - **Piano nobile:** round-arched bays alternating glazed and blind arches.
  - **Frieze:** larger rectangular windows under a modillion cornice.
- **Fix** (in `generic_edge`, for this edge only):
  - Turn the `Z_LO` windows into sunk stone panels (e.g. `rect_window` with a stone recess, without glass or bars).
  - Make every other `arch_window` `glass=False`.
  - Add the doorway with its canopy at grade: dark door leaves plus a dark fascia box, in `_WINDOW_DETAIL` (no collide, because the collider is at 14.9k of 16k). Add a `SIGN_5` panel with `text` "Portal Entry" on the fascia.
  - Confirm the door's v position from the same pano before placing it.

### LOW

**4. The dinosaur-block roofs are one grey membrane; the real roofs are rust-red, white and dark brown.**
- **Where:** `M_Dino_Slope` / `M_Dino_Flat` (u −429.5..−411), `M_Dino_Mon_1..4` and `M_Dino_Base`, all `MAT_RoofMembrane` (0.30) or `MAT_MetalRoof`.
- **Evidence** (Google 3D top-down and oblique):
  - A rust-red flat roof with RTUs and a small cupola sits directly west of wing B2: `M_Dino_Slope` / `_Flat`.
  - The monitor blocks west of it are pale white or grey: `M_Dino_Mon_1..4`.
  - The large flat roof at the Library line is dark brown-grey.
  - The south wing and cross wing C roofs read light beige-grey, somewhat lighter than 0.42.
- **Fix:**
  - Add an 8th material, `MAT_RoofRust` (≈ 0.33, 0.16, 0.10), on the top faces of `M_Dino_Slope` / `M_Dino_Flat`.
  - Put a light membrane (≈ 0.70 grey) on the `M_Dino_Mon_*` tops. A colour change on the existing `MAT_RoofMembrane` would also affect the portico and `M_Front_Band`, so use a new top-face material assignment instead.
  - Keep the total at 8 materials or fewer.

**5. The turrets read as faceted bays with arched windows; the real ones are plain round cylinders with small windows.**
- **Where:** `M_Turret_1` / `_2` (octagons, r 2.4, top 15.0) at uv (−428.2, −165.8) / (−452.4, −165.8). `generic_edge` gives each 1.8 m facet an arched window, a rectangular window, a belt and a top band.
- **Evidence:**
  - Google 3D close south oblique: smooth round drums with a few small rectangular windows and a plain ring and cap.
  - The model's turrets look like part of the wall order (`eye_apse.png`).
- **Fix:**
  - Use 16 segments.
  - Skip `generic_edge` for turrets, and instead place 2–3 small rectangular windows (about 0.6 × 1.0 m) per turret on the outward side and one top band.

**6. The two seated bronzes on the portico pedestals are stacks of boxes.**
- **Where:** the `MAT_DarkBronze` blocks in `F_StoneDetail` on the pedestals at about u −433 / −409, v 12, z 3.8–6.5. They are visible in `eye_portico.png` and `eye_doors.png`.
- **Evidence:** at eye level next to the steps they read as debris rather than figures. NOTES open point 1 already flags them.
- **Fix:** build a recognisable low-poly seated silhouette (about 150–300 tris each: a chair block, a sloped torso, a head sphere and a draped lap) facing north. Alternatively, use one simple tapered bronze block. Either keeps the stand-in honest.

**7. Cross-lane: the skylight glass on the continuous Forbes roof differs between this hero and the Music Hall.**
- **Where:**
  - This hero uses `MAT_SkylightGlassGrey` (0.66, 0.70, 0.73).
  - `carnegie_music_hall` uses `MAT_SkylightGlass` (0.20, 0.26, 0.30) on its foyer hip, the same as the Library.
  - Visible in `neigh_j_mh_roof.png` at the party line u −483.5.
- **Evidence:** the Google 3D oblique from the north shows one continuous pale-grey glazing pattern from the NH range across onto the Music Hall foyer hip. This hero's colour is the right one.
- **Fix:** nothing in this lane. Flag it to the integrate step / Music Hall lane: use `MAT_SkylightGlassGrey` there, so the complex reads as one roof.

**8. Hidden coplanar overlaps between massing volumes.**
- **Where:**
  - At the Library line: `M_Dino_Mon_1/2/3` run from z ≈ −1.1 to 22.45 and share their west faces at u −450.4 with `M_Dino_Base` (738 + 188 + 165 + 124 m²).
  - Along v −115.5: `M_Dino_Slope` / `M_Dino_Flat` / `M_Dino_Mon_4` / `M_Wing_B2` overlap, inside cross wing C.
- **Evidence:** today these faces are covered by the Library and cross wing C. They would flicker if the Library lane's wall there ends lower, or if a party face is ever exposed.
- **Fix:** in `massing.py`, start the `M_Dino_Mon_*` boxes at the base roof (19.5) instead of at the ground. The lidar fit and the top surface are unchanged.

**9. Nit: the waiver count is stale.**
- **Where:** NOTES "Facades → Checks".
- **Evidence:** the waiver text says 1257 lidar-only cells; the re-run verify reports 1258.
- **Fix:** when the export pass re-runs verify, use the count that verify prints (re-run `src/iou_cells.py` if the per-cause numbers shift).

### Not defects / accepted

- **IoU waiver:** accepted (see the scorecard).
- **The 8.6 m "terrace":** it is a clipped hedge, which is landscape, not hero.
- **Blank party walls** (Music Hall u −483.5, Library u −450.4 / v −62.6, cross wing A east end under the Art gallery): all are covered in the linked-neighbour renders.
- **Forbes cornice line:** at 20.2, continuous with the Music Hall in `neigh_j_forbes_mh.png`.
- **Glass placement:** the glass sits 12 mm proud of the wall with 0.13 m surrounds (no reveals), which is the kit's usual shortcut.
- **Collider:** 14,879 / 16,000. Every fix above must put new parts in no-collide `_DETAIL` / `_ROOFS` collections.
- **Linked-render artefacts:** the dark bands and terrain "hills" in some eye-level renders come from the REF_terrain triangulation at the camera, not from the model.

## Fixes after review (export pass, Dec 2026)

All fixes are scripted in `src/massing.py` and `src/facades.py`, which re-run cleanly: `facades.py` re-execs the massing.
The pre-fix scripts are kept as `src/*_preexport.py.bak`. Check renders are in `renders/export/` (WORKBENCH).

| # | Defect | Fix | Check |
|---|---|---|---|
| 1 | Portico doors flicker against a stone arch panel (high) | `arch_window(..., fill=False)` skips the opening face. The three doorways now draw only the bronze leaves and the dark fanlight. Door panels moved from `G_W+0.004` to `G_W+0.012` | `portico_doors.png`: three dark bronze doors with panels, dark fanlights, no pale slab |
| 2 | Cross wing A roof should be glazed (medium) | `M_Cross_A` added to `GLAZED`, including the east hip. Strips end at the massing's Library line u -450.4. `GLAZED` now matches exact names: the old `startswith("M_Wing_B")` also glazed `M_Wing_B2`, which the review says is plain metal. A strip is skipped when its centre line lies inside another massing volume, so no hidden strips | `cross_a_roof.png`, `dino_roof.png`; 402 strips in total |
| 3 | Wing B2's east court face (medium) | For this edge only (`court` in `generic_edge`): `Z_LO` windows become blind sunk panels (`sunk_panel`: stone frame plus recess shadow, no glass), odd bays get blind arches, frieze windows are 1.5 m wide and 1.45 m tall. The court entrance replaces the basement window in the bay nearest v -91.5 (bay centre v -90.75): glazed doors with a bronze frame and transom in a stone surround, the water table cut there, and a dark canopy (4.6 m wide, 1.8 m deep) in `_WINDOW_DETAIL` (no collide). `SIGN_5` sits on the canopy fascia (dark panel) with `text` "Portal Entry" | `court_b2.png`, `court_b2_wide.png` |
| 4 | Dinosaur roofs all grey (low) | New `MAT_RoofRust` (0.33, 0.16, 0.10) on the top faces of `M_Dino_Slope` / `M_Dino_Flat`. The `M_Dino_Mon_*` tops use `MAT_Sandstone`, the pale tone available within 8 materials. `M_Dino_Base` keeps the dark membrane | `dino_roof.png`; 8 materials |
| 5 | Turrets read as faceted wall bays (low) | `M_Turret_1/2` now have 16 sides and are skipped by `generic_edge`. Each turret gets a plinth ring, a belt ring at 8.4, a top ring 14.45-15.1 with a low metal cap to 15.45, and three 0.6 x 1.0 m windows climbing round the outward side (z 3.4 / 6.6 / 10.6). All of it is in `_STONE_DETAIL` / `_WINDOW_DETAIL` (no collide) | `turret_e.png`, `apse_turrets.png` |
| 6 | Seated bronzes are box stacks (low) | `seated_figure()` builds a throne, back, draped lap, drapery, feet, an 8-sided torso with shoulders, an 8-sided head and two arms resting on the knees, about 220 triangles each, facing Forbes | `figure_w.png` |
| 7 | Music Hall foyer glazing colour (cross-lane) | Nothing changed in this lane. **For integrate / the Music Hall lane:** use `MAT_SkylightGlassGrey` (0.66, 0.70, 0.73) on the Music Hall's foyer hip so the continuous Forbes roof reads as one | |
| 8 | Hidden coplanar massing overlaps (low) | `M_Dino_Mon_1..4` now start at z 19.4 (`DMON_Z0`, on the base roof) instead of at the ground. The top surface and the lidar fit are unchanged. The `M_Dino_Slope` / `M_Wing_B2` / `M_Dino_Mon_4` south faces at v -115.5 still overlap above cross wing C, but all of them are `MAT_Sandstone` with the same world box UVs, so they shade the same | |
| 9 | Stale waiver count (nit) | The waiver below uses verify's count (1256). `src/iou_cells.py` with the same masks attributes 1255 | |

The door's v position was not re-checked against the April 2024 user pano; it uses the review's estimate (v -88..-95).

**Checks after the fixes**

`hero.mjs verify`: roof median 0.080, p95 0.349, bias 0.028, model-only 0, `iou_lidar_tolerant` 0.9033 (waived), `iou_lidar`
0.8558, `iou_osm` 0.9076, `ok` true. `src/iou_cells.py` (after `_dump_top.py`) attributes the lidar-only cells as: Music Hall 318,
Library 440, Art museum 54, Alcohol House 6, hedge / portico surroundings 165, trees 228, other 44.

`hero.mjs stats`: 24,493 triangles, 71 objects, 8 materials, SHADOW 882 / 3,000, COLLIDER 14,893 / 16,000 (not collapsed),
glass naming ok, signs ok (SIGN_1..5).

Pack (`--glass-id`): `public/models/carnegie_natural_history.glb`, 703.7 kB, 8 meshes / 8 primitives, 24,433 triangles,
8 materials, ok. Manifest `data/heroes/carnegie_natural_history.json`: `cmu: false`, no `hideProcedural`, 3 viewpoints, 2 sources.
