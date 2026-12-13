# 415-419 South Craig Street, Sushi Fuku (`craig_417`, OSM way/172661493): independent review

Review pass 3, 2026-12-13. I did not build this model and I changed nothing in it. The .blend was never saved: every
probe and render ran in Blender `-b` from scripts with no `save_mainfile`. Scripts and output are in `renders/review/`:
- `audit.py` → `audit.txt`. It covers:
  - per-object bounds in grid G, materials, `cm_collide`, `text`, and massing closure and volume;
  - coplanar same- and opposite-facing overlaps inside the model, and against `CRAIG_413`, appended in memory;
  - `REF_terrain` along the front, the door sills, the plinths and the south landing;
  - rooftop items against the roof plane, the front profile per height, and rays along the front at both ends;
  - which of our objects lie inside the procedural Starbucks (way/1306720931) and Joseph Stern (way/172661098)
    boxes in `public/data/buildings.json`.
- `multi.py` renders in WORKBENCH with back-face culling and cavity on. REF is hidden except the terrain, and
  craig_413 is appended for context. Views:
  - aerial: `top`, `obl000`–`obl315` (0 = from the north), `air_sw`, `air_nw`;
  - street: `st_front`, `st_pano` (the Street View pano spot), `st_front_n`, `st_front_s`, `st_sushi`, `st_417`,
    `st_419`, `st_south`, `st_up`;
  - ends, rear and roof: `nw_corner`, `s_end`, `rear`, `roof`.
- `hero.mjs verify` and `hero.mjs stats` were re-run. The numbers match NOTES.md ("Verify after the facades").

Every render and the one Chrome session held a `render-lock.mjs` slot (owner `craig_417`), released afterwards.

Frame: grid G from NOTES.md, origin (-266.0, -8.75), TH 5.0°, +u east (away from S Craig St), +v north, front wall
u 1.40, h = Z - 5.44. `CRAIG_417` has 32 mesh objects, 3,840 tris, 12 materials and signs `SIGN_1`–`SIGN_3`.

Evidence. Google imagery was viewed only; nothing was saved or traced:
- Street View Sep 2026, pano `aNRG4N12…` (west kerb, the facade pass's pano), heading 85, pitch 12, fov 90, plus a
  zoom on the ground floor.
- Google Maps 3D: a top-down at 44 m; an oblique from the NW (heading 135, tilt 45); an oblique from above
  Union Grill looking south (heading 175, tilt 50). Those three settle the roof and the north wall. I did not take a
  full set of 8 obliques: the rear is buried against the Joseph Stern Building, and the lidar fixes the massing to
  3 cm.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median abs 0.026 m, p95 0.128 m, bias -0.019, 0 model-only cells, model max Z 21.49 against a DSM max of 21.39. The IoU gate miss (0.5377) is the ring of neighbours. `src/_audit.json` puts every lidar-only cell on Union Grill, the block's Starbucks part, the Stern Building or the street trees, and the model has no model-only cells. **The waiver is justified.** The front at u 1.40 (0.40 m behind 411/413), the 0.85 m cornice projection and the u 0.87 entablature ledge all match the lidar returns. |
| Massing | 4 | One closed prism with the rear jog, cornice, attic parapet, north and rear parapets, 11 units, the raised slab and the stack. All 21 solids are closed with positive volume. Against it: the stack is black, but in Google 3D it is a light grey box (defect 3). The "black slanted object" in Google 3D is the roof hatch, which is much bigger than the 2.0 × 0.55 × 0.20 m box (defect 4). |
| West front (S Craig St) | 4 | Matches the pano bay for bay: the red-framed Sushi Fuku door, the window with red letters on the stone band, the oak 417 double doors with a dark transom, the "419" oak door with glazing, the BoA sign on the fascia, the mural window, the single south door and its black railing. Above: the leaded transom band, the rusticated piers, five upper windows per floor grouped 2 + 1 + 2 (one-over-one, then 2 × 2 over 419 and the mural bay), the grey panels under the 3rd-floor windows, two mid quoin strips plus the corner quoins, and the modillioned cornice. Small misses: the Sushi Fuku window has two lights in the pano, not three. The BoA sign is oversized. The 419 side glazing has a black frame (defect 6). |
| North face (above Union Grill) | 2 | Modelled as a blank painted party wall. NOTES says Google 3D shows no openings, but the heading-175 oblique shows a row of windows on both upper floors over the rear two-thirds, a large multi-pane window and ivy (defect 1). This face is fully exposed above the one-storey Union Grill and is seen from the whole S Craig St approach from the north. |
| East / rear | 4 | Only 1.2–1.6 m of parapet shows above the Stern roofs (DSM 16.0–17.2). It is plain, with metal copings, which is correct. Nobody has seen it from the ground. |
| Roofs | 3 | The membrane plane follows the lidar to 3 cm. It has flashing, copings, louvres and fan grilles. Against it: the stack colour and the hatch size (defects 3, 4). The procedural Stern box will poke through the rear 1.5–2 m of the roof (defect 2b). |
| Entrances & street | 5 | All four public doors are present, in the right order and place, and match the pano: Sushi Fuku v -17.10..-18.00, 417 v -22.95..-24.95, 419 v -25.80..-26.80, south v -31.10..-31.95. Sills against `REF_terrain` at the door line: 4.638/4.625 (1 cm), 4.434/4.36–4.41 (2–8 cm), 4.358/4.343 (1.5 cm), 4.144/4.12 (2 cm). Every riser is ≤ 0.08 m. The doors sit 0.26 m behind the pier faces, and nothing on the approach collides except the flush thresholds. The south landing is 0–2 cm proud of the walk. |
| Ground contact | 5 | Every skin, pier and plinth runs down to Z_BASE 3.66, below every terrain cell along the front (4.03–4.63). Nothing floats, and no door is buried. |
| Model quality (web) | 4 | 3,840 / 60k tris. SHADOW 256 / 3k, COLLIDER 2,550 / 16k. 12 shared material names. Glass is `MAT_GlassDark` / `MAT_GlassLeaded`, double-sided. Detail objects are `cm_collide = 0`, there are no zero-area faces, and there are 0 coplanar overlaps against craig_413. Against it: two families of differently-coloured coplanar faces (z-fighting, defect 5). |
| Signs | 4 | `SIGN_1` "SUSHI FUKU", `SIGN_2` "BANK OF AMERICA" and `SIGN_3` "419" are all confirmed in the pano. Each is a 10-tri box with `text` and its largest face pointing west. `SIGN_2` is about 1.3× too wide and 1.7× too tall (defect 6). The red SUSHIFUKU style needs a `data/signs.json` entry at integrate (defect 8). |

## Lidar metrics (re-run)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.026 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.128 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | 0.5377 | ≥ 0.95 gate ✘ (waiver), ≥ 0.97 target ✘ |
| iou_osm | 0.716 | |
| cells_lidar_only_beyond_1m | 276 | explained (Union Grill, the Starbucks part of the block, the Stern Building, street trees) |
| cells_model_only_beyond_1m | 0 | 0 ✔ |

The worst cell is (-259, -26), where the model is 0.49 m low. That is G (5.5, -17.8): the gap between `M_RTU_11` and
the north parapet, so it is DSM smear. The other worst cells are within 0.2 m. Accepted.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The north wall above Union Grill is blank. Google 3D shows windows on both upper floors.**
- **Where:** the massing north face (`M_Main`, v -16.79), u 1.40..17.60, Z 9.90..17.80. World runs from
  (-263.14, -25.35) at the front to (-247.00, -23.94) at the rear. Only `F_N_quoins` is on it now.
- **Evidence:** Google Maps 3D, heading 175, tilt 50, from above Union Grill. Positions are measured on the
  oblique (±0.5 m in u, ±0.3 m in Z):
  - 3rd floor, Z ≈ 13.6..15.9 (the front floor-3 band): windows at u ≈ 7.2–8.3, 8.7–9.9, 13.7–14.9 and 15.4–16.8.
  - A large multi-pane window (about 4 × 3 lights, dark frame) at u ≈ 10.4–13.5, Z ≈ 13.6..17.0.
  - 2nd floor, Z ≈ 10.1..12.2: windows partly hidden by ivy at about u 8–9, 11–12 and 15–16.
  - The front third (u 1.4..~7) is blank, with ivy over the 2nd floor.
  The heading-135 oblique shows the same openings.
- **Fix (`src/facades.py`):** add a `Wall("N", (REAR_N, NORTH), (FRONT, NORTH), "N")` (outward = north). Reuse
  `hole` / `skin` / `frame` with `MAT_GlassDark`, white trim and stone sills as on the front: OFF 0.06 is enough
  here. Put it in `FACADE_N`. Keep every face ≥ 2 cm north of v -16.80, which is 413's south wall. Keep all of it
  above Z 9.85: 413's coping runs to 9.82 and its south flashing to 9.26 at v -16.77..-16.60. Re-measure the
  windows from a Street View pano on S Craig in front of 411 looking south before you build them. The ivy is
  optional: leave it out, or paint a `MAT_Ivy` patch on the 2nd-floor front third.

**2. Integration: two procedural neighbours overlap this hero and stand taller than its roof.**
- **(a) Starbucks, way/1306720931** (procedural top 18.64, front at u -0.01..-0.67). Its north edge is OSM's split,
  v -30.39 at the front to -31.26 at u 13.5. That is 1.9 m north of our `SPLIT` (-32.30). `audit.txt` lists
  F_W_skin, F_W_detail, F_W_landing, F_W_railing, M_Cornice_W, M_Parapet_W and F_Roofs vertices inside the box.
  Until a Starbucks hero replaces it, a blank box face 1.4 m proud of our front crosses the mural window at v -30.4.
  The box swallows the south door, the railing and half of the 5th window column, and its roof stands 1.1–1.3 m
  above ours along that strip. The `craig_428_starbucks` lane has started (ref.json and lidar only so far).
  **Fix (integrate / Starbucks lane):** land craig_417 with or after craig_428_starbucks. The Starbucks hero must take
  its north wall at v -32.31..-32.32: our `SPLIT` is confirmed by the pano (the rusticated pier starts at -32.29),
  and the 1–2 cm offset keeps the two models from sharing a plane. It should also continue the front parapet
  (top 18.68), the cornice (u 0.55, Z 17.14–17.82), the entablature ledge (u 0.87, Z 9.60–9.90), the leaded transom
  band and the black railing (it runs on south past the split in the pano). Do not hide way/1306720931 without
  that hero, because the corner would be left empty.
- **(b) Joseph Stern Building, way/172661098** (procedural, one flat top at 18.53, lidarHeight 15.39). Its west edge
  is u 15.53 at v -15.6, 15.58 at -22.8 and 14.2 at -41.3, so it covers our rear 1.5–2.0 m (u ~14.5..17.6) along the
  whole depth. It swallows `M_RTU_2`, `M_RTU_5`, part of `M_RTU_4` / `M_RTU_6`, the east third of `M_Stack`, both
  rear parapets and the rear copings and flashing. Its top is 0.6–1.2 m above our roof (17.3–17.5), so a 16 m long
  grey wall stands on our roof. It shows in every aerial and over Union Grill from the north. The DSM over Stern's
  roof is 16.0–17.2 (units to 18.9), so 18.53 is a high percentile, not the roof.
  **Fix (integrate step, shared file):** add `"way/172661098": {"height": 14.2, "note": "Stern roof DSM 16.0-17.2 (craig_417 review); lidar p-high caught rooftop units"}`
  to `data/overrides.json`. That gives a top of about 17.0, which is below our roof, so the overlap strip hides
  inside our volume. Or build a Stern hero later. Nothing changes in this model.

**3. `M_Stack` is black. In Google 3D the tall rooftop box is light grey.**
- **Where:** `M_Stack` (u 13.75..16.75, v -23.00..-21.60, Z 17.25..21.49, `MAT_MetalDark`) and its hood band in
  `F_Roof_detail`.
- **Evidence:** in both obliques, the only tall object near the rear-north quarter is a light grey / galvanised box,
  where the lidar has returns to h 16.05. The "dark slanted object" that NOTES (Massing) assigned to the stack is
  the front-half hatch (defect 4).
- **Fix (`src/massing.py`):** give `M_Stack` `MAT_MetalGrey` (or a lighter `MAT_MetalGalv`), and make the hood
  band `MAT_MetalGrey` too.

### LOW

**4. The roof hatch is undersized. In Google 3D it is a big dark sloped object.**
- **Where:** `F_Roof_hatch`, u 4.0..6.0, v -26.00..-25.45, 0.20 m high, `MAT_MetalDark`.
- **Evidence:**
  - The lidar no-return hole (`src/_pts.npy`, 0.5 m cells with 0–1 returns) covers u 4.0..6.5, v -25.0..-26.0. That
    is 2.5 × 1.0 m, not 2.0 × 0.55. No returns at all points to dark glass, a sloped skylight.
  - The Google top-down shows a black box about 4 × 2 m around u 3.5–7.5. On the obliques it rises with a slanted
    dark face, which reads as about 0.6–0.9 m. Google's position is about 1 m south of the lidar hole (v -26.5..-28.4
    on the top-down), within the imagery's error.
- **Fix:** take at least the lidar footprint, u 4.0..6.5, v -25.0..-26.0. Make it a sloped skylight, 0.25 m at the
  north edge rising to about 0.7 m, with `MAT_MetalDark` frames over `MAT_GlassDark` panes, or all `MAT_MetalDark`.
  Accept the small p95 rise. It is an artifact of the DSM interpolating over the no-return hole: 0.45 m only moved
  p95 from 0.19 to 0.26, far inside the 1.0 m target.

**5. Coplanar faces with different materials (z-fighting).**
- **Where:**
  - The 10 upper-window stone sills: the sill box top at `gs` (`MAT_CastStone`) and the reveal bottom
    `rect_z(..., za=gs, +1, WHITE)` at the same Z overlap by 0.16–0.19 m² each, in `F_W_skin` at Z 10.12 and 13.67.
  - The 419 side glazing and the mural window: the bulkhead top (`rect_z` at `zs`, `MAT_DoorOak` / `MAT_CastStone`)
    and the dark sill box top (`MAT_MullionDark`) overlap at Z 4.67 (0.133 m²) and 4.72 (0.108 m²). Both show from
    the sidewalk looking down.
- **Fix:** in `window()`, drop the bulkhead-top `rect_z` (the sill covers it) or start it at GW + 0.10. In the upper
  windows, start the bottom reveal at `gs + 0.005`, or skip the sill box's top face under the reveal.

**6. Front details against the pano.**
- The **Sushi Fuku window** (`SF_A..SF_B`, v -18.12..-22.15) has two lights with one centre mullion in the pano. The
  model has three (`mull=[SF_A + _sw, SF_A + 2*_sw]`). Use `mull=[(SF_A + SF_B) / 2]`.
- **`SIGN_2` "BANK OF AMERICA"** is 2.40 × 0.50 m (v -26.15..-28.55, Z 8.72..9.22). In the pano the white sign is
  about 1.9 × 0.3 m, centred near v -27.5, high on the fascia. Use v -26.55..-28.45, Z 8.95..9.25.
- The **419 side glazing** (`window(V9_D, V9_B, ..., bulk=OAK)`) has a black frame and bulkhead in the pano. Only the
  door is oak. Use `bulk=DARK` and drop the oak transom bar, or make it `MAT_MullionDark`.
- Not modelled, and acceptable: the green garland in the 419 leaded transom, and the mural decal.

**7. The south-door railing does not collide.**
- **Where:** `F_W_railing` (`cm_collide = 0`), u 0.25..1.10, v -30.95..-32.28.
- **What happens:** a player walking along the sidewalk passes through the railing. Making it collide does not block
  the door, because the enclosure is open to the south, as in the pano.
- **Fix (optional):** emit the posts and top rail as a separate collidable object, a thin box u 0.25..0.31 plus the N
  return, Z_LAND..Z_LAND + 1.0. Or leave it, if walk-through street furniture is the project norm.

**8. Hand-offs (not model defects).**
- `cmu` flag: the brief says `cmu: false`, and the ground floor is private retail. NOTES gives evidence that CMU leases
  the upper floors at 417: Campus Design and Facility Development is on the 3rd floor, and Google labels the block
  "Carnegie Mellon: Forbes/Craig Building". Follow the brief (`cmu: false`) unless the user decides otherwise.
- `data/signs.json` (integrate): `SIGN_1` red letters (about #c8202a) directly on the cream stone band. `SIGN_2` dark
  navy on white, sans. `SIGN_3` gold or white numerals on the dark transom.
- Integrate: the IoU waiver reason in NOTES stands as written. For the order with craig_428_starbucks and the Stern
  override, see defect 2.
- Landscape: the cast-iron lamp post with the "LAND OAK" banners in front of the 417/419 pier. The silver bike
  rack / rail in front of the 419 glazing. The trash can, street trees and utility poles.
- Trees: run `tree_hero_clash.py --hero craig_417`. A street tree stands in front of the Sushi Fuku bay, and its crown
  may reach the cornice (u 0.55).

## Uncertainties (not scored as defects)

- The north-wall window positions come from one Google 3D oblique, ±0.5 m. A Street View pano from in front of 411
  looking south should be used to place them.
- The hatch / skylight's height and slope. The lidar has no returns on it, and Google 3D photogrammetry of dark
  glass is unreliable.
- The tenant of the mural-window / south-door bay. It is not confirmed, and it may belong to Starbucks.
- The rear has no imagery.

## Fixes after review (export pass, 2026-12-13)

All fixes are scripted in `src/massing.py` and `src/facades.py` (backups `src/*_preexport.py.bak`); re-run
`facades.py` to rebuild. Check renders (WORKBENCH, render lock held) are in `renders/export/` (`n_pano`, `n_air`,
`hatch`, `st_419`, `st_sushi`, `st_south`, `roof`), made with `renders/export/multi.py` (a copy of the review script).

| # | Defect | Fix |
|---|---|---|
| 1 | North wall blank | New `Wall("N")` in `FACADE_N` / `TRIM_DETAIL`: painted-brick skin 0.10 m proud (v -16.69, above Z 9.88, so clear of 413's south wall v -16.80 and coping 9.82), glass 0.02 out. 3rd floor: singles at u 7.20-8.30, 8.70-9.90, 13.70-14.90, 15.40-16.80 (Z 13.65-15.90, one-over-one) and the tall 3 x 4-light window at u 10.40-13.50, Z 13.60-17.00. 2nd floor: u 8.0-9.0, 11.0-12.0, 15.0-16.0 (Z 10.10-12.15). White trim, stone sills, dark frames. The front third stays blank. Positions from the review's Google 3D oblique, checked against a Street View pano on S Craig in front of 411 looking SE (Sep 2026, reference only): two singles, the tall multi-pane window and two rear singles on the 3rd floor; a 2nd-floor window below the singles. The skin runs to the parapet top east of u 2.30 and to the cornice soffit west of it; the north coping now covers the skin; the corner quoins return 0.04 proud of the new skin. The painted mural over the front 2nd floor (Street View; the review called it ivy) is not drawn. |
| 2 | Procedural neighbours overlap | Not a model change (shared files). `hideProcedural` stays empty: way/1306720931 (Starbucks) must not be hidden until the craig_428_starbucks hero lands with its north wall at v -32.31..-32.32. Integrate step: land with/after craig_428_starbucks, and add `data/overrides.json` `"way/172661098": {"height": 14.2}` (Stern roof DSM 16.0-17.2). |
| 3 | Stack black | `M_Stack` and its hood band are `MAT_MetalGrey`. |
| 4 | Hatch undersized | `F_Roof_hatch` is the lidar no-return footprint u 4.0-6.5, v -26.0..-25.0, sloped from 0.25 m (N edge) to 0.70 m (S edge), `MAT_MetalDark`, with a `MAT_GlassDark` pane and three bars on the slope (`F_Roof_hatch_glass`, detail). Roof p95 rose 0.128 -> 0.414 (DSM interpolation over the no-return hole, as predicted), median unchanged. |
| 5 | Z-fighting | `window()` no longer emits the bulkhead top (the sill box covers it). Upper sills (front and north) emit their top face only in front of the skin (w OFF..OFF+0.07), so nothing is coplanar with the white reveal bottom. |
| 6 | Front details | Sushi Fuku window: two lights, one centre mullion. `SIGN_2` v -26.55..-28.45, Z 8.95..9.25 (1.9 x 0.3 m). 419 side glazing: dark bulkhead and dark transom bar (door stays oak). |
| 7 | Railing walk-through | Posts, top/bottom rails and the north return are a collidable `F_W_railing_frame` in `FACADE_W`; pickets stay detail. The enclosure stays open to the south. |
| 8 | Hand-offs | Manifest `cmu: false` per the brief (NOTES has the CMU-upper-floors evidence). `data/signs.json` styles, landscape items and `tree_hero_clash.py` are for the integrate step. |

Verify after the fixes (with the IoU waiver from NOTES): `roof_residual_median_abs` 0.027, `p95` 0.414,
`iou_lidar_tolerant` 0.5427, `cells_model_only_beyond_1m` 0, model max Z 21.49. Stats: 4,454 tris (packed 4,424), 12
materials, SHADOW 256, COLLIDER 2,952 (not collapsed). Pack: 167.5 kB, 8 meshes / 12 primitives, ok.
