# Forbes-Craig Apartments, 4531 Forbes Avenue (`forbes_craig_apartments`, OSM way/810153981): independent review

Review pass 3, 2026-12-13. I did not build this model and I changed nothing in it. The .blend was never saved: every
probe and render ran in Blender `-b` from scripts with no `save_mainfile`. Scripts and output are in `renders/review/`:
- `audit.py` → `audit.txt`. It covers:
  - per-object bounds in grid G, materials, `cm_collide`, `text`, and massing closure and volume;
  - coplanar same- and opposite-facing overlaps inside the model;
  - `REF_terrain` along the Forbes front, the W face, the N face and the chamfer;
  - the entrance: collider tops along the stair, rays toward the door from the sidewalk, headroom, side walls, the
    door plane; then the same through `COLLIDER_FORBES_CRAIG_APARTMENTS`, built in memory with `kit/proxies.build_all`
    (as `hero.py stats` does) and removed, including a step test (a ray 0.30 m over each tread);
  - the service door and the rear door with its stoop, undersides against the terrain on every side;
  - the glass faces per row (bay counts), materials, the `SIGN_1` faces, the top-of-model profile;
  - the neighbours in `public/data/buildings.json`, and a cross-check against the `craig_420` (Chase) and `craig_418`
    (Subway) heroes, appended in memory.
- `multi.py` renders in WORKBENCH (back-face culling, cavity, shadows). REF is hidden except the terrain. The craig_420 and
  craig_418 heroes are appended for context, and the procedural Lutheran University Center (way/121054525) is extruded
  from `buildings.json` as the sim draws it. Views:
  - aerial: `top` (cropped), `obl000`–`obl315` (0 = from the north), `air_sw`, `air_se`, `air_n`, `air_e`, `roof`;
  - street: `st_front` (the facade pass's Forbes pano spot), `st_front_far`, `st_door`, `st_portal` (into the portal at an
    angle), `st_sw` (the W pano spot), `st_w`, `st_service`, `st_se` (from SE Forbes / Craig: the E wall over Chase),
    `st_junction`, `rear` (the alley pano spot), `rear_door`.
- `verify.log` / `stats.log`: `hero.mjs verify` and `hero.mjs stats`, re-run. The numbers match NOTES.md exactly
  (`verify_facadepass.json` is the facade pass's copy).

Every render and the one Chrome session held a `render-lock.mjs` slot (owner `forbes_craig_apartments`), released afterwards.

Frame: grid G from NOTES.md (no origin offset), TH 18.7°, `u = x cos + y sin`, `v = -x sin + y cos`. S face v 40.15, N face
v 59.20, E face u -291.90, W face u -328.15; the skin is 0.12 m proud. `FORBES_CRAIG_APARTMENTS` has 31 mesh objects,
8,610 tris, 13 materials and one sign, `SIGN_1` ("4531").

Evidence. Google imagery was viewed only; nothing was saved or traced:
- Street View Sep 2026, pano `XkT5…` (Forbes, the facade pass's main pano), heading 339, fov 90 plus a zoom on floor 1.
  It shows 12 bays across the top row and the white portal under the 7th bay from the W (k = 6), with the stair, the
  handrail on the W side, and the door at the back of the recess. There are 2 through-window AC units on floor 1, two bays
  apart (k = 2 and 4), "4531" over the portal, small vents above the top-row windows, and clipped hedges along the whole
  front. There is also a USPS box, a blue "University of Pittsburgh / Forbes Craig" sign on two posts, and an emergency post.
- Google Maps 3D, Dec 2026, an oblique from the SE (heading 300, about 45 m up): the whole S face, the roof with seven
  tan mushroom-vent pairs, a light roof hatch and cable runs, the penthouse and chimney, and **the E wall above Chase,
  plain brick with no windows**.
- The Google Maps place card names the building "Forbes-Craig Honors House". Together with the University of Pittsburgh
  sign at the curb and the NOTES sources (Pitt Panther Central, Pitt EH&S, Pitt HR), this confirms **it is Pitt housing,
  not CMU: `"cmu": false`**.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median abs 0.04 m, p95 0.43 m, bias -0.04, 0 model-only cells. Model max Z 28.41 (the chimney cap) against a DSM max of 28.76 (the flue spike, not modelled). The 15 worst cells are all 0.45–0.73 m over the flat roof at 21.85, at the vent hoods and the parapet edge smear: world (-316,-53), (-305,-52), (-314,-55)… = G about (-316.6, 48.3), (-305.8, 48.0), (-315.4, 51.0), the M_Vent1 / M_Vent7 / M_Vent2 positions. The IoU gate miss (0.681) is explained cell by cell in NOTES (`src/iou_cells.py`): Chase, Subway and the Lutheran Center inside the 6 m buffer, tree crowns, the Forbes street-tree canopy, and the rear roof of the 420 S Craig block. Masked IoU is 0.8845. Following the lidar instead of the OSM ring (1.8 m S, 1–1.5 m E) is right: in pano `XkT5…` the hedge line and the facade sit on the lidar line. **The waiver is justified.** |
| Massing | 5 | One flat slab with a 0.45 m parapet ring, the NW chamfer and its 0.65 × 0.85 notch, the W stair bulkhead with a sloped roof, the N elevator penthouse with a rim, and the full-height chimney projecting 0.75 m from the N face. All 14 massing solids are closed with positive volume. This matches the Google 3D oblique piece for piece. |
| South front (Forbes Ave) | 4 | Matches pano `XkT5…`: 12 bays × 6 rows (row 1 has 10 windows, with the service door at k = 0 and the portal at k = 6), the AC units at k = 2 / 4, the top-row vents, pale coping, white portal with recessed stair and handrail W, "4531". Against it: the brick skin's returns z-fight inside the portal (defect 1). |
| West / bulkhead | 4 | Plain brick with one column of narrow stair windows at v 49.3 (6 rows plus the 7th in the bulkhead), as the W pano. Against it: the parapet coping and the 0.12 m skin ledge run across the foot of the bulkhead, which rises flush from the wall in reality (defect 4). |
| North / chamfer | 4 | 8 columns × 6 rows, the chimney between columns 6 and 7, the grey rear door under column 8 with a stoop and lamp, the downpipe, and 3 chamfer columns. Built from a 2020 pano, so columns are ±0.5–1 m (NOTES). Nothing newer contradicts it; the Google 3D N side is too blurred to recount. |
| East (party wall) | 5 | Plain brick, which the Google 3D oblique confirms above the Chase roof (the facade pass had it unverified). Below Chase's roof (z 14.17 at u -291.4) it is hidden. |
| Roofs | 3 | Membrane plane within 4 cm of the lidar, coping rings, penthouse rim, chimney cap, bulkhead coping. Against it: the seven vent hoods are 1.0 m tall `MAT_MetalGrey` boxes where Google 3D shows pairs of tan mushroom vents on low curbs, and the light roof hatch is missing (defect 3). Coping / parapet inner faces overlap (defect 2). Only seen from above, but this is a 6-storey slab next to lower roofs, so the roof is seen from the Craig St heroes' roofs and from any flight. |
| Entrances & street | 5 | The **main door** is in bay k = 6, as in pano `XkT5…`. The stair has 8 risers of 0.176 m and 0.28 m treads inside the portal, from the walk (terrain 4.02–4.05 at the portal) to a 1.24 m landing at 5.40. The first riser is 0.12–0.14 m over the walk. In the in-memory collider, rays from the sidewalk stop at the first riser at v 39.98 for dz ≤ 0.15 and at the second at dz 0.25–0.35. Each tread test (0.30 m over the tread) hits the next riser 0.28–0.38 m ahead, so every riser is climbable with STEP 0.36. The collider ceiling over the landing is 7.37–7.40, giving 1.97 m clear over 5.40 against the player HEIGHT 1.8. Rays at 1.2 m over the landing stop at the door glass / lining, v 43.13–43.14. The **service door** (k = 0) is at grade: the door panel runs from 0.30 m below the terrain, so there is no sill. The **rear door** stoop top is 5.40 against ground at 5.17–5.19, one riser of 0.21–0.23 m. Collider rays at dz 0.05 hit the stoop front at v 60.42, and at dz 0.2 they reach the door at v 59.22. No rail or lip blocks any door; the handrail is detail (`cm_collide = 0`) on the recess W wall. Stair A (NE, behind Chase) is not modelled; NOTES explains this. |
| Ground contact | 5 | Every skin starts at the face's lowest grade minus 0.30 (S 3.51, W 3.64, N 4.82, E 4.29), under the terrain everywhere (Forbes 3.85–4.60, W 3.88–4.95, N 5.10–5.29). Planters and the stair go down to 3.84, under the walk. The chimney base (4.12) is buried 1.1 m. Nothing floats; no door is buried. |
| Model quality (web) | 4 | 8,610 / 60k tris; SHADOW 260 / 3k, COLLIDER 6,400 / 16k (exact, nothing boxed). Glass is `MAT_GlassDark`, double-sided. Shared material names, detail is `cm_collide = 0`, there are no zero-area faces, and box UVs are on every mesh. Against it: coplanar different-material faces at the portal (defect 1), on the coping inner faces (defect 2) and under the service-door lintel (defect 5). |
| Signs | 4 | `SIGN_1` is a 10-tri brick-coloured panel, 2 cm proud of the skin over the portal (u -308.97..-308.33, z 8.25..8.49), largest face outward (n = -v), with `text = "4531"`. It is confirmed in the pano. The default style draws it near-white sans; the real numerals are metal (defect 6, a hand-off). |

## Lidar metrics (re-run)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.04 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.43 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | 0.681 | ≥ 0.95 gate ✘ (waiver), ≥ 0.97 target ✘ |
| iou_osm | 0.7467 | |
| cells_lidar_only_beyond_1m | 371 | explained in NOTES (neighbours, trees, the street-tree canopy, the 420 S Craig rear roof) |
| cells_model_only_beyond_1m | 0 | 0 ✔ |

The export pass needs `--accept-iou` with the NOTES reason (neighbour- and tree-masked tolerant IoU 0.8845).

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The brick skin's returns z-fight with the white portal inside the entrance opening.**
- **Where** (`audit.txt`, coplanar same-facing):
  - `F_S` (`MAT_BrickRed`): the return faces of the "open" hole at u -309.57 (`REC_A`) and u -307.73 (`REC_B`), w 0..0.12
    (v 40.03..40.15), z 3.51..7.40, 0.43 m² each. They are coplanar with the portal jambs' inner faces in `F_Entrance`
    (`MAT_CastStone`), which span w -0.05..0.27.
  - The head return, normal -z at z 7.40, u -309.57..-307.73, 0.23 m², is coplanar with the portal lintel's underside.
  - `M_Main`'s notch side faces (brick, at the same u) overlap the jambs' inner faces over w -0.05..0 (0.20 m² each).
  - World around (-306.1, -61.3) and (-304.4, -60.7).
- **What shows:** `st_door.png` / `st_portal.png` show a dark red strip and a sawtooth along both jamb edges and the head,
  the one place a visitor walks up to.
- **Fix (`src/facades.py`):**
  - In `build_skin`, emit no return faces for holes of kind `"open"`; the portal covers them. For example, `continue`
    before the three `mb.face` calls when `kind == "open"`.
  - Start the portal jambs and lintel at w 0.0 instead of -0.05 (`sbox(eb, ..., -0.05, PF, ...)` → `0.0`), so their inner
    faces no longer overlap the `M_Main` notch faces. The recess lining at `REC_A + 0.01` / `REC_B - 0.01` then meets
    them with a 1 cm step, which is fine.

### LOW

**2. The coping rings overlap the parapet and penthouse-rim inner faces in a thin strip.**
- **Where:**
  - `R_Copings` main ring: inner offset = `PARAPET_W`, z 22.29..22.41. Its inner faces are coplanar with `M_Parapet`'s
    inner faces (brick), z 22.29..22.35, all round the roof: 2.12 m² on the S side at G (-310.0, 40.6), 1.42 m² on the N
    side, 0.83 on the W, 0.68 on the chamfer.
  - The penthouse coping, inner offset = `PENT_RIM_W`, against `M_PenthouseRim`, z 27.56..27.60 (0.12–0.23 m² per side).
- **What happens:** a 4–6 cm band of white metal and brick flickers on the inside of the parapet. It shows from the roof
  and in aerial views.
- **Fix:** give the coping a small inner overhang: `coping_ring(rf, MAIN_RING, OFF + 0.04, PARAPET_W + 0.03, ...)` and
  `PENT_RIM_W + 0.03` for the penthouse. Its inner face then stands 3 cm clear of the brick, as real coping does.

**3. The roof vents are grey boxes, not the tan mushroom-vent pairs, and the roof hatch is missing.**
- **Where:** `M_Vent1..7` (`MAT_MetalGrey`, 1.0–1.9 × 0.9–1.1 m boxes, z 21.80..22.80, see `VENTS` in `massing.py`), for
  example `M_Vent3` at G (-295.5, 48.2), world around (-295.4, -49.1).
- **Evidence:** Google 3D (SE oblique): each vent site is a pair of tan / beige mushroom hoods on a low curb, and a
  light-grey square roof hatch sits roughly mid-roof. The lidar tops (22.65–22.95) fix the height; the box silhouette and
  colour are what is wrong.
- **Fix:** the minimum is to recolour `M_Vent1..7` to a tan material such as `MAT_VentTan` (0.72, 0.62, 0.45). The better
  fix is in `massing.py`: lower each `M_Vent*` to a 0.25 m curb (top 22.05) and add, in `src/facades.py`, a `ROOFS`
  detail (`cm_collide = 0`) of two 8-sided tan hoods per site, about 0.45 m in diameter, with caps at about 22.85 (the
  lidar tops are 22.65-22.95). Re-run verify afterwards; the vent cells are already the worst cells, and the hood caps
  keep them at about the same residual. Optionally add a 0.9 x 0.9 x 0.15 `MAT_MetalPanel` hatch near G (-300, 54). Seen
  only from above.

**4. The parapet coping and the skin ledge run across the foot of the stair bulkhead and the penthouse, which rise flush.**
- **Where:**
  - W wall at v 46.35..52.25, z 22.29..22.41: the main coping ring passes under `F_Bulk_window`. `F_W` stops at 22.35 at
    w 0.12, and `M_StairBulkhead` rises at w 0.
  - N wall at u -310.45..-307.05: the same under the penthouse, and the chimney cap ring.
  - `st_w.png` and `roof.png` show it.
- **What happens:** a 0.12 m brick ledge with a white coping strip across what is one continuous brick wall in the W pano
  and in Google 3D. NOTES lists this as known.
- **Fix:** carry the W skin up the bulkhead face (`F_W` z1 = the bulkhead roof line for s within v 46.35..52.25, or a
  separate skin wall `Wall("Bulk", ...)` at OFF with the 7th window cut into it, instead of the window at w 0.012).
  Do the same for the penthouse N face, and skip the main coping ring over those two spans (split `MAIN_RING`'s W and N
  edges there).

**5. The service-door lintel underside is coplanar with the brick head return.**
- **Where:** `F_S`, the head of the "door" hole at k = 0 (u -327.9..-325.4, z 6.08, normal -z, 0.26 m²): the brick
  return against the `MAT_Concrete` lintel's D face at `SD_T`. World around (-322.3, -66.8).
- **Fix:** build the lintel box without `D` and let the hole's head return show (or drop the return there). Seen only from
  below, close up.

**6. Hand-offs (not model defects; lanes cannot edit shared files).**
- `data/signs.json` (integrate): the "4531" numerals are metal on brick. The default style is #f2f2f2 sans; an entry
  `forbes_craig_apartments.SIGN_1` with `"style": {"font": "sans", "colour": "#b9bcbf", "effect": "raised"}` would read
  closer. Optional.
- Integrate: `tree_hero_clash.py --hero forbes_craig_apartments`. The Forbes street trees stand 1.5–3.5 m in front of the
  S face (crowns z 11–13 reach the wall line), and there are trees by the NW chamfer and in the rear patio.
- `craig_420` (Chase): its W faces stand 0.26 m east of our E skin (u -291.52 against -291.78), and its front block sits
  at v 36–40.5. `st_junction.png` shows a narrow slot between the buildings at the Forbes front, which reads as our brick.
  This is acceptable. Only if Chase's lane refits its W wall should it close the gap to u -291.78.
- Landscape (NOTES list, confirmed in pano `XkT5…`):
  - the clipped hedge along the whole front on both sides of the portal;
  - the blue USPS box W of the portal;
  - the emergency call post and the University of Pittsburgh "Forbes Craig" sign E of it;
  - the bike hoop near the E end;
  - the no-parking sign post.
- Manifest: `"cmu": false`, with the NOTES sources. Google's place name "Forbes-Craig Honors House" can go into the
  manifest note as an alias.

## Uncertainties (not scored as defects)

- The flanking white planters: NOTES gives 1.75 m (W) and 1.30 m (E). In pano `XkT5…` the mailbox and the sign post hide
  most of them, and the visible white parts look shorter (about 0.6–0.9 m), with the hedge filling the rest. They are
  kept as modelled.
- The N-face and chamfer column positions come from a 2020 pano (±0.5–1 m); nothing newer was legible.
- Stair A's exit (NE, behind Chase) is not seen anywhere and is not modelled.
- The 1 cm gap between the door glass (w -2.98) and the concrete lining behind it (w -2.99) is enough at street
  distances. The glass is opaque in the runtime (alpha 1), so the lining never shows through.

## Fixes after review (export pass, 2026-12-13)

All changes are scripted in `src/massing.py` / `src/facades.py` and re-run with
`blender -b blender/forbes_craig_apartments.blend --python blender/reference/forbes_craig_apartments/src/facades.py`
(it re-execs massing.py, rebuilds the facades, applies box UVs to every mesh (1 unit = 1 m), runs the lidar check and saves).
The pre-fix scripts are kept as `src/massing_prefix.py.bak` / `src/facades_prefix.py.bak`. `renders/review/audit.py` was re-run
read-only on the fixed model: output in `renders/review/audit_after_fix.txt`. Check renders (WORKBENCH, inside the render
lock) are in `renders/export/` (`st_door`, `st_portal`, `st_w`, `roof`, `air_n`, `st_service`).

1. **Medium, portal z-fight: fixed.** `build_skin` emits no return faces for `"open"` holes, and the portal jambs and lintel
   now start at w 0.0. The audit's same-facing list no longer has F_S / F_Entrance or M_Main / F_Entrance entries, and
   `st_portal.png` shows clean white jambs with no red strip.
2. **Low, coping / parapet overlap: fixed.** The main coping's inner edge is at `PARAPET_W + 0.03` and the penthouse coping's at
   `PENT_RIM_W + 0.03`, so both overhang the brick by 3 cm. The R_Copings / M_Parapet and R_Copings / M_PenthouseRim entries are gone.
3. **Low, roof vents and hatch: fixed (the better fix).** `M_Vent1..7` are now 0.25 m curbs (top 22.10, `Z_VENT_CURB`). Each
   curb carries two 8-sided `MAT_VentTan` mushroom hoods (`R_VentHoods`, collection `VENT_DETAIL`, `cm_collide = 0`): a neck,
   then a cap of radius ≤ 0.25 m topping out at 22.85, set along the curb's long axis. A 0.9 × 0.9 × 0.15 `MAT_MetalPanel`
   roof hatch sits at G (-300, 54). Verify: the roof median stays at 0.04 m and p95 goes from 0.43 to 0.45 m (verify reads the
   curb tops in the vent cells).
4. **Low, ledge and coping across the bulkhead / penthouse: fixed.** New skin walls `F_Bulk` (the W face of the stair bulkhead,
   from the parapet top 22.35 up to the roof line 24.63) and `F_Pent` (the N face of the penthouse, 22.35 to 27.60) sit at OFF,
   flush with F_W / F_N, with end returns. The 7th stair window is now cut into `F_Bulk` like the six below it (glass at G_W,
   frame, meeting rail and sill), which replaces the old `F_Bulk_window`. The main coping ring skips the W edge over
   v 46.35..52.25 and the N edge over u -310.45..-307.05, with end caps at the gaps. The bulkhead W coping and the penthouse
   N coping now reach OFF + 0.04, so they cap the new skins. `st_w.png` and `roof.png` show one continuous brick face.
5. **Low, service-door lintel: fixed.** The service-door hole is now kind `"door_lintel"`, which drops the brick head return,
   so only the concrete lintel's underside is left at z 6.08. The audit entry is gone.
6. **Hand-offs (not done here; integrate step):** the optional `data/signs.json` style for `forbes_craig_apartments.SIGN_1`
   (`{"font": "sans", "colour": "#b9bcbf", "effect": "raised"}`), `tree_hero_clash.py --hero forbes_craig_apartments`, and the
   landscape items (hedge, USPS box, emergency post, Pitt "Forbes Craig" sign, bike hoop, no-parking post). The Chase slot is
   left as it is. The manifest carries `"cmu": false`, the Pitt sources and the alias "Forbes-Craig Honors House" in `note`.

The audit's new same- and opposite-facing entries are only the coping end caps and the extended bulkhead coping sitting
against the bulkhead's N / S faces. They are opposite-facing, hidden by back-face culling, and smaller than 0.06 m² each.
The entrance re-check through the in-memory collider is unchanged: 8 climbable risers, a 2.0 m ceiling over the landing,
rays from the sidewalk stop at the door (v 43.13), and the rear stoop and service door are unchanged.

Final numbers:
- `hero.mjs verify --accept-iou "<NOTES reason>"`: ok. Roof median 0.04 m, p95 0.45 m, iou_lidar_tolerant 0.681 (waived,
  masked 0.8845), iou_osm 0.7467, 371 lidar-only cells, 0 model-only cells. Target missed: IoU only, as explained above.
- `hero.mjs stats`: ok. 9,482 tris (60k budget), 14 materials, SHADOW 260 / 3,000, COLLIDER 7,270 / 16,000 (no boxed objects,
  no collapse).
- `hero.mjs export` + `pack --glass-id`: `public/models/forbes_craig_apartments.glb`, 318.3 kB, 8 meshes, 14 primitives,
  9,472 tris, glass ids 286 punched, `pack.json` ok.
- Manifest `data/heroes/forbes_craig_apartments.json`: no hideProcedural (no other OSM way inside the footprint), three
  viewpoints (forbes-front, entrance-sidewalk, forbes-sw), `"cmu": false`.
