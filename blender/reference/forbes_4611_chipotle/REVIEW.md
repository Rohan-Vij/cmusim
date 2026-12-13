# Chipotle, 4611 Forbes Avenue (`forbes_4611_chipotle`, OSM way/171843174): independent review

Review pass 3, 2026-12-13. I did not build this model and I changed nothing in it. The .blend was never saved: every
probe and render ran in Blender `-b` from scripts with no `save_mainfile`. Scripts and output are in `renders/review/`:
- `audit.py` → `audit.txt`. It covers:
  - per-object bounds in grid G, materials, `cm_collide`, `text`, and massing closure and volume;
  - coplanar same- and opposite-facing overlaps inside the model;
  - `REF_terrain` along the Forbes front, up Zebina Way and behind the rear wall;
  - the tops of the render colliders and rays toward the main door and the service door, then the same through
    `COLLIDER_FORBES_4611_CHIPOTLE`, built in memory with `kit/proxies.build_all` (as `hero.py stats` does) and removed;
  - the front profile per height, the east profile, the top-of-model profile, and the undersides against the terrain;
  - what sits behind each glass face, the materials, and the sign faces as `src/render/text.ts` will pick them;
  - our vertices inside the procedural Pepper Space (way/172658860) parts in `public/data/buildings.json`;
  - a cross-check against the forbes_4615 hero across Zebina Way (appended in memory).
- `multi.py` renders in WORKBENCH (back-face culling, cavity, shadows). REF is hidden except the terrain. forbes_4615 is
  appended for context, and Pepper Space's two procedural parts are extruded from `buildings.json` as the sim draws them.
  Views:
  - aerial: `top` (cropped by the frame), `obl000`–`obl315` (0 = from the north), `air_sw`, `air_se`, `roof`, `rear`;
  - street: `st_front` (head-on from across Forbes), `st_store`, `st_door`, `st_sw`, `st_se`, `st_pepper` (the party-wall
    junction), `st_up`, `blade` / `blade_w` (both sign faces), `zebina`, `zebina_door`.
- `verify.log` / `stats.log`: `hero.mjs verify` (with the NOTES waiver) and `hero.mjs stats`, re-run. The numbers match
  NOTES.md (`verify_facadepass.json` is the facade pass's copy).

Every render and the one Chrome session held a `render-lock.mjs` slot (owner `forbes_4611_chipotle`), released afterwards.

Frame: grid G from NOTES.md, origin (-223.20, -49.50), TH 2.5°, +u east, +v north. West face u 0.10, east face u 6.00,
massing front v +0.02 (skin v -0.08), front-block back wall v 15.35, rear v 28.45. `FORBES_4611_CHIPOTLE` has 41 mesh
objects, 2,202 tris, 8 materials and signs `SIGN_1`, `SIGN_2`.

Evidence. Google imagery was viewed only; nothing was saved or traced:
- Street View Nov 2024, pano `mpxx…` (south kerb of Forbes, opposite 4609): heading 0 / fov 80 (the whole Pepper Space +
  Chipotle frontage), heading 15 / fov 40 (the junction, the door, `4611`), heading 345 (Pepper Space head-on).
- Street View Nov 2024, pano `QOiI…` (4607 Forbes, SW): heading 60, fov 60 and a zoom. This shows the west face of the
  front block above Pepper Space and Pepper Space's set-back front.
- Street View Nov 2024, pano `9O0d…` (4612 Forbes, SE): headings 280 / 305. A bus hides the ground floor, but the
  blade sign, the white east return with the dark ribbed siding behind it, and the brick strip at the junction show.
- Google Maps satellite at 60 m, slightly tilted: both roofs. I did not get a set of 8 Google 3D obliques. The building
  is a 6 m wide infill, and the lidar fixes the roof to 5 cm, so the street panos plus the top-down settle the massing.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median abs 0.05 m, p95 0.49 m, bias -0.031, 0 model-only cells, model max Z 12.92 against a DSM max of 12.98. The worst cells: (-222, -45/-46) are G (1.35–1.4, 3.4–4.4), 0.5 m inside the west parapet (parapet-top smear). (-223, -23) and (-222, -24/-25) are rear-roof units and the stack (defect 6). The IoU gate miss (0.513) is the ring of neighbours round a 6 m outline; `src/lidar_only.py` puts all 225 lidar-only cells on Pepper Space, forbes_4615, the pole, the street tree and the rear tree. **The waiver is justified.** Moving the front face back 0.44 m to the wall returns is right: in pano `mpxx…` the face sits on the sidewalk line, and only the coping and the blade sign stand proud. |
| Massing | 5 | A two-storey front block with a thick parapet ring and a dark roof well, and a one-storey kitchen block behind with rooftop units. All 22 massing solids are closed with positive volume. The satellite view shows the same thing: a light coping ring round a dark well at the front, and a cluttered rear roof with units. |
| South front (Forbes Ave) | 4 | Matches pano `mpxx…` element for element. The single glass door is at the west end under a transom. The west pier carries the red alarm bell high and the red fire-department connection low. Two big lights follow, the round red medallion on the west one and a poster on the east one, then the east pier. The thin flat dark canopy has 4 transom lights above it, and the upper window has 4 equal lights. White panels have thin dark joints that wrap the corners, and the red blade sign sits at the SE corner beside the upper window. Against it: the brick strip at the junction with Pepper Space runs up to 10.25, about 1.5 m above Pepper Space's parapet (defect 1). |
| West (above Pepper Space) | 2 | In pano `QOiI…` the front block's west wall above Pepper Space is **dark grey**. Only a white return about 2 m deep wraps the SW corner. The model clads the whole west wall white (`F_WF_skin`, v -0.08..15.39). The party-wall filler also stands as a white slab above the procedural Pepper Space roof and 0.84 m in front of its facade (defect 1 and defect 2). |
| East (Zebina Way) / rear | 4 | White return for the first part, then dark ribbed siding on both blocks, as pano `9O0d…` shows. The wall cabinet comes from the lidar. Alley clearance to forbes_4615 is 1.66 m (podium face u 7.70), with no overlap. The service door and the rear wall are unseen: the door is a reasonable guess, and NOTES flags it as low confidence. |
| Roofs | 4 | Membrane planes within 2–5 cm of the lidar, metal copings, base flashing, louvres and fan grilles. The rear units are merged boxes. One small unit at G (1.0–1.5, 26.5–27.0) is missing, and the satellite view shows a light duct run on the rear roof that is not modelled (defect 6). Only visible from above. |
| Entrances & street | 5 | The only public door is the Forbes door, u 0.80..1.86 at the west end, as in pano `mpxx…`. Sill 3.026 against a walk of 3.01–3.02 across the door, so the riser is 1–2 cm. In the in-memory collider, rays toward the door at 0.05–2.0 m above the walk stop at v -0.08..0.00 (the skin, the door frame, the glass). Nothing collides on the sidewalk (v ≤ -0.1) along the frontage. The canopy collider's underside is 6.09, 3.1 m over the walk. Service door: sill 3.719 against an alley at 3.63–3.68, a 4–9 cm step. Ground floor at the sidewalk, no steps, which is right. |
| Ground contact | 5 | Every skin starts at Z_BASE 2.57, below the terrain everywhere: Forbes 2.96–3.02, Zebina 2.96 → 5.52, rear 5.60–5.79. The door threshold is 1–2 cm proud, and the storefront hole sill (3.006) sits 1–4 cm over the walk. Nothing floats and nothing is buried. |
| Model quality (web) | 4 | 2,202 / 60k tris. SHADOW 264 / 3k, COLLIDER 1,122 / 16k. 8 shared material names; glass is `MAT_GlassDark`, double-sided. Detail and signs are `cm_collide = 0`, and there are no zero-area faces. Against it: duplicate coplanar same-material faces (defect 5). |
| Signs | 4 | `SIGN_1` is two separate single-sided panels, 3 mm off the blade box's E and W faces. `text.ts` treats each connected part as its own panel, so both faces get letters. `SIGN_2` is a 16-gon 4 mm in front of the glass, with no traced artwork. Both wordings are confirmed in the panos. Against it: the white `4611` numerals over the door are legible in pano `mpxx…` and missing (defect 3). The letters are stacked, not rotated as on the real sign (a runtime limit, see defect 7). |

## Lidar metrics (re-run)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.05 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.49 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | 0.513 | ≥ 0.95 gate ✘ (waiver), ≥ 0.97 target ✘ |
| iou_osm | 0.7435 | |
| cells_lidar_only_beyond_1m | 225 | explained (Pepper Space, forbes_4615 and its terrace, the pole, the street tree, the rear tree) |
| cells_model_only_beyond_1m | 0 | 0 ✔ |

Only 26 cells are compared, because the edge filter leaves only the centre strip of a 6 m outline. The waiver in NOTES
stands as written.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The party-wall junction with Pepper Space stands too tall and shows white faces.**
- **Where:**
  - `M_PartyWall_WF` (u -0.51..0.11, v 0.02..15.35, top `PARTY_F_TOP` 10.25), world around (-223.70, -49.52) to
    (-223.75, -48.66) at its front end.
  - The brick strip on its Forbes face (`F_S_skin`, `MAT_BrickRed`, u -0.50..0.06, v -0.04, Z 2.57..10.25).
  - The procedural Pepper Space part 1 (way/172658860#auto0) is 8.78 high and its front is at v 0.77–0.86. Part 2
    (11.11) only covers v 3.68..8.03 at our edge.
- **What shows:**
  - `st_front.png` / `st_sw.png` / `st_pepper.png`: the brick strip and the filler rise about 1.5 m above Pepper Space's
    roof line.
  - The filler's west face (u -0.51, v 0.02..0.86) is a white panel (the massing material), 7.7 m tall, standing in
    front of Pepper Space's facade.
  - `air_sw.png` / `obl270.png`: its white top and west face show above the procedural roof along v 0.86..3.68 and
    v 8..19.
- **Evidence:**
  - Pano `9O0d…` (heading 280): the narrow red-brown brick strip between Pepper Space's facade and our west pier tops
    out just under Pepper Space's parapet, not at our second-floor level.
  - Pano `QOiI…` and pano `mpxx…` (heading 15): Pepper Space's white facade is set back about 0.8–1 m behind our front,
    so the procedural front line (v 0.8) is right and a return face spans the step.
- **Fix (`src/facades.py`, massing untouched):**
  - Clip the filler's front segment, v 0.02..~3.7, and the brick strip to Z ≈ 8.75, just under Pepper Space's 8.78. You
    can do it the way `FRONT_SHIFT` is done (move the top vertices of `M_PartyWall_WF` with v < 3.7, or split the box).
  - Clad the filler's exposed west face (u -0.51, v 0.02..0.86) in `MAT_BrickRed` up to the same top, so the pier reads
    as brick all round.
  - Under Pepper Space part 2, the 10.25 top can stay. Elsewhere, give any part of the filler top and west face above
    8.78 the wall material of defect 2, or lower the whole filler to 8.75 and run `F_WF_skin` down to it. With the
    filler at 8.75, `F_WF_skin` must start at 8.75 so that `M_Front`'s white massing face never shows.

**2. The front block's west wall above Pepper Space is dark siding, not white panel, except for a ~2 m corner return.**
- **Where:** `F_WF_skin` / `F_WF_detail` (u 0.06, v -0.08..15.39, Z 10.25..12.86, `MAT_WhitePanel`). World (-223.14,
  -49.58) to (-223.81, -34.12). See `obl270.png`, `st_sw.png`, `air_sw.png`.
- **Evidence:** pano `QOiI…` (4607 Forbes, heading 60, zoom). The white front panels wrap the SW corner as a return about
  two panel columns deep (I estimate 2.2 m ± 0.5 from the foreshortening against the 5.9 m front). Behind that the
  whole west wall above Pepper Space is uniform dark grey, in the same light as the white return. This is the mirror of
  the east side, where white runs to v 4.5 (NOTES) with a joint at v 2.1.
- **Fix:** split `skin(WF, ...)` at v ≈ 2.1. Keep `MAT_WhitePanel` for v -0.08..2.1 with the 11.85 joint, and use
  `MAT_MetalSidingDark` with `ribs()` for v 2.1..15.39, like `F_E` between `S_WH` and `S_MID`. Carry the same split onto
  the filler's exposed west face above Pepper Space (defect 1).

### LOW

**3. The street number `4611` over the door is missing.**
- **Where:** the door transom light, u 0.80..1.86, Z_DH 5.33 to the storefront head 5.95, glass plane v 0.00. World
  around (-221.85, -49.44).
- **Evidence:** pano `mpxx…` heading 15, fov 40: white sans numerals **4611**, about 0.2 m tall, centred over the door,
  just under the canopy. NOTES says no number was legible in 2024; it is legible in this pano.
- **Fix:** add `SIGN_3`, a single quad about u 0.95..1.75, Z 5.50..5.80, 4 mm in front of the glass (w = GW + 0.004),
  with `MAT_GlassDark` so the panel itself vanishes into the transom, and `text = "4611"`. HERO_DEFAULT (white sans, no
  background) already matches, so `data/signs.json` needs no entry.

**4. Blade sign mount (cosmetic).** In panos `mpxx…` / `9O0d…` the red sign hangs off a dark grey backing box, about as
deep as the sign is wide, at the wall. The model has two thin brackets and a base cap (`F_S_blade`, u 5.55..5.67,
v -0.08..-0.16). Optional: a dark box about u 5.50..5.72, v -0.08..-0.20, Z 9.1..10.9. Seen only close up.

**5. Duplicate coplanar same-material faces.**
- **Where** (`audit.txt`, same-facing overlaps):
  - `F_S_skin` east return `rect_s(L + OFF_E, ...)` against `F_E_skin` at u 6.04, v -0.08..0.02, 1.03 m²;
  - `F_S_skin` west return against `F_WF_skin` at u 0.06, 0.26 m²;
  - `F_S_canopy`: the end fascias (`FBTDLR`) overlap the deck and the front fascia, 0.05–0.39 m².
- **What happens:** all the pairs are the same material, so nothing flickers. It wastes a few dozen triangles, and any
  later change of one material would show z-fighting.
- **Fix:** drop the S-skin east return; the E skin already starts at s = -OFF and covers it. Draw the end fascias without
  `T` / `B` where they meet the deck and the front fascia.

**6. Rear-roof items not modelled.**
- A unit about 1.4–1.6 m over the roof at G (1.0–1.5, 26.5–27.0), world (-223.12, -22.72). This is verify's worst cell:
  model 7.4 against DSM 8.84. The 0.5 m return map in `src/_pts.npy` shows it.
- The light exhaust-duct run on the rear roof seen in the satellite view.
- **Fix (optional):** a box u 1.0..1.55, v 26.45..27.05, top ≈ 9.0 in `RTUS` (`massing.py`), and if wanted a low duct
  `F_Roof_detail` from `M_Stack_1` toward the front block. Seen only from above.

**7. Hand-offs (not model defects).**
- `SIGN_1`: on the real sign CHIPOTLE runs rotated 90° down the box. `text.ts` draws upright lines only, so the letters
  are stacked. This is acceptable. Support for rotated lines is a runtime feature, not something to fix in this lane.
- Integrate: `tree_hero_clash.py --hero forbes_4611_chipotle`. The street tree and the pole in front of Pepper Space
  are within 2 m of the front.
- Landscape (NOTES list, confirmed in the panos):
  - the vault grate in the sidewalk in front of Pepper Space / the storefront;
  - the steel bike-rack loop in front of the west pier;
  - the utility pole with its no-parking sign at the junction;
  - the asphalt of Zebina Way.

## Uncertainties (not scored as defects)

- The east white return length (v 4.5) could not be re-measured; the bus hides the corner in pano `9O0d…`. The west
  return (defect 2) looks shorter, about 2.2 m. If the east return is really 2.2 m too, shorten `S_WH`.
- The storefront and door frames read dark bronze / mid grey in the panos rather than black. `MAT_MullionDark` is
  close enough.
- The service door (Zebina Way) and the rear wall are not seen in any imagery. They are kept as NOTES describes.

## Fixes after review (export pass, 2026-12-13)

All fixes are scripted: `src/massing.py` and `src/facades.py` (facades.py re-execs massing.py, then saves). The previous
facades script is kept as `src/facades_preexport.py.bak`. Check renders (WORKBENCH, the reviewer's `multi.py` with output
redirected) are in `renders/fix/`: `st_front`, `st_pepper`, `st_sw`, `air_sw`, `obl270`, `st_door`, `blade`. They were
rendered inside the render lock, which was released afterwards.

| Defect | Fix |
|---|---|
| 1 (medium) party-wall junction too tall and white | `PARTY_F_TOP` 10.25 → **8.75**, just under procedural Pepper Space part 1 (8.78). Only where Pepper Space part 2 (11.11) meets our edge (v 3.68..8.03) does the new `M_PartyWall_WF2` raise the filler to 11.08, so no slot opens there. The brick strip now stops at 8.75. The filler's faces are reclad in facades.py step 1b: the Forbes face and the exposed west face in front of Pepper Space's set-back facade (v 0.02..0.86, split by a vertex at `PEPPER_FRONT`) are `MAT_BrickRed`, the end faces of the raised piece and the north end are `MAT_MetalSidingDark`, and the tops are `MAT_RoofMembraneDark`. |
| 2 (medium) west wall above Pepper Space white | The `WF` skin starts at the filler top (8.75, or 11.08 over the raised piece) and is split at v 2.10. v -0.08..2.10 is `MAT_WhitePanel` with joints at 8.90 / 10.80 / 11.85 and a seam joint. v 2.10..15.39 is `MAT_MetalSidingDark` with `ribs()`, like the east side. |
| 3 (low) `4611` missing | `SIGN_3`: a `MAT_GlassDark` quad at u 0.95..1.75, Z 5.50..5.80, 4 mm in front of the transom glass, `text = "4611"` (HERO_DEFAULT white sans, no signs.json entry). |
| 4 (low) blade backing box | The two thin brackets were replaced with a dark `MAT_MullionDark` backing box, u 5.50..5.72, v -0.08..-0.19, Z 9.05..10.95 (`cm_collide = 0`). It stays clear of the `SIGN_1` panels. |
| 5 (low) duplicate coplanar faces | The south skin's east return was dropped, and its west return now stops at the filler top. The canopy deck now runs between the end fascias (T/D faces only), and the end fascias lost the faces hidden against the wall and the front fascia. |
| 6 (low) rear-roof unit | `M_RTU_7`, u 1.00..1.55, v 26.45..27.05, top 9.00, was added to `RTUS`. The duct was not modelled (optional, seen only from above). |

Re-run checks:
- `hero.mjs verify` (same waiver) gives roof median 0.05 m and p95 0.47 m (was 0.49), with 0 model-only cells. The IoU is still 0.513 for the same neighbour-only reason.
- `hero.mjs stats` passes: 2,468 tris (2,448 after pack), 8 materials, SHADOW 288 / 3k, COLLIDER 1,143 (no collapse), signs `SIGN_1..3`.
- Pack is ok: 91.5 kB, 8 meshes / 8 primitives.
