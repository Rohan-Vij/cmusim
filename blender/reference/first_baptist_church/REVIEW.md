# First Baptist Church (`first_baptist_church`, OSM way/121051838): independent fidelity review

Reviewer pass 3, 2026-12-12. I did not build this model and changed nothing in it. The .blend was never saved: every check
ran headless (`blender -b`) from read-only scripts in `renders/review/`, and none of them calls `save_mainfile`. The renders
and the Chrome session each held a `render-lock.mjs` slot (`first_baptist_church`), and the slot was released afterwards.
Plan numbers use the NOTES.md frame (TH = 43.5°, +u NE along the nave toward Bellefield, +v NW toward Bayard St, axis v 650.4).
Model: `FIRST_BAPTIST_CHURCH` in `blender/first_baptist_church.blend` (43 mesh objects, 28,418 tris, 7 materials).

Evidence (in `renders/review/`):
- `hero.mjs verify` → `hero/verify.json` and `hero.mjs stats` → `hero/stats.json`, both re-run here.
- `audit.py` → `audit.txt` (adapted from the St Paul review):
  - per-object bounds, materials and bottom vs DEM;
  - massing manifold check (all 35 closed);
  - coplanar-face scan;
  - lidar-only cell classification (`lidar_only.json`);
  - the real collider built in memory with `kit/proxies.build_all`;
  - 11 walk profiles on the collider + `REF_terrain` to every door;
  - a 72-heading × 30-height hole probe.
- `glasscheck.py` → `glasscheck.txt` (centroid ray) and `glasscheck2.py` → `glasscheck2.txt`. The second samples every glass
  triangle and lists any front-facing opaque face within 0.12 m behind it.
- `multi.py`: WORKBENCH renders with backface culling on:
  - `top` and 8 obliques (`obl000`–`obl315`);
  - eye level: `bellefield`, `ne_landing`, `ne_portal`, `ne_corner_s`, `se_side`, `se_porch`, `se_vest`, `sw_rear`,
    `bayard_ne`, `bayard_mid`, `bayard_w`, `n_porch`, `wing_door`;
  - `spire` and a 350 m oblique (`far_e_400`);
  - `sv_bellefield`, `sv_se_corner`, `sv_bayard`: cameras placed at the Street View pano positions (converted with the
    meta.json tmerc origin) for side-by-side comparison.
- Runtime terrain (`public/data/terrain.u16d.bin`, decoded as in `src/data.ts`) sampled at every stair foot.
- Google Maps 3D (looked at only, never saved): obliques from NE, SE (two heights), NW and SW (blocked by Schenley Place),
  plus a near top-down view.
- Street View, Nov 2024 (looked at only, never saved):
  - N Bellefield Ave in front of the NE gable, wide and with a 20° zoom on the portal;
  - N Bellefield at the SE lawn (135 N Bellefield);
  - Bayard St in front of the N porch (4411 Bayard).

The WORKBENCH renders show radial light streaks on the SE wall and the ground (`obl315`, `se_porch`, `sv_se_corner`). These come from
Workbench's shadow volumes on the open detail meshes (spire, trim). The runtime uses shadow maps from `SHADOW_<SLUG>`, so they
are not a model defect.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | All verify targets are met: `iou_lidar_tolerant` 0.9709, roof residual median 0.089 and p95 0.376, bias −0.03, `cells_model_only_beyond_1m` 0. The 42 compared cells are only the wing and porch roofs (the 54° slates fail the flat filter), but the builder's `point_check.py` puts the steep roofs within −0.02 to −0.13 m of the raw points. Model max is 70.57 against a single 69.48 return: the ball and cross on a needle too thin for lidar. Stair feet agree with the runtime terrain to ≤ 0.05 m (main 15.08 vs 15.06, NW porch 15.73 vs 15.74, SE porch 15.03, vestibule 15.10, wing door 15.42). |
| Massing / silhouette | 4 | Google 3D agrees from NE, SE, NW and above. It shows the long nave with a hipped SW chancel end; the transept with its ridge below the nave's; the octagonal copper flèche at the crossing; the square stack in the S angle of the transept and chancel; copper lean-tos on both aisles; the gabled N porch; and the parish-house wing on Bayard around a dark flat core with copper-edged slate ranges. The front range has a gable end facing NE over the car court, and the W range has its gable and oriel to Bayard. Deducted because the SW annex and the low SW block (`M_AnnexSW`, `M_LowSW`) are still lidar-only: Schenley Place hides them from every public view, including Google 3D from the SW. |
| Facades | 4 | Bay counts match Street View and Google 3D: 4 nave windows a side east of the transept and 1 west of it, a traceried window in each transept gable, a 6-light NE great window with transoms under a band of small lights, polygonal porch turrets with slit lights and shields, a carved frieze of about eight canopied panels, the wing's mullioned upper windows over pointed 2-lights, the corbelled oriel, and the white shed / vestibule / SE porch sequence along the SE aisle. Deducted for the main portal head, which is round where the real one is a low four-centred Tudor arch (defect 1), the gable lancet band (defect 4), and the shed colour (defect 5). |
| Roofs & ground contact | 4 | Every object's base is at or below the DEM: massing at 13.29, facade objects 0.3–0.56 m into grade, rail posts on the treads, the lowest glass about 1 m above grade. No buried glass (`BURIED` empty). Copper ridge rolls and gutters are in place, and the slate colour matches Google 3D. Deducted because the chancel side walls rise to 34.98, about 1.5 m over the lidar eave near the hipped end (33.3–33.5), an open point the builder carried over (defect 8). |
| Entrances & street | 4 | All six modelled doors can be reached on the exported collider. The largest step on any approach is 0.196 m, and every walk ends at the door face (profiles below). The main portal has six 0.165 risers with two handrails, matching the six steps in Street View. Deducted for two things. The portal reads wrong from the sidewalk (defect 1). The runtime terrain grid ends at y = 320 (defect 7): the NE landing, the Bellefield flight and sidewalk, and the NW porch step sit on clamped edge heights, so the street approach on the main front depends on landscaping. |
| Model quality | 4 | Budgets pass: 28,418 tris, 7 materials (so ≤ 8 primitives after pack), SHADOW 482 / 3000, COLLIDER 15,342 / 16,000. Glass naming is ok, there are no degenerate faces, and all massing is closed. The windows are knifed into the massing, so there is no glass-over-wall z-fighting on the church. The remaining issues are small: about 6 m² of glass sits 2 cm proud of stone on the oriel and the turret slits (defect 2); there are only 658 tris of collider headroom (defect 3); and the spire above 52 m and the pinnacles are not in the collider (defect 6). The coplanar hits within one massing object are bounding-box false positives around the knifed panes. The cross-object hits face into the building or are same-material trim. |
| Signs | n/a | No `SIGN_` panels, which is correct: the church's name board is a free-standing sign on the SE lawn near the Bellefield corner (Street View), not on the building. It belongs to the landscape spec. |

## Lidar metrics (re-run)

- `iou_lidar_tolerant` 0.9709, `iou_lidar` 0.9068, `iou_osm` 0.8609.
  - IoU vs OSM is lower because the wing and the SW annex lie partly outside the OSM outline. The lidar supports both.
- `roof_residual_median_abs` 0.089, `roof_residual_p95_abs` 0.376, `roof_bias_median` −0.03.
- `cells_model_only_beyond_1m` 0, `cells_lidar_only_beyond_1m` 45.
- `gate_missed` / `targets_missed`: none.

The 45 lidar-only cells, all in the ring outside the walls:

| Count | Class | What it is |
|---|---|---|
| 32 | multi-return (tree) | The big tree off the NE end's south corner (Street View: a sycamore in front of the SE lawn; Google 3D top-down shows its crown over the corner). |
| 7 | "solid" > 4 m | u −233..−227, v 636..643, 4.7–8.5 m above grade, single returns. These are the same crown's edge. They are under the tree in Google 3D, not a structure. |
| 4 | under 4 m | Two are Bayard St shrubs (u −272, v 679–681). Two are hedges beside the NE porch (Street View: clipped hedges about 2.3 m high). |
| 1 | > 14 m | Crown of the same tree. |
| 1 | DSM only | |

None of them is building.

## Entrances (walk profiles on the in-memory collider + terrain, `audit.txt` WALK / WALKMAX)

| Door | Approach | Largest step | Result |
|---|---|---|---|
| Main portal (NE) | v 650.4 / 651.4 / 649.3 from the landing (15.06) | 0.165 (first riser 0.144) | Climbs to 16.05 at u −230.4 and stops at the porch face at u −230.9. ✓ |
| NW porch, Bayard door | u −237.07 from v 667.3 | 0.16 | One riser to the 16.05 landing, then the door face at v 665.8. ✓ |
| NW porch, open arch | v 662.5 from the NE | 0.20 | One step to 15.59, then the arch face at u −234.6 (dark recess, no interior). ✓ |
| SE porch | along the aisle, v 638.9 from u −243.5 | 0.196 | Six risers to the 16.05 landing at u −239.1. Walking straight in from the SE meets the parapet (1.8 m), as designed. ✓ |
| SE vestibule | v 640.4 from u −244 | 0.165 (first 0.131) | Rises to 16.05 at u −249.4 and stops at the door face at u −250.3. ✓ |
| Wing side door (inferred) | v 663.66 from u −245 | 0.17 | Two risers to 15.81, then the door. ✓ |

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The main portal is round-headed; the real one is a low four-centred (Tudor) arch.**
- **Where:**
  - `FIRST_BAPTIST_CHURCH_FACADE_NE` (the three orders and the oak doors) and `FIRST_BAPTIST_CHURCH_TRIM_DETAIL` (the order
    rings).
  - The portal is at world (−615.2, 312.8), u −230.9, v 648.95..651.85, z 16.05..20.15.
  - `src/facades.py` lines 745–757 (`PA, PZS, PZA, PTOP = 1.25, 18.75, 19.55, 20.15` and the `ORD` loop). They call
    `arch()` / `arch_poly()`, which make a two-centred arch. With a rise of 0.8 over a half-span of 1.25 that is almost a
    semicircle, although the comment says "four-centred head".
- **Evidence:**
  - Street View, Nov 2024, from N Bellefield, zoomed to 20°. The portal has a wide, flat four-centred head with sharp
    shoulders and three deep moulded orders under the projecting frieze, and dark oak doors with a hanging lantern in the
    head.
  - `ne_portal.png` and `sv_bellefield.png` show a round arch that reads Romanesque from the sidewalk. This is the main
    entrance, the one the acceptance check looks at.
- **Fix:**
  - Add a `four_centred(sc, a, zs, za, n)` helper:
    - shoulder arcs of radius about 0.35·a from each springing, turning through about 60°;
    - then two large-radius arcs meeting at the apex;
    - same point count as `arch()`, so `ring()`, `arch_fill()` and `arch_poly()` can take it through a parameter.
  - Use it for the three orders, the rings and the door outline.
  - Keep the springing at 18.75 and lower each apex to about springing + 0.55 m (orders 19.30 / 19.50 / 19.70). Keep
    `PTOP` 20.15.
  - Keep the vertex counts so the collider (which includes FACADE_NE) does not grow (see defect 3).
  - Check with `ne_portal` and `sv_bellefield`.

**2. About 6 m² of glass is laid 2 cm proud of stone on the oriel and the porch turret slits.**
- **Where:**
  - `FIRST_BAPTIST_CHURCH_WINDOW_DETAIL`:
    - the oriel windows on the W range gable, about (u −271.3..−270.2, v 676.3), z 19.9–21.7. 2.9 m² + 1.6 m² sit 0.020–0.021 m
      in front of `FACADE_NW` limestone. Cause: `rect_window(..., loose_w=0.02)` at `src/facades.py` lines 985 and 993.
    - the NE porch turret slit lights, about (u −230.5, v 645.5 / 655.3), z 18.0–19.9. 1.67 m² sits 0.02 m in front of the
      turret faces. Cause: `box(WD, f8, -0.11, 0.11, 0.0, 0.02, 18.0, 19.9, GLASS)` at line 739. The f8 frame sits at the
      turret's apothem (0.905 = 0.98·cos 22.5°), so the glass box stands on the face.
- **Evidence:** `glasscheck2.txt`, ZFIGHT_CAND rows.
  - Everything else (540 m² of glass) is knifed into the walls with nothing behind it.
  - With near 0.1 / 24-bit depth the step is 0.024 m at 200 m. These panes will shimmer from mid-distance views and the
    flèche flyovers.
- **Fix:**
  - Oriel: build the oriel faces as solid prisms (they are already `plan_prism`) and knife the panes into them, like the
    church windows. Otherwise use `loose_w` ≥ 0.10 with the frame `proj` raised to match.
  - Turret slits: cut the slit into the turret face (a 0.11 m-deep recess box in `FACADE_NE` plus glass at the recess
    back), or drop the glass box and give the slit a dark recess.
  - Re-run `glasscheck2.py`: no ZFIGHT_CAND rows.

### LOW

**3. The collider has 658 tris of headroom (15,342 / 16,000).**
- **Where:** COLLIDER_FIRST_BAPTIST_CHURCH, 39 source objects: the walk zone is 4,867 tris and the upper part 10,475.
- **Fix:**
  - Do defects 1 and 2 without adding faces to `FACADE_*`. Put new detail in `*_DETAIL` (`cm_collide = 0`).
  - Re-run `hero.mjs stats` after every fix.

**4. The NE gable's band of small lights is 7 narrow lancets; the real band is 6 lights in a wider panel.**
- **Where:** `WINDOW_DETAIL`, `src/facades.py` line 717 (`lancet(WD, fe, VC + (k - 3) * 0.58, 0.36, 37.0, 38.7 ...)`),
  u −232.75, v 648.6..652.2, z 37.0–38.7.
- **Evidence:** Street View from Bellefield. Under the gable coping there is a band of 6 rectangular-headed lights in two
  groups of 3, in a panel about as wide as the great window (about 5.5 m).
- **Fix:**
  - Use 6 lights at about 0.85 m pitch with a centre mullion pier, each about 0.5 m wide, z about 36.9–38.6.
  - Keep them inside the gable at the 36.45 string course.

**5. The white shed (`M_PorchS`, u −255.0..−251.0, v 635.4..638.7) is beige limestone; the real one is painted white.**
- **Evidence:** Street View, SE lawn: a white-painted gabled shed with a grey roof in front of the vestibule.
- **Fix:**
  - Optional: give its walls an off-white material such as `MAT_PaintWhite` (0.85, 0.85, 0.82). That makes 8 materials, still
    within the 8-primitive budget.
  - Or leave it, and note in NOTES that the colour is approximate.

**6. The spire above about 52 m and the corner pinnacles and crosses are not in the collider.**
- **Where:**
  - Hole probe (`audit.txt` HOLE):
    - 2 rays at z 53.5 through the needle (u −260.4, v 649.9);
    - 4 rays at z 34.5 / 42.1 through the NE corner pinnacles and the gable cross (u −233, v 643–657);
    - 1 at z 34.5 through a S transept pinnacle (u −256.6, v 638.9);
    - 1 at z 19.3 at the NW porch roof corner (u −234.8, v 665.8).
- **Evidence:**
  - Walking is not affected.
  - Web-swing and fly-through pass through the needle: `M_Spire` is a massing object, but the collider's upper decimation drops it.
- **Fix:** if swinging off the spire matters, keep a 6–8-sided `M_Spire` in the collider, about 14 tris. That costs almost nothing
  against the 658 tris of headroom. Otherwise accept it.

**7. (Integration / landscape) The runtime terrain grid ends at y = 320, across the church's main approach.**
- **Where:**
  - `meta.json` terrain: y0 −820, ny 1141, so the last row is y 320, and `Terrain.heightAt` clamps beyond it.
  - The church's NE landing (y 319), the Bellefield flight head (y 320.7), the Bellefield sidewalk (y 326) and the NW porch's
    Bayard step (y 320.9) are on or past that edge. The church footprint itself stops at y 317.8.
- **Evidence:**
  - The runtime heights there are the clamped edge row: 14.47 at the flight head and 13.36 at the sidewalk.
  - Today they happen to be close to the lidar. Anything further NE (the sidewalk and Bellefield itself) gets edge
    heights, not real grade.
- **Fix:** not a model change. Flag it to the integrate step and the `bellefield_fifth` landscape owner:
  - either extend the terrain grid north past Bayard St / Bellefield (y about 360);
  - or check that the landscape flight and landing from the NOTES "Landscape hand-off" land on real heights.
  - Acceptance item 4's sidewalk-to-door walk should start at about u −218, v 650.4 (inside the grid).

**8. The chancel side walls reach 34.98; the lidar eave is about 33.3–33.5 near the hipped SW end.**
- **Where:** `M_Chancel`, u −279.6..−276.3, v 645.4 / 654.9 (open point in NOTES).
- **Evidence:**
  - Raw points on the S wall line:
    - u −279.6..−277.9: median 33.48 (6 points);
    - u −277.9..−276.3: median 35.26 (8 points), which agrees with the model.
  - These are too few points to separate the hip slope from the wall top. Every public view (Street View and Google 3D SW)
    is blocked by Schenley Place and ISB.
- **Fix:** none required. If someone gets a view from the Schenley Place drive, lower the chancel wall tops to about 33.4 and
  let the hipped roof start there.

**9. The SW annex and the low SW block are unverified.**
- **Where:** `M_AnnexSW` (+ `_Roof`) and `M_LowSW`, u −288..−279.3.
- **Evidence:**
  - The lidar supports both: regular returns at 21–24.5 and 18.0.
  - No public view reaches them. Google 3D from the SW is blocked by Schenley Place, and the near-top-down view shows only a
    low roof at the chancel end.
- **Fix:** none. Keep the NOTES caveat.

## What is right (checked, no action)

- NE front: clasping corner buttresses with pinnacles, the 6-light great window with two transoms under a hood mould,
  polygonal porch turrets with slit lights and carved shields, the 8-panel frieze, six steps with two handrails, and the gable cross.
- Nave sides: 4 + 1 windows a side, buttresses at the lidar pinnacle positions, copper aisle lean-tos, and the stone cornice
  with a copper gutter.
- Bayard front:
  - the N porch: a gable with a panel, a NW door and an open NE arch;
  - the low link to the wing;
  - the front range: a NE gable end, an upper row of mullioned windows over pointed 2-lights and one rectangular window;
  - the W range: a gable with a corbelled oriel and merlons;
  - chimneys and the raised centre on the flat core.
- Flèche: an octagonal copper lantern with louvred lancets and corner pinnacles, and a crocketed needle with a ball and cross.
- Materials: beige limestone, grey-brown slate, verdigris copper, and dark leaded glass named `MAT_StainedGlass`.

## Fixes after review (export pass, 2026-12-12)

All fixes are in `src/facades.py` (re-runnable; it re-runs `massing.py` in-process and saves).

1. **Portal head (medium): fixed.** New `four_centred()` helper (same 2n + 1 points as `arch()`: a shoulder arc of
   radius 0.35 a, then a large-radius tangent arc that still rises 9 deg at the apex, solved by bisection). `ring()`,
   `arch_fill()` and `arch_poly()` take `curve=`. The three orders, their rings and the oak door outline use it, springing
   18.75, apexes 19.30 / 19.50 / 19.70, PTOP 20.15. Same vertex count, so FACADE_NE did not grow.
   Checked in `renders/fix/ne_portal.png` and `renders/fix/sv_bellefield.png`.
2. **Proud glass (medium): fixed.**
   - Oriel: the body is now its caps plus front and side faces built round the window openings
     (`holed_face`, tessellate_polygon with a hole), and the panes fill the openings in the face plane (`loose_w=0.0`).
   - Turret slits: `slit_turret()` builds each porch turret's octagon with the slit faces cut round a 0.22 x 1.9 m
     opening; the jambs, head, sill and the glass at the back of a 0.11 m recess go in WINDOW_DETAIL.
   - `renders/review/glasscheck2.py` re-run: GLASS_AREA 538.1, **no ZFIGHT_CAND rows**.
   - knife: 73 panes cut into 34 massing faces, 0 loose.
3. **Gable lancet band (low): fixed.** 6 lights in two groups of 3 (0.46 m wide, 0.8 m pitch, centre pier), z 36.9-38.6.
4. **Collider headroom (low): no change needed.** The collider's upper part is collapse-decimated to fit either way;
   the fixes added about 40 faces to FACADE_NE. COLLIDER 15,342 / 16,000 (walk zone 4,886 exact, upper 10,456).
5. **Shed colour (low): not changed.** A white material would add an 8th primitive (draw call) for a 4 x 3 m shed;
   left in MAT_Limestone and noted in the manifest note.
6. **Spire not in collider (low): accepted.** Walking is unaffected.
7. **Terrain grid ends at y 320 (low, integration): not a model fix.** Noted in the manifest note for the integrate step and
   the bellefield_fifth landscape owner. The manifest viewpoint `bellefield-front` is at y 318.6, inside the grid.
8. / 9. Chancel eave and SW annex: no action (no public view), as the review says.

After the fixes: verify iou_lidar_tolerant 0.9709, roof median 0.089, p95 0.376, 0 model-only cells, no targets missed.
Stats: 28,304 tris, 7 materials, SHADOW 478, COLLIDER 15,342. Pack: 873.8 kB, 7 meshes / 7 primitives, ok.
