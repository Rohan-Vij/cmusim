# 5126 Beeler St: independent fidelity review

Reviewer pass 3, 2026-12-06. I did not build this model, and I changed nothing in it. The .blend was never saved: every
probe and render ran from scripts in Blender `-b` with no `save_mainfile`. Scripts:
- `renders/review/audit.py` (object audit, massing closure, buried-glass check, coplanar scan, lidar-only
  classification; adapted from the Henderson House review). Output in `renders/review/audit.txt` and
  `renders/review/lidar_only.json`.
- `renders/review/multi.py` (renders).

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `beeler_5126`). This is a private
house (`cmu:false`): no names are recorded here.

Frame: grid G from NOTES.md, with origin (665.52, -89.78) and rotation +35.2°. +u = NE along Beeler St, +v = NW toward
the street, `h = Z - 19.60`. Model: `BEELER_5126` in `blender/beeler_5126.blend` (26 mesh objects, 2,643 tris,
7 materials, `SIGN_1`), built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify beeler_5126` and `hero.mjs stats beeler_5126`, re-run. Both match the facade pass.
- Raw lidar (`ref.json` points, 34,878) profiled in grid G:
  - the ridge band (v -2.2 to -1.4) along u;
  - eave edges at 0.1 m steps in v (SW of, on and NE of the dormer);
  - the rake edges at 0.1 m steps in u;
  - the porch roof and the rear yard on a 0.5 m grid;
  - wall-return u histograms (h 1.5 to 5.6 m) for the front and rear halves;
  - every return at the rear stoop.
- WORKBENCH renders in `renders/review/` (REF hidden except the terrain):
  - `top`;
  - 8 obliques `obl000` to `obl315` (30 m out, 46 m up; the number is the world heading the camera looks toward);
  - eye level: `front` (the facade pass's Street View spot across Beeler), `front_ne`, `front_sw`, `porch`,
    `porch_close`, `ne_side`, `sw_side`, `rear`, `rear_ne`.
- Google Street View, Nov 2024. Viewed only: nothing was saved or traced.
  - Square-on from across Beeler (heading 145): front, porch, piers, door, steps, "5126" on the right pier, dormer,
    chimney.
  - From 5132 Beeler (heading 205): the NE gable and chimney.
  - From 5120 Beeler (heading 105): the SW gable, porch roof hip and dormer.
- Google Maps satellite / 3D. Viewed only.
  - Top-down: the dormer on the front slope, the porch roof, no rear wing.
  - Tilted view from the S: rear slope, the SW gable end as a vertical brick face, plain rear wall, no rear extension.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | **Walls:** wall-return histograms put the walls at u -3.45 (32 returns) and +3.85 (12 in the front half). **Eaves:** the front eave ends at v 3.05–3.1; returns stop at 3.0–3.1 on both sides of the dormer (model 3.05). **Rakes:** -3.95 to -4.0 and +4.35 to +4.4 (model -3.95 / 4.40). **Ridge:** 8.98–9.15 m along its whole length (model 9.06). **Roof planes:** the facade pass's ray check gives median \|r\| 0.048 m over 1,906 roof returns. The OSM rectangle (6.3 × 12.5 m, ±u 3.15) is 1 m narrower than the lidar walls; the model follows the lidar, which is correct. |
| Massing | 5 | **Roof:** the side gable is right, against the brief's "hipped". The lidar ridge stays at 9.0–9.15 m out to both rakes (a hip would fall to the eave height, 6.1 m, within ~3 m of each end); Street View shows white gable rakes with an attic window at both ends; the Google tilted view shows the SW gable as a vertical brick face. **Porch:** the full-width porch (roof edge v 5.95; lidar returns end inside v 5.5–6.0) is modelled. The OSM rectangle does include it (v up to 6.3). **Rear:** no rear extension. There are no returns 0.5–9 m above grade behind the rear eave except the tree (u < -2), the stoop hood and the 1.6–1.8 m fence line at u 4–4.5. The Google tilted view agrees. The red one-storey NE projection is on the lidar and in Street View. |
| NW (front) elevation | 5 | Matches the Street View frame at heading 145 to within about 0.2 m at the wall plane. **Porch front:** three brick piers, the middle one just left of the door. Measured in Street View: middle pier u -0.6 to -1.2 (model -0.48 to -1.08); door centre about -1.7, 0.8 m wide (model -1.61, 0.86); twin window centre about 1.1, 1.9 m (model 1.25, 1.9). **Steps:** concrete, between the middle and right piers, with the black pipe rail on the right. **Upper floor:** two upper windows over the bays with white casings and a white frieze under the boxed eave. **Dormer:** centred, two windows in a light face under a white gable. **Chimney:** off the NE end of the front slope. Street View puts it at about u 3.6, the same as the lidar cap returns (u 3.6–3.95, 9.6–9.79 m). |
| NE / SW gables | 3 | Right where they can be seen: white rake boards with boxed cornice returns, attic windows under each peak, the NE second-floor window near the front, a light foundation band and the red NE projection. Elsewhere the openings are typical guesses: the ground floors are hidden by 5124 and 5130 (1.1–1.6 m gaps), and the rear half of the NE wall is half-hidden (defect 4). |
| SE (rear) elevation | 3 | Not seen in any imagery (a tree covers it). The back door at the lidar stoop is evidence-based. Its hood is too short (defect 3). The window layout is typical for the type. |
| Roofs | 5 | Side gable, gabled front dormer, chimney with a cap and flue tiles (top 29.40 vs the 9.79 m flue return = Z 29.39), low hipped porch roof (lidar plane fit, hips on both short sides), shed roof on the NE projection, gutters and ridge cap. Dark grey shingle like the photos. |
| Ground contact | 5 | The BURIED list is empty: no glass face is below grade, the basement windows included. Every skin and the massing are buried 0.13–0.67 m. The front door sits on the porch floor (20.45). The steps rise from 19.925 to the porch floor in 4 risers of 0.175 m. The rear stoop treads are 19.83 / 20.05 / 20.27, and all porch and stoop solids reach below grade. |
| Model quality (web) | 4 | 2,643 / 60k tris and 7 materials, so 7 packed meshes (budget 8). Glass is `MAT_GlassDark`, double-sided, and every opaque material is back-face culled. SHADOW is 124 / 3,000 tris and COLLIDER 1,780 / 16,000. All 8 massing volumes are closed (0 non-manifold edges, positive volume), there are no degenerate faces, and every detail object has `cm_collide = 0`. Two small coplanar pairs are visible at eye level or from above (defects 1, 2). |
| Signs | 4 | `SIGN_1` has `text` "5126". It is a 0.38 × 0.20 m box panel (10 tris, `cm_collide = 0`) on the SW (right-hand) pier's front face, centred 0.83 m above the porch floor, where Street View shows the numerals. No style entry yet (light default text). |

## Lidar metrics

`hero.mjs verify beeler_5126` (re-run 2026-12-06; identical to the massing and facade passes):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.219 m | ≤ 0.15 ✘ (explained below) |
| roof_residual_p95_abs | 0.369 m | ≤ 1.0 ✔ |
| roof_bias_median | -0.219 m | |
| iou_lidar (raw) | 0.4122 | |
| iou_lidar_tolerant | **0.5267** | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.7248 | |
| cells lidar-only > 1 m | 124 | see below |
| cells model-only > 1 m | 0 | 0 ✔ |
| model_max_z / dsm_max | 29.40 / 29.03 | flue tiles over the cell max; the raw 9.79 m flue return is Z 29.39 |

**Roof median 0.219 is the DSM max-of-cell bias.** Only 11 cells are compared, and all of them are on the ridge. On a
0.61–0.63 pitch the cell maximum sits 0.2–0.4 m above the plane at the cell centre. The raw-point check in NOTES.md
(median \|r\| 0.048 m, p95 0.14 m over 1,906 roof returns) and my own ridge profile (9.0–9.15 m against the model's
9.06) both put the roof on the points. Do not lift it.

My classification of the 124 lidar-only cells (`renders/review/lidar_only.json`): all are in the 6 m ring and none is
inside the OSM outline.

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 64 | tree crowns: the big tree over the SW rear corner (9.6–12.5 m from v -6 rearward at u < -2) and the rear yards |
| inside neighbour OSM outlines | 46 | 27 on 5124 (way/544174211), 19 on 5130 (way/544174210) |
| solid > 4 m | 7 | 5124's roof edge outside its OSM outline (u -6.0 to -5.4: 3 cells); 5130's roof edge and rear (u 6.2–6.5: 3 cells); 1 crown top at u -1.9, v -8.7 (9.71 m, beside the 9.6–10.3 m crown cells) |
| low (< 4 m) | 6 | the porch roofs of 5130 (u 6.2–6.8, v 2.7–4.9, 2.6–3.4 m) and 5124 (u -8.1 / -5.9, v 6.4–6.7), plus 1 single return between the houses on the SW |
| DSM only | 1 | interpolation |

None of these cells is 5126 structure. **The waiver reason in NOTES.md is fair.** The neighbour/tree split differs from
mine because the facade pass assigned cells by eye, not by OSM outline; the total of 124 and the conclusion are the
same. Suggested reason: "124 lidar-only cells, none 5126 structure: 64 tree crowns (the tree over the SW rear corner,
rear yards), 46 inside the neighbouring houses 5124 / 5130 (1.1–1.6 m away) plus 6 of their roof edges outside OSM and
5 of their porch roofs, 3 crown/shrub/DSM-only cells; 0 model-only cells".

## Prioritized defects

No HIGH or MEDIUM defects. Nothing is buried, floating, mis-scaled or missing at the massing level, the roof type and
porch are confirmed, and every budget passes.

### LOW

**1. Brick reveal face coplanar with the porch floor at the front door threshold.**
- **Where:** `F_Front_skin` (`BEELER_5126_FACADE_NW`) has a `MAT_BrickRed` +Z face at Z 20.45 in the door opening
  (u -2.04 to -1.18, v 2.46–2.55). It lies on the `MAT_Concrete` top of `M_Porch_Floor` (Z 20.45). World centre
  about (662.77, -88.67, 20.45).
- **Effect:** a 0.86 × 0.10 m brick/concrete flicker strip at the main entrance. It is visible from the porch and the
  steps, where players walk.
- **Fix:** in `facades.py`, either:
  - add a `MAT_Concrete` or `MAT_TrimWhite` threshold box in the door opening with its top at 20.46 (5–10 mm over the
    floor); or
  - drop the skin's door-opening bottom face, since the floor already closes it.

**2. Upper-window sill tops coplanar with the skin's sill reveals (17 windows).**
- **Where:** `F_Front_detail` (3), `F_Rear_detail` (5), `F_Gable_SW_detail` (5) and `F_Gable_NE_detail` (4). The
  `MAT_Concrete` sill top at Z 23.75 sits on the `MAT_BrickRed` opening-bottom face of the matching `*_skin` at the
  same height (normal +Z).
- **Effect:** visible as flicker only from above (obliques, second-storey views of neighbours). The audit's overlap
  sizes are inflated by its world-axis boxes on the 35° grid; the real overlap is the 0.10 m reveal × the window width.
- **Fix:** start the upper sill box at `sill + 0.005`, or stop it at the skin face (no overlap with the reveal). The
  ground-floor and attic sills are already clear.

**3. The rear door hood is ~0.3 m too shallow for the lidar.**
- **Where:** the `MAT_RoofShingle` shed hood in `F_Porch` (u -1.85 to -0.45, v -6.13 to -7.18, Z 23.30 → 23.05) and
  its brackets in `F_Porch_detail`.
- **Evidence:** returns at u -0.6 to -0.7, v -7.39 / -7.49, Z 22.95 / 23.01, together with 23.27 at v -6.89 and
  23.45 at v -6.65. This is a hood running out to about v -7.5 (1.45 m from the wall) and falling from about 23.5 at
  the wall to 22.95. Four returns at Z 21.3–22.2 (v -7.1 to -7.4, u -0.6 to -1.7) are 1.5–2.4 m over the stoop:
  hood posts or a rail.
- **Fix:** extend the hood to `V0 - 1.45`, with `hz_in` about 23.45 and `hz_out` about 22.95. Optionally replace the
  two wall brackets with two 0.1 m white posts at the outer corners down to the top tread. Low, because the rear is
  never seen from the street.

**4. The NE and SW side-wall openings are mostly assumed.**
- **Where:** `F_Gable_NE_skin` / `_detail` and `F_Gable_SW_skin` / `_detail`.
- **Evidence:**
  - Street View from 5132 shows the NE second-floor window near the front and an attic window. Further back on the NE
    wall, one more second-floor opening may sit about 2/3 of the way to the rear. It is under 5130's porch roof line
    and can't be resolved; the model has one there.
  - The ground floors on both sides and the SW second floor are hidden by the neighbours.
  - Nothing contradicts the model.
- **Fix:** none required. State it in the manifest `note` ("side and rear window layouts typical for the type").

**5. Same-material coplanar faces (nit).**
- **Where:**
  - `F_Porch` pier / knee-wall front faces against the `M_Porch_Floor` front face (`MAT_BrickRed`, v 5.75);
  - `F_Roof_detail` ridge-cap end (`MAT_RoofShingle`) against the `M_Roof` NE rake-end face (`MAT_TrimWhite`) at
    u 4.40, 0.10 × 0.32 m;
  - `F_Rear_detail` / `F_Roof_detail` downspout pieces at the NE rear corner (u 3.75, v -6.19).
- **Fix:** optional. Set the knee walls and piers 5 mm proud of v 5.75, and stop the ridge cap 5 mm short of the rake
  ends.

**6. Site items (landscape and integration, not this hero):**
- the big shrub in front of the porch (u 1.3–2.1, v 6.0–6.6, 1.75–1.8 m) and the bush below the porch;
- the 1.6–1.8 m fence along the NE lot line behind the house (u 4.0–4.5, v -7 to -13);
- the tree over the SW rear corner (crown 9.6–12.5 m, from v -6 rearward at u -3.5 to -2), whose crown reaches the
  SW rear eave. Run `tree_hero_clash.py --hero beeler_5126` at integration. This is a real tree: shrink `r` if it runs
  into the wall rather than removing it.

## Notes for the export lane

- **Verify gate:** run `hero.mjs verify beeler_5126 --accept-iou "<reason>"` with the reason above, or the NOTES.md
  one. The roof-median target miss (0.219) is the ridge-cell DSM bias; leave the roof where it is.
- **Fix order:** 1 and 2 in `facades.py` (minutes), then 3 if time allows. None of them touches the massing, so the
  shadow proxy is unchanged. Then re-run, in order:
  1. `facades.py` (it re-execs the massing);
  2. `verify --accept-iou …`, `stats`, `export`, `pack`;
  3. `renders/review/audit.py`. BURIED must stay empty, and the COPLANAR list must no longer have the
     `F_Front_skin` / `M_Porch_Floor` 20.45 line or the 23.75 sill lines.
- **Budgets** have plenty of room: 2.6k / 60k tris, 7 / 8 meshes, collider 1.8k / 16k.
- **Manifest:** name "5126 Beeler St", `cmu:false`, no owner or resident names anywhere. `sources`: USGS 3DEP lidar
  (Google imagery is reference only and is not listed as a source).
- **Integrate:** the house sits on the newly widened east edge (x ~660–672, inside x +720). Check that the eye-level
  viewpoint and the collision-walk spot are inside the terrain pad. Another model-buildings run integrates into the
  same files, so re-run `build_buildings.py` right before committing.

## Fixes after review (export pass, 2026-12-06)

All in `src/facades.py` (re-runnable; it re-execs the massing, so `M_*` and the shadow proxy are unchanged). The
pre-export script is kept as `src/facades_preexport.py.bak`.

1. **Front door threshold (defect 1): fixed.** `door()` now adds a concrete threshold (`MAT_Concrete`, in the
   collidable skin mesh) 1 cm over the floor, from the glass plane to 4 cm proud of the casing, 2 cm wider than the
   opening. The door hole no longer has a bottom reveal face (`skin()` takes a 5th hole flag), so the brick face at
   Z 20.45 on the porch floor top is gone. The same applies to the rear door over the stoop.
2. **Upper sills (defect 2): fixed.** Every sill box top is now `za + 0.01`, 1 cm over the opening's reveal.
3. **Rear door hood (defect 3): fixed per lidar.** The hood now runs out to `V0 - 1.45` and falls from Z 23.45 at the
   wall to 22.95. The two wall brackets are replaced by two 0.1 m white posts at the outer corners, standing on the
   bottom stoop step (the 1.5-2.4 m returns over the stoop).
4. **Side and rear windows (defect 4):** no change. The manifest `note` says the layouts are typical for the type.
5. **Coplanar nits (defect 5):** pier fronts are 1 cm proud of the porch base front (the house number panel moves
   with them), the NE pier is 1 cm past the porch base's NE end, and the ridge cap stops 1 cm short of both rakes.
   The NE rear downspout/roof-trim touch (white on white, 0.1 x 0.09 m) is left as is.
6. **Site items (defect 6):** for integration (`tree_hero_clash.py --hero beeler_5126`) and landscaping.

UVs: `box_uvs()` box-projects every mesh at 1 unit = 1 m (26 meshes).

**Audit after the fixes** (`renders/review/audit_after_fix.txt`): all 8 massing volumes closed, nothing buried. The
COPLANAR list no longer has the `F_Front_skin` / `M_Porch_Floor` 20.45 line, the 23.75 sill lines or the pier /
porch-base lines. Left: the two `M_Body` bottoms at Z 19.02 (underground), the white-on-white downspout touch, and two
pairs that are really 1 cm apart (ridge cap end at u 4.39 against the rake end at 4.40; the middle pier front at
v 5.76 against the knee-wall cap at 5.74). The audit reads them as coplanar because its plane offset `n.p` is taken in
world coordinates about 800 m from the origin, so float error in the normal is ~5 mm there.

**Verify** (`hero.mjs verify beeler_5126 --accept-iou "..."`, the reason suggested above): unchanged,
`iou_lidar_tolerant` 0.5267 (waived), `roof_residual_median_abs` 0.219, p95 0.369, model-only cells 0, `ok: true`;
targets missed: iou and roof median, both explained above.

**Stats / export / pack:** 2,655 triangles in Blender, 7 materials, `SHADOW_BEELER_5126` 124, `COLLIDER_BEELER_5126`
1,776, all ok. Packed `public/models/beeler_5126.glb`: 103.5 kB, 7 meshes / 7 primitives, 2,645 triangles,
`SIGN_1` "5126", glass id 1 primitive (50 punched triangles), `pack.json` ok. Manifest `data/heroes/beeler_5126.json`:
`cmu: false`, no `hideProcedural`, three viewpoints from the Beeler St side, lidar as the only source.
