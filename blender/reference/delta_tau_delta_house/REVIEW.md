# Delta Tau Delta House: independent fidelity review

Reviewer pass 3, 2026-12-03. I did not build this model. I reviewed it only and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification (adapted from
  the McGill House review, grid G +28.07 deg). Output in `audit.txt` and `lidar_only.json`.
- `multi.py`: WORKBENCH renders (`NB=1` links McGill House, Margaret Morrison Apts and Boss House from their own
  .blend files, read-only, so the renders show how DTD meets them).
- `pano.py`: the model rendered from the two Street View pano spots with the browser's view (vertical fov 90,
  1536 x 695), for side-by-side checks.

Every render and the one Chrome session held a `render-lock.mjs` slot (owner `delta_tau_delta_house`).

Frame: X = east, Y = north, Z = NAVD88 - 272 m. Plan numbers (u, v) are grid G from NOTES.md (+28.07 deg): u runs along
Margaret Morrison St (larger u = ENE, toward the EMS / Disability Resources house), v across it (larger v = NNW, the
street). Model: `DELTA_TAU_DELTA_HOUSE` in `blender/delta_tau_delta_house.blend`, built by `src/massing.py` and
`src/facades.py`: 32 mesh objects, 4,480 tris, 7 materials, 0 signs.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run: identical to the facade pass.
- `audit.py` (all bounds in grid G with each object's bottom against the DEM; 6 massing volumes, 0 non-manifold edges,
  all positive volume; BURIED glass list empty; coplanar scan; lidar-only classification).
- Raw lidar (`src/_pts.npy`) profiled along the frame beam line at the W end, and the DEM sampled in both side gaps.
- WORKBENCH renders in `renders/review/`: `top`, `obl000`..`obl315` (55 m out, 60 m up), eye level `n_street`,
  `n_close`, `nw`, `stair`, `w_stair`, `ne`, `terrace`, `terr_wall`, `w_gap`, `sw`, `s_back`, `se`, `e_gap`, `e_door`,
  `roof`, and `pano_A` / `pano_B`. (`w_side` and `se` landed inside McGill / the MM Apts stair rail; ignore them.)
- Google Maps, Dec 2026, viewed only (nothing saved or traced):
  - Street View Nov 2024, pano A (place card "5182 Margaret Morrison St", world ~(549.5, -327.8)), heading 152.
  - Street View Nov 2024, pano B ("5180 Margaret Morrison St", world ~(539.9, -333.1)), heading 125: the W end.
  - Google 3D from the SSE (heading 332, tilt 45): the S faces of DTD and the EMS house, low resolution.
  - Google 3D from the WSW (heading 62): roof duct; the W face is hidden by McGill House 2-3 m away.

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Body walls sit on the wall-face returns on all four sides (NOTES table, re-checked); roof deck median residual 0.02 m, model max z 31.95 vs DSM 32.19 (duct cell). The parapet, link and podium heights match the lidar. One placement error: the street frame stops at u 321.80 but the beam and an end pier continue ~2.5 m further W (defect 1). |
| Massing | 4 | Flat-roofed brick block, parapet, duct run, street podium with terrace, open brick frame, lower link to the E: all as in Google 3D and Street View. Missing: the W end bay of the frame (defect 1) and the raised walks in both side gaps (defects 2, 3). |
| N face (street) | 3 | Above the terrace it is good: the top row in `pano_A` matches pano A opening for opening (twin / single / single / twin / twin / single / single / twin, AC boxes in the twins), the frame piers at u 326.48 / 330.36 / 334.29 / 338.12 land within ~0.2 m of the pano piers, and the storefront (two shop windows, two glass doors with louvre panels, centre pier) matches. The W end is wrong: the stair is in a slot inside the podium E of the end pier, while both panos show it in an open bay W of that pier, closed by a second full-height end pier (defect 1). The E end pier at u 341.75 is invented (defect 4). |
| S face | 3 | Assumed (the N face's bay system). Google 3D from the SSE shows 3 regular rows of punched windows, roughly 9-10 openings per row, which agrees with the 8-opening twin/single pattern at that resolution. The back door and its landing are unconfirmed. |
| W / E faces | 3 | Assumed (two window columns per row). The W face stands 2-3 m from McGill and the E face 4.8 m from the EMS house; neither is visible in Google 3D or Street View, so the guess costs little. |
| Link & side gaps | 2 | The link block, its roof upstand and rooftop unit follow the lidar. But the link's S door (threshold 23.03) opens 3.3 m above the terrain because the raised walk it serves is not modelled (defect 2), and the W-gap stair/walk is missing (defect 3). |
| Roofs | 4 | White membrane, parapet with concrete coping, duct bar along u with branches at both ends (Google 3D heading 62 and the top-down agree), hatch, vents. |
| Ground contact | 2 | BURIED list empty; every skin and the storefront reach below grade. Two problems: the floating link door (defect 2) and the street stair, which climbs to a landing at 20.15 that only reaches a wall panel (defect 1). In the sim the stair goes nowhere, and the terrace cannot be reached on foot. |
| Model quality (web) | 4 | 4,480 / 60k tris. Glass naming ok (`MAT_GlassDark`, double-sided); opaque materials back-face culled. SHADOW 204 / 3,000, COLLIDER 2,766 / 16,000. Massing closed; every TRIM_DETAIL / roof-detail object has `cm_collide = 0`. 7 materials (1 below the pack cap). A few coplanar faces with different materials (defect 6). No `SIGN_`: no lettering was seen, which is correct. |

## Lidar metrics

`hero.mjs verify delta_tau_delta_house`, re-run 2026-12-03, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.02 m | <= 0.15 ok |
| roof_residual_p95_abs | 0.59 m | <= 1.0 ok (duct cells, see NOTES) |
| roof_bias_median | -0.01 m | |
| iou_lidar (raw) | 0.6602 | |
| iou_lidar_tolerant | **0.7734** | >= 0.95 gate missed (waiver needed), >= 0.97 target missed |
| iou_osm | 0.6667 | OSM outline ~0.8 m N of the walls |
| cells lidar-only > 1 m | 116 | see below |
| cells model-only > 1 m | 0 | ok |
| model_max_z / dsm_max | 31.95 / 32.19 | |

My classification of the 116 lidar-only cells (`audit.py`; all in the 6 m ring, none inside OSM):

| class | cells | what it is |
|---|---|---|
| neighbour: McGill House | 46 | McGill's outline (E eave / roof 33-36.5) |
| neighbour: Disability Resources | 7 | the EMS house's W edge |
| multi-return, spread > 1.5 m | 31 | tree crowns W of the podium (u 315-319, in front of McGill's NE corner) and SW of the body |
| solid > 4 m | 18 | 9 in the **W gap** (u 319.0-320.8, v -559.1..-561.8, z 23.5-28.6; mostly the crowns over the gap, plus 2 solid cells at 23.5-24.4 that read as the gap stair, defect 3); 6 McGill E eave cells just outside its outline (u 319.7-320.2, z 32.4-33.3); 2 in the **E gap** (u 341.7-342.1, z 23.7 and 30.4); 1 overhead wire |
| low (< 4 m) | 12 | the **W-gap** walk 3-4 m over the DEM (u 320.4-320.7, v -565.4 / -574.3, z 24.0-25.5) and its rise to the SW plaza (u 321.3-323.4, v -577..-579, z 25.8-27.0); the **E-gap** walk (u 339.8-340.7, v -568..-571, z 23.8-24.3, 3-4 m over the DEM); 1 wire |
| DSM only | 2 | interpolation |

None of these cells is the main block. But the gap cells are built structure (raised walks / stairs 3-4 m over the bare
earth), not landscape. The E-gap walk must be modelled for the link door (defect 2), and the W-gap stair belongs with the
frame's W end (defects 1, 3). After those fixes, re-run `verify` and recount before writing the waiver. Until then, a
waiver reason with the counts above:
"116 lidar-only cells, none DTD's main block (renders/review/audit.py): 46 McGill House + 6 McGill E-eave cells and 7
EMS / Disability Resources W edge; 31 multi-return tree crowns (W of the podium, SW of the body) and 7 solid crown cells
in the McGill gap; the raised walks/stairs in the W gap and E gap (about 16 cells, 23.5-27.4, 3-4 m over the DEM);
2 overhead-wire and 2 DSM-only cells; 0 model-only cells".

## Prioritized defects

### HIGH

**1. The street frame is one bay short at the W end, and the street stair is in the wrong place.**
- **Where:**
  - `M_Frame` (beam u 321.80..342.45, W end pier u 321.80..322.60) and `M_Podium` (W end pier at street level
    u 321.80..323.05, stair slot u 323.05..324.30), `F_Terrace`, `F_Stair_skin`, `F_Stair_back_skin`, `F_Stair_detail`.
  - Renders `pano_A.png` / `pano_B.png` against the same Street View panos; `stair.png`, `w_stair.png`, `nw.png`.
- **Evidence:**
  - Pano B (from the W end) shows, W to E: a full-height brick end pier from the street to the beam, an open bay with
    the stair under a brick lintel (the band continues over it as a lintel; above it the frame bay is open to the
    sky), then a brick pier, then the red storefront wall. DTD's W wall (top block) ends E of the stair bay.
  - Pano A (square on, heading 152) shows two piers W of DTD's top block: the near one at u ~321.8-322.5 (beam level),
    which is the model's end pier, and a second, full-height one at about **u 319.1-320.5** (beam level 319.1-319.9;
    street level ~319.4-320.9). The beam runs over both. The model ends at the first. The "stair" seen at u 323-324.3
    in pano A is the upper flight of the stair bay, seen deeper (it projects left of the near pier). Both panos are
    consistent only with the stair W of that pier.
  - Lidar: beam-top returns 26.45-26.66 (low spread) continue W along the beam line (v -557.6..-556.8) to **u 319.5**.
    West of that they mix with crowns (26.1-26.4). Deck returns stop at u ~321.8 (the stair bay has no deck).
- **Fix** (`massing.py` M_Frame / M_Podium, `facades.py` street frame and stair):
  - Extend the beam (25.95-26.65) and the band/lintel (21.90-23.05 at the front, about 0.4 m deep as over the old slot)
    W to **u 319.2**.
  - Add a full-height end pier, street to beam top, at **u 319.2..320.3** (v -557.60..-556.80, `MAT_BrickBrown`).
  - The existing pier at u 321.80..322.60 / 323.05 becomes the bay's E pier.
  - Close the old stair slot u 323.05..324.30: run the storefront wall and the podium band across it. This removes
    `F_Stair_back_skin` and its coplanar overlap with `M_Body` (defect 6) and the dead-end landing at 20.15.
  - Put the stair in the new bay (clear width ~1.3 m at u 320.4..321.7), rising S from the sidewalk (18.4 at
    v -556.9) along DTD's W wall (u 322.72) in the McGill gap.
    - The pano B flight reaches band level (~22) a few metres in. With 0.18 m risers / 0.28 m treads, that is ~20
      risers.
    - Take it to a landing at about 23.0-23.5 near v -561..-562; the lidar has solid 23.5-24.4 returns at u 320.3-320.8,
      v -560.9..-561.8. From there connect to the terrace W end (open the parapet across the deck at u 321.8) and/or to
      the W-gap walk (defect 3).
  - Keep the stair colliding (walkable) and the handrail `cm_collide = 0`.
  - Check clearance to McGill: its E eave reaches u 320.0-320.6 at z 33+ and its N face is at v -561.3, so the pier at
    v -557 is clear. Keep the stair E of u 320.3 to stay under open sky between the two buildings.
  - Re-run `pano.py` inside the render lock. The W end should read: end pier, stair bay, pier, storefront.

**2. The link's S door floats 3.3 m above the ground: the raised walk in the E gap is not modelled.**
- **Where:**
  - The door in the stair strip's S face, `F_Link_S1_skin` / `F_Link_S1_detail`, at u 338.45..339.85, v -566.6,
    threshold 23.03.
  - The DEM in front of it is 19.6-19.8 (v -567..-568), rising to 23.1 only at v -576.
  - Render `e_door.png`.
- **Evidence:**
  - Lidar: a solid surface at 23.0-24.3 over u 339.5..342.3, v -566.4..-575.8, 3-4 m above the bare-earth DEM. NOTES
    class it as "open walk in the S half of the gap (23.0 slab with a 24.0 strip ... ), landscape".
  - The door was placed on that walk. No landscape spec covers it, so in the sim the door opens into the air.
- **Fix** (`massing.py` / `facades.py`):
  - Model the walk as hero structure: a slab `M_GapWalk` (or `F_GapWalk`) over u 338.00..342.45, v -566.60..-575.70,
    top 23.05, meeting the back grade (23.1) at the S edge of the body.
  - Close its N and E edges down to the DEM with brick / concrete retaining faces, and add a guard rail where the drop
    exceeds ~0.5 m (`cm_collide = 0`).
  - Add the 24.0 strip at u 339.5..340.5 as a low wall or planter. The lidar cannot tell which; pick the low wall.
  - Stop the slab at u 342.45. The EMS outline starts at 342.8.
  - Alternatively, drop the door and its hood. Do not leave a door above the terrain.
  - Then the "E gap" lidar-only cells become model cells; recount for the waiver.

### MEDIUM

**3. The W gap carries a raised stair/walk from the street to the SW plaza; the model has bare terrain there.**
- **Where:** u ~320.3..321.5 along DTD's W wall, v -561..-578. Renders `w_gap.png`, `w_stair.png`.
- **Evidence:**
  - The DEM in the gap rises 18.3 (v -557) → 20.0 (-564) → 22.5 (-574) → 23.0 (-577).
  - Lidar returns 3-4 m above it with low spread: 23.5-24.4 at v -560.9..-561.8, 24.05 at -565.4, 25.48 at -574.3,
    then 25.8-27.0 at u 321.3-323.4, v -577..-579. That is a stepped walk climbing to the raised plaza with the round
    pavilion (27.5-28.2, S of the SW corner), and it continues the street stair of defect 1.
- **Fix:**
  - Model at least the stair of defect 1 up to its first landing as part of the hero, because it is part of the frame
    composition.
  - Then either carry a simple stepped walk (tread blocks on a brick side wall, rail `cm_collide = 0`) up the gap to
    ~27.5 at v -578, or record in the manifest note that the gap walk and the SW plaza belong to a landscape spec.
  - Keep everything E of u 320.3 (McGill's eave line) and W of 322.62 (the W brick skin).

**4. The E end of the street frame is an invented termination, and it will meet a beige procedural block.**
- **Where:** `M_Frame` / `F_Terrace` E end pier u 341.75..342.45 and the podium end face at u 342.45. Renders `ne.png`,
  `n_street.png`.
- **Evidence:**
  - Pano A: the frame, band, terrace and storefront row continue across the EMS / Disability Resources house to
    u ~362.5. The next real pier E of the passage is at about u 344-345.7.
  - In the sim the EMS house (way/27591646) is procedural. Its N face is at v -558.8..-558.3, so the hero's podium and
    frame stick out 1.6 m past it. It is coloured `#cdbfae` (beige) where the real house is the same red-brown brick.
- **Fix:**
  - Keep the clean brick end as built; it is the right call for a lane that may not touch the neighbour.
  - Say in the manifest `note` that the frame continues across the EMS house in reality.
  - Raise the procedural colour (brick, as Boss / McGill / DTD) and the missing frame for the integrate step or a
    future EMS hero. `data/overrides.json` is not lane-editable.

### LOW

**5. The frame piers and the terrace parapet are 0.10 m proud of the podium band.**
- **Where:** `M_Frame` / `F_Terrace` outer face v -556.80; `M_Podium` band face v -556.90. The pier feet end at z 23.00
  and the parapet soffit is at 23.05, so each pier shows a small hanging notch over the band (`n_close.png`).
- **Evidence:** in pano A the band, parapet and piers read as one flush brick plane.
- **Fix:** put the frame/parapet outer face at v -556.90 (or the band at -556.80), and start the piers at the band top
  (23.05) so no notch remains.

**6. Coplanar faces with different materials (possible flicker).**
- `F_Stair_back_skin` (`MAT_MullionDark` / `MAT_BrickBrown`) lies on the `M_Body` N face (`MAT_BrickRed`) at
  v -559.89 / -559.90, over u 323.05..324.30, z 20.15..22.66. This is the most visible one. It goes away with defect 1.
- `F_Shop_skin` `MAT_BrickRed` and `MAT_BrickBrown` meet on the side face of the centre street pier at u 329.89
  (2.37 x 0.07 m, z ~19.6).
- `M_Link` (`MAT_BrickRed`) and `F_Link_cap_skin` (`MAT_Concrete`) share the u 338.0 face (0.1 x 0.35 m, z ~27.1).
- `M_Podium` (`MAT_BrickBrown`) and `M_Link` (`MAT_BrickRed`) share the u 342.45 end face (1.15 x 0.05 m, z ~22.5).
- **Fix:** pull the inner piece 5-10 mm back (skins at -559.80, cap 0.01 m inboard), or cut the hidden face.
- The remaining hits are hidden (the duct and parapet bottoms sit on the roof deck) or same-material.

**7. The S, W and E window layouts are assumed.**
- **Where:** `F_S_*`, `F_W_*`, `F_E_*`.
- **Evidence:** the S face agrees with the Google 3D SSE view at its low resolution (3 regular rows). The W and E faces
  are hidden in every view.
- **Fix:** none; say so in the manifest `note`.

**8. No sign.**
- No Greek letters or street number were readable in either pano. "5182 / 5180 Margaret Morrison St" are Google place
  cards, not signs.
- **Fix:** if lettering is ever added, use real font glyphs (text converted to mesh) or `SIGN_<n>` panels with `text`,
  never strokes.

**9. Site items (landscape / integrate, not this hero):**
- The crowns W of the podium and SW of the body.
- The raised plaza and pavilion S of the SW corner.
- The overhead wires.
- `tree_hero_clash.py --hero delta_tau_delta_house --fix` at integration (task note).

## Notes for the export lane

- **Fix order:** defect 1 (frame W bay + stair), 2 (E-gap walk or drop the door), then 3 (W-gap walk, at least the
  first landing), 5 and 6. Defect 4: manifest note only.
- **After the fixes:**
  - Re-run `facades.py` (it re-execs `massing.py`).
  - Then `renders/review/audit.py`: BURIED empty, massing closed, no `F_Stair_back_skin` overlap.
  - Then `pano.py`, `multi.py … nw stair w_stair e_door`, inside the render lock.
  - Then `verify` (recount the lidar-only cells for the waiver), `stats`, `export`, `pack`.
- **Budgets:** plenty of room (4.5k / 60k tris, collider 2.8k / 16k). 7 materials: at most one more fits under the
  8-mesh pack cap, so reuse `MAT_Concrete` / `MAT_BrickBrown` / `MAT_MullionDark` for the stairs, walks and rails.
- **Integrate (task notes):**
  - After `build_buildings.py`, run `uv run --project pipeline python pipeline/tree_hero_clash.py --hero
    delta_tau_delta_house --fix`.
  - Then run `uv run python build_landscape.py` in `pipeline/`, re-check to 0 unresolved, and commit the tree fix with
    the hero.
  - Expect the crowns W of the podium (u 315-319) to clash with the new end pier at u 319.2-320.3.
- **Manifest `sources`:** the CMU Housing link in NOTES.md.

## Fixes after review (export pass, 2026-12-03)

All fixes are scripted in `src/massing.py` / `src/facades.py` (re-run `facades.py`; it re-execs `massing.py`).
Pre-fix copies: `renders/review/massing_pre_fix.py.bak`, `facades_pre_fix.py.bak`. Check renders (WORKBENCH, NB=1 with
the neighbour heroes, under the render lock): `renders/review/after_fix/` (`pano_A`, `pano_B`, `nw`, `w_stair`, `w_gap`,
`e_door`, `n_close`). Audit re-run: `renders/review/audit_after_fix.txt`.

| # | Defect | Fix |
|---|---|---|
| 1 | Frame one bay short, stair in the wrong place | `M_Frame` beam now runs W to u 319.20; new full-height `MAT_BrickBrown` end pier u 319.20..320.30 (street to beam); the old W pier (u 321.80) is the stair bay's E pier. A 0.40 m lintel at band level (21.90-23.05) spans the bay, with the terrace parapet + coping over it. The old slot u 323.05..324.30 is closed: storefront wall, shop floor and band run across it (`F_Stair_back_skin` and its dead-end landing are gone). The stair is in the bay (u 320.32..321.78), rising S from the sidewalk. `pano_B` now reads end pier / stair bay / pier / storefront. |
| 3 | W-gap walk missing | Built with the stair (`F_GapWalks`, collides): flight 1 to a landing at 19.95 (v -559.3..-560.1), a stepped walk (12 risers) to 22.15 at v -565, a second stepped walk (13 risers) to 24.40 at v -574, top landing to v -575.80. Follows the lidar min-z at u 320.0-320.5 (19.9-20.1 / 20.7-21.1 / 22.1-22.2 / 24.4-24.6). Brick side wall on the McGill side, concrete treads, steel guard rail (W edge and the S end of the top landing, `cm_collide = 0`). Width u 320.32..321.78 beside the podium, ..322.66 S of it (tucked under the W skin). The steps up to the raised plaza (27.7-28.0) and the plaza are left to a landscape spec (manifest note), as McGill House does. |
| 2 | Link S door floats 3.3 m | New massing `M_GapWalk_E`: slab top 23.05 over u 337.95..342.41, v -575.70..-566.55 (+ u 340.15..342.41 up to the link's S2 face), brick sides to the DEM, concrete top; meets the back grade at the S. The lidar's 24.0 strip (u 339.5..340.5, v -567.5..-574.2) is a low brick wall with a concrete cap; a steel guard rail on the E edge (`cm_collide = 0`). The door threshold (23.05) now sits on the walk (`e_door`). |
| 4 | E end termination | Kept the brick end pier; the manifest note records that the frame / terrace / storefront row continues across the procedural EMS house and that the procedural colour (#cdbfae) and set-back need an override or a future hero. |
| 5 | Frame / parapet 0.10 m proud | `FRAME` v -557.70..-556.90: piers, beam and parapet are flush with the band at -556.90; no hanging notch. |
| 6 | Coplanar faces | Stair back gone with #1; shop door W of the centre pier ends at u 329.85 (4 cm off the pier side); link coping ends inside the body (u 337.95); `LINK.u1` 342.43 (2 cm inside the podium end) and the E walk ends at 342.41. The re-run coplanar list has only same-material or hidden pairs (plus the existing underground podium bottom). |
| 7, 8 | Assumed S/W/E windows, no sign | No change; manifest note. |

Re-run checks:
- `audit.py`: BURIED empty; all 7 massing volumes closed (0 non-manifold, positive volume).
- `hero.mjs verify`: iou_lidar_tolerant **0.8304** (was 0.7734), roof median 0.02, p95 0.59, bias -0.01, lidar-only 88 (was 116),
  **model-only 0**, model max 31.95 / DSM 32.19. Waiver recounted from `audit_after_fix.txt`: 45 McGill + 5 McGill E-eave
  + 2 EMS W edge; 22 multi-return crowns + 4 crown/rail cells over the gap walk; 5 plaza/steps S of the SW corner;
  2 wire, 1 single-return, 2 DSM-only.
- `hero.mjs stats`: 5,042 tris, 7 materials, SHADOW 216 / 3,000 (massing), COLLIDER 3,324 / 16,000 (no collapse, 0 boxed).
- Pack (`--glass-id`): 174.6 kB, 7 meshes / 7 primitives, 128 punched glazing tris, `"ok": true`.
