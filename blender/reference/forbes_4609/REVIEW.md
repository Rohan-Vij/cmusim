# Pepper Space, 4609 Forbes Avenue (`forbes_4609`, OSM way/172658860): independent review

Review pass 3, 2026-12-13. I did not build this model and I changed nothing in it. The .blend was never saved: every
probe and render ran in Blender `-b` from scripts with no `save_mainfile`. Scripts and output are in `renders/review/`:
- `audit.py` → `audit.txt`. It covers:
  - per-object bounds in grid G, materials, `cm_collide`, `text`, massing closure and volume;
  - coplanar same- and opposite-facing overlaps inside the model, and against `FORBES_4611_CHIPOTLE` (appended in memory);
  - `REF_terrain` along the front, at the door and behind the rear wall, and the undersides of the skin;
  - rays toward the door through the render colliders and through `COLLIDER_FORBES_4609`, which is built in memory with
    `kit/proxies.build_all` (as `hero.py stats` does) and removed afterwards;
  - the front profile per height, the top-of-model profile, the glass and what is behind it, and the sign faces;
  - our vertices inside the procedural Joseph Stern box (way/172661098), and Chipotle's objects inside our extent.
- `chip_strip.py` → `chip_strip.txt` (run on `forbes_4611_chipotle.blend`, read-only): every Chipotle polygon west of
  u 0.095, i.e. inside Pepper Space.
- `multi.py` renders in WORKBENCH (back-face culling, cavity, shadows). REF is hidden except the terrain. Chipotle is
  appended as committed, and the procedural Stern and Union Grill are drawn as grey prisms from
  `public/data/buildings.json`. `-- nofill` hides Chipotle's `M_PartyWall_WF/WF2/WR`. Views:
  - aerial: `top`, `obl000`–`obl315` (0 = from the north), `air_sw`, `air_se`, `roof`, `rear`;
  - street: `st_front` (the Street View pano spot), `st_far` (south kerb), `st_door`, `st_sw`, `st_se`, `st_up`, `sign`,
    `party_e` (over the parapet at the Chipotle line), plus `*_nofill` for `st_front`, `st_se`, `party_e`, `air_se`;
  - `diag.py`: `diag_w`, `diag_w_up` (the Stern junction from the west).
- `verify.log` / `stats.log`: `hero.mjs verify` (with the NOTES waiver) and `hero.mjs stats`, re-run. The numbers
  match NOTES.md (`verify_facadepass.json` is the facade pass's copy). `python src/lidar_only.py` re-run: 352
  lidar-only cells, all neighbours, 0 unexplained, tolerant IoU 0.9966 without them.

Every render and the one Chrome session held a `render-lock.mjs` slot (owner `forbes_4609`), released afterwards.

Frame: grid G from NOTES.md (the forbes_4611_chipotle grid), origin (-223.20, -49.50), TH 2.5°, +u east, +v north.
Pepper Space u -8.05..0.09, skin plane v -0.20, rear v 26.15. `FORBES_4609` has 29 mesh objects, 800 tris,
7 visual materials plus 2 sign-only ones, and signs `SIGN_1`..`SIGN_3`.

Evidence. Google imagery was viewed only; nothing was saved or traced:
- Street View Nov 2024, pano `mpxxY…` (south kerb of Forbes, opposite), heading 355, fov 70 and zoomed to about 44:
  the whole front, the sign, the storefront, the upper block, the turbine vent and both party-wall junctions.
- Google Maps 3D: top-down at about 44 m, and obliques from the south (heading 0) and from the north (heading 180).
  I did not take a full set of 8 obliques. The building is buried between Stern (18.5 m) and Chipotle (12.9 m), so only
  the front, the roofs and the top of the rear show, and those two obliques plus the top-down cover them. The lidar
  fixes the roofs to 2–4 cm.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median abs 0.042 m, p95 0.416 m, bias -0.039, 0 model-only cells, cells compared 65. The worst cells are DSM edge smear: (-226, -34) / (-227, -32) are G (-2.1, 15.6), the step from the main roof down to the SE lower roof, and (-229, -37) / (-228, -35) are the edges of M_RTU_1. The IoU gate miss (0.4161) comes from the 6 m window around an 8 m wide lot. `lidar_only.py` puts all 352 cells on Stern, Chipotle, Union Grill, the yard behind and Forbes street furniture, with 0 unexplained. **The waiver is justified.** The party lines (Stern's wall u -8.05, Chipotle's measured face u 0.10) and the front (parapet returns v -0.14..-0.25) are well argued. |
| Massing | 4 | Matches the Google 3D views: a one-storey front block with a roof well, a two-storey upper block with a light, patchy roof, a single large unit, the lower SE corner, and a dark one-storey kitchen block with units behind. All 20 massing solids are closed with positive volume. Held back by the rear line (±0.4 m, as NOTES says) and by kitchen-roof units that are simplified (the heading-180 oblique shows a couple of round fans; the model has boxes). |
| South front (Forbes Ave) | 4 | Matches pano `mpxxY…` bay for bay. Measured off the photo at about 93 px/m: door left jamb u -7.51 (model -7.47), wide post -5.91 (-6.03..-5.87), mullions -4.52 / -3.71 / -3.29 / -1.95 (model -4.69 / -3.88 / -3.42 / -2.15), storefront east end -0.56 (-0.62), all within the photo's ±0.2 m. Also present: the narrow light between the 3rd and 4th mullions, the 4609 transom, the pull handle, the white panels with a dark coping, the black sign with the round logo at its left end, the upper wall with its eave, the grey vent pipe and the brown turbine vent. Missing: the regular vertical panel joints across the sign band (defect 3). |
| North / rear | 4 | The upper block's rear wall over the kitchen roof and the low kitchen rear wall are plain painted, with coping caps. That is consistent with the heading-180 oblique (grey wall, dark kitchen roof). There is no rear door, which is reasoned: the kitchen roof is only 1.5 m above the yard (terrain 5.31–5.54 at v 26.0–26.14). |
| Roofs | 4 | The front roof (6.76), slope strip (9.90 → 10.22), main roof (10.31), SE steps (9.88 / 9.58 / 9.06) and kitchen roof (6.8) all follow the lidar fits. Also: base flashing, copings, unit louvres, the turbine vent cut to a curb at 10.40 with its head at 11.10, and a vent stack. The Google top-down shows the front low roof darker than the model's light membrane, but it sits in a well between 12.9 m and 18.5 m walls, so this may be shadow. No change is asked for. There are two small coplanar strips (defects 4, 5). |
| Entrances & street | 5 | The only public entrance is the single glass door at the west end, u -7.47..-6.50, as in Street View. Sill 3.059 against a walk of 3.037–3.062 across the door, so the riser is 0–2 cm. The glass and leaf sit 0.16 m behind the skin. In the in-memory collider, rays toward the door at 0.05–2.0 m above the walk first hit the threshold front (v -0.20, at 5 cm) or the leaf / glass at v -0.09..-0.04. Nothing collides on the walk at v ≤ -0.25 anywhere along the front (collider tops `None` at v -1.0..-0.2). The approach is flat. |
| Ground contact | 5 | The skin, piers and massing run down to Z_BASE 2.62, below every terrain cell along the front (2.97–3.09). The door threshold is 0–2 cm over the walk. The rear wall stands in grade 5.3–5.5 with its base buried. Nothing floats and nothing is buried that should show. |
| Model quality (web) | 4 | 800 / 60k tris. SHADOW 244 / 3k, COLLIDER 680 / 16k, 7 visual materials with shared names. Glass is `MAT_GlassDark`, double-sided. Detail and sign objects are `cm_collide = 0`. No zero-area faces, and no open massing edges. The opposite-facing overlaps are all internal (massing interfaces, caps on solids). Against it: two small visible coplanar strips (defects 4, 5) and the 4 mm offset of `SIGN_2` (defect 6). |
| Signs | 4 | `SIGN_1` `PEPPER SPACE\n^川悦喆` is a 2-tri panel at the cabinet face (u -5.45..-3.13, Z 6.36..7.61). `SIGN_3` is the logo as a plain white disc with a `(...)` note, so it is not drawn and no artwork is traced. `SIGN_2` `4609` is on the transom. I zoomed the third character in the pano: it reads as 士士 over 口口 with no extra strokes, which fits 喆 (as the facade pass chose) better than 囍. The text is right and the placement matches the photo. |
| Neighbours / integration | 2 | Chipotle's committed party-wall filler and its brick strip now stand on and above our roofs, and they show from the sidewalk over our parapet (defect 1). The procedural Stern box ends about 1 m behind our front and exposes our west return (defect 2). Neither is a fault in this model, but both must be dealt with when it goes in. |

## Lidar metrics (re-run)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.042 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.416 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | 0.4161 | ≥ 0.95 gate ✘ (waiver), ≥ 0.97 target ✘ (0.9966 without neighbour cells) |
| iou_osm | 0.7344 | |
| cells_lidar_only_beyond_1m | 369 | all neighbours (`lidar_only.py`: 0 unexplained) |
| cells_model_only_beyond_1m | 0 | 0 ✔ |

## Prioritized defects

### HIGH

**1. Integration: Chipotle's party-wall filler and brick strip stand inside Pepper Space and show from the sidewalk.**
- **Where:** `forbes_4611_chipotle` (committed in 45e87de, `public/models/forbes_4611_chipotle.glb`). `chip_strip.txt`
  lists them:
  - `M_PartyWall_WF`: u -0.50..0.09, v 0.02..15.35, top 8.75. It stands 2.0 m above our front roof (6.76) and 0.7 m
    above our parapet coping (8.07), and its west face is white panel.
  - `M_PartyWall_WF2`: u -0.48..0.09, v 3.68..8.03, top 11.08, 0.77 m above our main roof (10.31).
  - `M_PartyWall_WR`: u -0.42..0.09, v 15.36..28.45, top 7.40. That is 0.56 m above our kitchen roof (6.84), and it
    runs 2.3 m north of our rear wall (v 26.15).
  - `F_S_skin` (Chipotle), MAT_BrickRed faces at u -0.50..0.06, v -0.04, Z 2.57..8.75. This is the brick strip that
    was made to face a set-back procedural Pepper Space.
  - World: the front corner of the strip is about (-223.7, -49.5). Renders: `st_front.png` and `st_far.png` show a
    brick-red block 0.56 m wide and 0.68 m tall on our parapet at the east end. `party_e.png` shows a 0.6 m white wall
    running back over the front roof. `air_se.png` / `diag_w_up.png` show the raised piece on the main roof.
- **Evidence:** pano `mpxxY…` (Nov 2024), zoomed on the parapet. Pepper Space's white-panel parapet and its dark
  coping run right up to Chipotle's dark grey west siding, with nothing above them. There is no brick, and no white box
  on the roof (Google 3D heading 0). Chipotle's own NOTES say to remove the filler if Pepper Space becomes a hero.
- **Fix (Chipotle lane or integrator, in `blender/reference/forbes_4611_chipotle/src/`, not this lane):**
  - (a) In `massing.py`, delete the `M_PartyWall_WF`, `M_PartyWall_WF2` and `M_PartyWall_WR` prisms. In `facades.py`,
    delete the step that re-materials them (`for _nm in ("M_PartyWall_WF", "M_PartyWall_WF2")`, defects 1/2 of
    Chipotle's review), and drop the brick faces of `F_S_skin` west of u 0.06.
  - (b) The west skins `F_WF_skin` / `F_WR_skin` at u 0.06 now start at the filler tops (8.75, 11.08, 7.40). Carry them
    down to Z_BASE over the whole length, in the same materials (white panel over v -0.08..2.10, dark siding behind).
    That closes the faces above our roof lines (8.02 / 6.76 / 9.90–10.31 / 9.06 / 6.84) and the exposed wall north of
    our rear wall (v 26.15..28.45, to grade 5.3–5.7). Below our roofs they sit 3 cm inside our massing (our east face is
    u 0.09), so they stay hidden.
  - (c) Re-run Chipotle's `hero.mjs verify`, `export` and `pack`, and commit it in the same integration as this hero.
- Without (b), removing the filler leaves Chipotle's bare massing faces above our roofs.

### MEDIUM

**2. Integration: the procedural Joseph Stern box ends about 1 m behind our front and exposes our west end.**
- **Where:** way/172661098 in `public/data/buildings.json`. Its south-east corner is G (-7.94, 0.77). Our front skin
  is at v -0.20, so from the west sidewalk you see our west return: the panel skin return, the `M_Front` side and the
  `M_Parapet_F` side at u -8.05, v -0.20..0.77, Z 2.62..8.07, about world (-231.2, -50.1) to (-231.3, -49.1).
  Renders: `st_sw.png`, `diag_w.png`. It shows as a stepped white return about 1 m deep and 5 m tall.
- **Evidence:** pano `mpxxY…` and the Google 3D heading-0 oblique. Stern's (Jewish University Center) facade meets
  Pepper Space's front flush. NOTES counts 7 lidar-only cells on Stern's real front about 1 m south of its OSM edge, and
  the craig_428_starbucks review (defect 2b) found the same notch at the Starbucks end.
- **Fix:** nothing in this model, because the return is clad and correct for our own extent. `data/overrides.json`
  cannot move a footprint, so the fix is a Stern footprint correction or a Stern hero. Record it in the integration
  notes. If it is judged too visible before then, the export pass could clad the exposed part of the return
  (v -0.20..0.77) in a neutral beige masonry so that it reads as Stern's flank. That is optional.

### LOW

**3. The regular vertical panel joints across the sign band are missing.**
- **Where:** `F_S_detail` joints. The model has v-joints only at u -7.47, -3.00 and -0.62.
- **Evidence:** pano `mpxxY…` at fov ~44. Thin vertical joints run from the storefront head (6.03) to the coping
  (8.02) at about u -6.64, -5.32, -4.00 and -2.68, ±0.2 m (every ~1.3 m), partly behind the sign cabinet. The
  stronger joint just east of the sign is the -2.68 one. East of it, the panel field to the east pier is plain.
- **Fix (`src/facades.py`, `joints(S, …)`):** add `('v', su(u), Z_SFH, PF)` for u in (-6.64, -5.32, -4.00). Move the
  -3.00 joint to about -2.70 if the photo's spacing holds. Above the head the joints are hidden where the cabinet
  covers them. This is optional at sim distance.

**4. Coplanar strip with Chipotle's rear coping on the SE lower roof.**
- **Where:** our `M_Upper_SE3` roof (Z 9.06) and Chipotle's `F_Roofs` up-facing coping top at Z 9.06, over
  u 0.03..0.09, v 15.42..20.35 (0.26 m², `audit.txt` "vs CHIPOTLE (same)"). It z-fights in aerial views.
- **Fix:** lower `SE_PROFILE`'s last two points by 0.02 m (9.06 → 9.04) in `src/massing.py`, within the lidar fit.
  Alternatively, stop `M_Upper_SE3` at u 0.02 on that span.

**5. `M_RoofCurb` shares its south face with the exposed lip of `M_Upper_Main`.**
- **Where:** v 5.30, u -6.60..-2.40, Z 10.22..10.32 (0.43 m², `MAT_MetalGrey` against `MAT_PaintedMasonry`), where
  the slope strip (10.22) meets the main roof (10.31). It flickers when seen from above the slope.
- **Fix (`src/massing.py`):** start the curb at v 5.32, or let it overhang to v 5.28.

**6. `SIGN_2` sits 4 mm in front of the transom glass.**
- **Where:** `SIGN_2` at v -0.044 against the glass at v -0.040, u -7.30..-6.86, Z 5.48..5.72. At distance this
  risks z-fighting under the drawn text. It also uses `MAT_GlassDark`, so night lighting treats it as glazing.
- **Fix:** move it to v -0.05 (1 cm proud). Keeping the glass material is fine, because it is on glass.

**7. Integration check: the procedural Pepper Space has two auto parts.**
- **Where:** `public/data/buildings.json` way/172658860 has `#auto0` (top 8.78) and `#auto1` (top 11.11). After
  `build_buildings.py`, confirm that both parts are gone and the hero `model` replaces the whole building. If they
  stayed, they would poke above our roofs (8.78 over the front roof, 11.11 over the main roof).
- **Fix:** none expected (the manifest replaces by OSM id). Check only.

## Notes for export / integration

- `--accept-iou` waiver: use the NOTES.md text unchanged. It is verified.
- `data/signs.json` entries proposed in NOTES.md (white sans-bold for `SIGN_1`, white sans for `SIGN_2`) are right
  for the photo.
- Walk-in check: start at world (-230.24, -51.50) and hold KeyW north. The collider should stop the player at the
  door leaf (v -0.09..-0.04) after a 0–2 cm threshold.
- Landscape hand-off (the vault grate, the utility pole with the no-parking sign at the party line, the street tree
  near Stern) is in NOTES.md and matches the pano.

## Fixes after review (export pass, 2026-12-13)

All fixes are scripted in `src/massing.py` / `src/facades.py` (pre-fix copies: `src/*_preexport.py.bak`); rebuilt with
`blender -b blender/forbes_4609.blend --python blender/reference/forbes_4609/src/facades.py` (re-execs massing, box UVs
on all 30 meshes, 1 unit = 1 m).

1. **HIGH, Chipotle's party-wall filler inside Pepper Space: not fixable in this lane, left OPEN for integration.**
   The geometry is in `forbes_4611_chipotle` (blend and src), which this lane may not edit. The integrator (or a
   Chipotle re-export lane) must apply the review's fix (a)-(c) in `blender/reference/forbes_4611_chipotle/src/`
   (delete `M_PartyWall_WF/WF2/WR`, drop the re-material step and the brick `F_S_skin` faces west of u 0.06, carry
   `F_WF_skin` / `F_WR_skin` down to Z_BASE), re-verify / export / pack Chipotle, and commit both heroes together.
   Until then the brick block and the white filler wall show above Pepper Space's parapet and roofs.
2. **MEDIUM, Stern notch: mitigated.** The white west skin return is replaced by `F_SW_return`, a `MAT_BuffBrick` panel
   2 cm west of u -8.05 over v -0.20..0.80 (3 cm into the procedural Stern box), Z 2.62..8.07. It hides the M_Front /
   M_Parapet_F sides and the coping end, so the 1 m step reads as Stern's masonry flank. The real fix (Stern footprint
   or a Stern hero) stays an integration note. Check render: `renders/export/st_sw.png`.
3. **LOW, panel joints: fixed.** v-joints added at u -6.64, -5.32, -4.00 (broken around the sign cabinet), and the
   -3.00 joint moved to -2.70 (full height). `renders/export/st_up.png`.
4. **LOW, SE roof coplanar with Chipotle's coping: fixed.** `SE_PROFILE` last two points 9.06 -> 9.04.
5. **LOW, roof curb coplanar with the main roof lip: fixed.** `M_RoofCurb` starts at v 5.32.
6. **LOW, SIGN_2 4 mm off the glass: fixed.** Now 1 cm proud (v -0.050).
7. **LOW, procedural auto parts: check only.** `way/172658860#auto0/#auto1` are parts of this hero's own OSM id, so
   the manifest replaces them; no other OSM part lies inside the footprint (`hideProcedural` = []). Confirm after
   `build_buildings.py`.

Re-run after fixes:
- `hero.mjs verify --accept-iou "<NOTES waiver>"`: ok, roof median 0.042 m, p95 0.416 m, model-only 0, tolerant IoU
  0.4161 (waived; target miss explained by `lidar_only.py`, unchanged footprint).
- `hero.mjs stats`: 830 tris in Blender, shadow 244, collider 680 (no collapse).
- export + `pack --glass-id`: `public/models/forbes_4609.glb`, 50.5 kB, 8 meshes / 8 primitives, 812 tris,
  8 visual materials (MAT_BuffBrick added), glassId open 2, `pack.json` ok.
- Manifest `data/heroes/forbes_4609.json` written with cmu false, 3 viewpoints, OSM source and the integration note.
