# Starbucks, 428 South Craig Street (`craig_428_starbucks`, OSM way/1306720931): independent review

Review pass 3, 2026-12-13. I did not build this model and I changed nothing in it. The .blend was never saved: every
probe and render ran in Blender `-b` from scripts with no `save_mainfile`. Scripts and output are in `renders/review/`:
- `audit.py` → `audit.txt`. It covers:
  - per-object bounds in grid G, materials, `cm_collide`, `text`, and massing closure and volume;
  - coplanar same- and opposite-facing overlaps inside the model, and against `CRAIG_417` (appended in memory);
  - `REF_terrain` along both fronts and at the door, and the undersides of the skins against the terrain;
  - rays toward the door through the render colliders, and the same through `COLLIDER_CRAIG_428_STARBUCKS`, which is
    built in memory with `kit/proxies.build_all` (as `hero.py stats` does) and removed afterwards;
  - the profile of both fronts per height, the top-of-model profile, and roof items against the roof surface;
  - top-of-everything and horizontal rays across the split with craig_417, and any vertices that cross it;
  - our vertices inside the procedural Stern (way/172661098) and Starbucks boxes in `public/data/buildings.json`.
- `multi.py` renders in WORKBENCH (back-face culling, cavity, shadows). REF is hidden except the terrain, and
  craig_417 is appended for context. Views:
  - aerial: `top`, `obl000`–`obl315` (0 = from the north), `air_sw`, `air_se`, `roof`, `rear`;
  - street: `st_corner` (across the intersection), `st_forbes` (the Forbes pano spot), `st_forbes_e`, `st_craig`
    (the Craig pano spot), `st_craig_n`, `st_door`, `st_split`, `split_up`, `st_up`.
- `verify.log` / `stats.log`: `hero.mjs verify` and `hero.mjs stats`, re-run. The numbers match NOTES.md
  (`verify_facadepass.json` is the facade pass's copy).

Every render and the one Chrome session held a `render-lock.mjs` slot (owner `craig_428_starbucks`), released afterwards.

Frame: grid G from NOTES.md, origin (-266.0, -8.75), TH 5.0°, +u east, +v north, Craig front u 1.40, Forbes face
v = -42.65 - 0.049 u, split v -32.30 (ours -32.31), rear u 16.05. `CRAIG_428_STARBUCKS` has 14 mesh objects, 3,922 tris,
10 materials and signs `SIGN_1`, `SIGN_2`.

Evidence. Google imagery was viewed only; nothing was saved or traced:
- Street View Sep 2026, pano `1xg10…` (SW corner of Forbes / S Craig, across the intersection), heading 40, fov 90 and
  fov 35, with zooms on the ground floor and the upper floors of both fronts.
- Street View Sep 2026, pano `uVCRK…` (west kerb of S Craig, the facade pass's pano), heading 90, fov 80.
- Street View Nov 2024, pano `0IFZ…` (south kerb of Forbes in front of the east bays), heading 10, fov 80: the east
  bays, bulkheads and the junction with the Jewish University Center (Stern Building).
- Google Maps satellite / 3D top-down at 40 m: the roof. I did not get a set of 8 Google 3D obliques (the 3D camera
  URL would not hold the position). The rear is buried against Stern, the top-down shows a bare membrane, and the lidar
  fixes the roof to 6 cm, so the street panos plus the top-down settle the massing.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median abs 0.064 m, p95 0.132 m, bias -0.064, 0 model-only cells, model max Z 18.76 against a DSM max of 18.75. The two worst cells (-260, -48) and (-260, -46) are G (2.6, -39.6) / (2.7, -37.6), just inside the west parapet: parapet-edge smear. The IoU gate miss (0.5553) is the ring of neighbours; `src/_audit.json` puts every lidar-only cell on craig_417's part of the block, the Stern Building, cornice smear or buses / street trees, and none inside our extent. **The waiver is justified.** The front line, cornice (0.85 m), parapet tops and rear line match craig_417's to the centimetre. |
| Massing | 5 | One closed prism with the roof rising toward Forbes, both cornices, three parapets. All 6 solids are closed with positive volume. The roof meets 417's plane at the split with no step (17.49 / 17.489 at u 5). The Google top-down shows a bare light membrane on this part, with the parapet along Forbes and Craig and the cornice stopping at Stern: no units, as modelled. |
| West front (S Craig St) | 4 | Matches pano `uVCRK…` bay for bay: the wide split pier where 417's black railing stops, Starbucks window 1, a slim post, window 2 (low bulkheads, counter seating behind), a pier, the narrow dark window with posters, the red-brown wood glazed door with its transom, and the corner pier. Leaded transoms over the bays, the dark STARBUCKS COFFEE band from over the split pier to over the door. Upper floors: one pair of 2 × 3-light windows per floor, grey panels under the 3rd-floor pair, SW corner quoins. Small misses: the wall lamp on the split pier, and the transom glass pattern (defect 3). |
| South front (Forbes Ave) | 4 | Four bays with the wide pier between bays 2 and 3, tall cream bulkheads (in pano `0IFZ…` the bulkhead under bay 3 is about 0.7 of the glass height, so 1.4–1.5 m; the model has 1.5 m), leaded transoms, the sign over the west two thirds, four windows per floor grouped 2 + 2, grey panels, SW and SE quoins, the modillion cornice to the Stern end. Against it: the **rusticated quoin strip in the middle of the upper floors**, between windows 2 and 3, is missing (defect 1). |
| East / rear | 4 | Only the rear parapet shows over Stern, with a metal coping. That is correct. The procedural Stern box will stand on our rear strip and leave a notch at the Forbes corner (defect 2). |
| Roofs | 4 | Membrane surface within 6 cm of the lidar, stone copings on the street parapets, metal rear coping, base flashing up all three parapets. Against it: craig_417's south flashing stands as a 0.30 m curb across the shared roof at the split, and the rear parapets of the two models leave a 0.30 m notch (both hand-offs, defect 6). |
| Entrances & street | 5 | The only public door is the Craig door, v -40.35..-41.45, right by the SW corner pier, as in both Sep 2026 panos. Sill 3.957 against a walk of 3.925–3.94 across the door, so the riser is 2–3 cm. The door sits 0.26 m behind the pier faces. In the in-memory collider, rays toward the door at 0.15–1.2 m above the walk first hit the door frame / leaf at u 1.30–1.36; nothing collides on the walk (u ≤ 1.05) along either front. No door on Forbes, which is right: all four Forbes bays are shop windows in both panos. |
| Ground contact | 5 | Every skin, pier and plinth runs down to Z_BASE 3.07, below every terrain cell along both fronts (Craig 3.79–4.12, Forbes 3.42–3.82). The door threshold is 3 cm over the walk. Nothing floats and nothing is buried. |
| Model quality (web) | 4 | 3,922 / 60k tris. SHADOW 72 / 3k, COLLIDER 2,174 / 16k. 10 shared material names (same values as 417), glass is `MAT_GlassDark` / `MAT_GlassLeaded`, double-sided. Detail and signs are `cm_collide = 0`, there are no zero-area faces, 0 same-facing and one 0.006 m² opposite-facing overlap against craig_417, and no vertex crosses the split either way. Against it: duplicate same-material cap faces in the skins (defect 4), and a 1 mm open seam at the split (defect 5). |
| Signs | 4 | `SIGN_1` (Craig) and `SIGN_2` (Forbes) are both "STARBUCKS COFFEE", confirmed in the panos, placed right: Craig from over the split pier to over the door, Forbes over the west two thirds. Each is a 10-tri box with `text` and its largest face outward. No logo artwork. The white-on-dark style needs a `data/signs.json` entry at integrate (defect 6). |

## Lidar metrics (re-run)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.064 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.132 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | 0.5553 | ≥ 0.95 gate ✘ (waiver), ≥ 0.97 target ✘ |
| iou_osm | 0.5587 | |
| cells_lidar_only_beyond_1m | 185 | explained (craig_417's part, Stern Building, cornice smear, buses, street tree) |
| cells_model_only_beyond_1m | 0 | 0 ✔ |

The bias (-0.064) comes from pinning the roof to 417's plane along the split, which NOTES explains. Accepted.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The Forbes upper floors are missing the rusticated quoin strip between windows 2 and 3.**
- **Where:** `F_S_skin` / `FACADE_S`, the plain painted-brick wall between the 2nd and 3rd upper-window columns
  (u 7.35..9.21), Z_ENT2 (9.90) to Z_CORN0 (17.14), above the wide ground-floor pier (u 7.28..9.00). World around
  (-254.6, -50.95) to (-253.7, -50.9). In `st_forbes.png` and `st_corner.png` this wall is blank.
- **Evidence:** pano `1xg10…` (Sep 2026), heading 40, fov 35, zoom on the upper floors. A vertical strip of alternating
  long / short rusticated blocks runs from the entablature to the cornice between the second and third windows,
  the same kind as the SW and SE corner quoins and as craig_417's two mid strips on S Craig. It splits the four
  windows into the 2 + 2 groups. It sits slightly right of the gap's centre in the image, so about over the middle of
  the wide pier.
- **Fix (`src/facades.py`):** after the SW / SE `quoins(S, ...)` calls, add a mid strip of 0.95–1.0 m long blocks
  alternating with ~0.70 m short ones, centred on u ≈ 8.14 (for example long u 7.66..8.62, short u 7.79..8.49),
  0.04 m proud of the skin, with 0.04 m joints, from Z_ENT2 to Z_CORN0. Reuse craig_417's "mid" strip code
  (`QUOINS` kind `"mid"` in `blender/reference/craig_417/src/facades.py`) so the two halves read the same. Keep it clear of
  the window trims (window 2 ends u 7.35, window 3 starts u 9.21).

**2. Integration: the procedural Joseph Stern box stands on our rear strip and leaves a notch at the Forbes corner.**
- **Where:** `public/data/buildings.json` way/172661098 (procedural, one flat top at 18.53). Its west edge runs from
  G (14.87, -32.3) to (14.2, -41.3), world (-248.37, -39.63) to (-248.25, -48.66), and its south edge from there east.
  `audit.txt` lists `M_Main`, `M_Parapet_E` and `F_Roofs` vertices inside it.
  - **(a)** Along our whole rear, u 14.2..16.05, v -32.3..-41.5, its top is 0.6–1.2 m above our roof (17.3–17.7) and
    our rear parapet (17.96). A 9 m grey wall stands on our roof. It is hidden from the sidewalks by our 18.70 m street
    parapets but shows in every aerial and from upper floors. craig_417 has the same problem along its rear.
  - **(b)** Its south face is at v ≈ -41.5 at u 16.05, about 1.9 m behind our Forbes face (-43.44). That leaves our
    plain east wall (`M_Main`, u 16.05, v -41.5..-43.44, world (-246.39, -48.69)..(-246.23, -50.63)), the east end of
    the cornice and the east pier return exposed to someone walking west along Forbes. In pano `0IFZ…`, the Jewish
    University Center's beige brick front meets our east pier flush or slightly forward (its west side wall shows), so
    the real corner has no notch.
- **Fix (integrate step, shared file, not this lane):** (a) add
  `"way/172661098": {"height": 14.2, "note": "Stern roof DSM 16.0-17.2 (craig_417 / craig_428 reviews); lidar p-high caught rooftop units"}`
  to `data/overrides.json`, as the craig_417 review proposed. That gives a top of about 17.0 m, below our roof, so the
  overlap hides inside our volume. (b) can only be closed by a Stern footprint fix or a Stern hero later. Nothing in
  this model needs to change. If the export pass wants to soften (b), it can carry the Forbes skin colour and the
  cornice end return round onto the first ~2 m of the east wall, but that is optional.

### LOW

**3. The leaded transoms read as one flat yellow-ochre colour. The panos show pale clear glass with a green garland.**
- **Where:** `MAT_GlassLeaded` (diffuse 0.44, 0.40, 0.24) on all six transom bands in `F_W_skin` / `F_S_skin`, Z 7.55..8.45.
- **Evidence:** panos `0IFZ…` and `uVCRK…`: light grey-green glass with dark leading and a green garland / swag motif
  in each light.
- **Fix (optional):** tint the material a pale grey-green, e.g. (0.42, 0.46, 0.40). It shares its name with craig_417's
  material, and the runtime merges by name and colour, so change both lanes together or leave it. The garland pattern
  is not needed at sim distance.

**4. Duplicate same-material cap faces in the skins.**
- **Where:** `audit.txt` (coplanar same-facing within the model): `F_W_skin` `MAT_CastStone` down-facing pairs at
  Z 8.45 (1.50 m² and 0.61 m², about G (1.22, -37.69)) and up-facing at Z 7.55 (0.84 m², (1.29, -36.07); 0.33 m²,
  (1.29, -40.5)); `F_S_skin` the same at Z 8.45 (four pairs, 0.57–0.90 m², around (8.72, -43.26)) and Z 7.55 (five pairs
  over the bays). In `transoms()`, the "recess soffit" `rect_z(..., Z_ENT0, -1, STONE)` repeats the bottom ("D") face of
  `entablature()`'s fascia box over w GW..ENT_D. The "head band top" `rect_z(..., Z_TR0, 1, STONE)` repeats the top ("T")
  face of the head-band box drawn two lines earlier.
- **What happens:** the faces are the same material, so nothing flickers. It wastes about 40 triangles, and any later
  change of one material would show z-fighting.
- **Fix:** in `transoms()`, drop the two `rect_z` calls, or draw the head-band box with sides `"FD"` and keep the
  `rect_z` top. The fascia box's bottom face already closes the recess soffit.

**5. A 1 mm open seam at the split on the upper skin.**
- **Where:** our W skin, entablature and cornice detail start at v -32.301 (`S0 = -0.009`) and craig_417's end at
  v -32.300; neither has an end cap there. World around (-261.91, -40.82), Z 9.90..17.14. `split_up.png` shows a
  faint vertical hairline at close range.
- **Fix (optional):** set `S0 = -0.011` (v -32.299) so our open-ended skin runs 1 mm into 417's. The front faces are
  the same material in the same plane over that 1 mm, so nothing can flicker, and the hairline closes. Leave
  `M_Main`'s north face at -32.31.

**6. Hand-offs (not model defects).**
- `data/signs.json` (shared, integrate step): `SIGN_1`, `SIGN_2` white sans letters on the dark band, e.g. letters
  `#ffffff` on `#1e2a24`. Both are confirmed in the panos. No logo.
- **craig_417:** its south base flashing (`F_Roofs`, u 2.30..15.45, v -32.29..-32.15, top 17.84 against a roof of
  17.41–17.54) stands as a 0.30 m curb across the shared roof (`roof.png`, `obl225.png`). With this hero in place it
  can go. The rear parapets leave a 0.30 m notch on the roof at the split (417 inner face u 15.45, ours 15.15); either
  lane can match the other. Cosmetic, seen only from above.
- Integrate: craig_417 is already in `buildings.json` with its south 1.9 m swallowed by the procedural Starbucks
  box (its review, defect 2a). Landing this hero fixes that, so it should land soon. The IoU waiver in NOTES stands
  as written. Also add the Stern override (defect 2).
- Trees (acceptance 5): `src/_audit.json` has a street tree at the corner (dh 6–12). Run `tree_hero_clash.py --hero craig_428_starbucks`.
- Landscape: the utility pole and the signal / crossing poles at the SW corner, the planter and no-parking sign at the
  split pier, the sign pole at u ~8 on Forbes, the trash bins and two blue recycling dumpsters by the east bays.

## Uncertainties (not scored as defects)

- A quoin strip may also stand on the Craig upper floors between 417's last window (v -31.13) and our pair
  (v -35.25), over the split pier. The utility pole hides that wall in pano `1xg10…`. Check it if the export pass
  re-opens the Craig front.
- The Craig storefront sill (Z 4.80, 0.8 m over the walk) looks a little higher in pano `uVCRK…`, perhaps 1.0 m. The
  close, pitched view does not settle it to better than ±0.2 m.
- The rear wall line (u 16.05) is ±0.4 m, as NOTES says. Only the parapet shows.
- Wall lamps (on the split pier and by the door), window decals (the siren logo in the west Forbes window) and the
  interior are not modelled. That is acceptable at sim distance.

## Fixes after review (export pass, 2026-12-13)

All in `src/facades.py` (backup of the reviewed version: `src/facades_preexport.py.bak`); re-run headless, saved.

1. **Forbes mid quoin strip (medium): fixed.** New `mid_quoins()` (craig_417's QUOINS "mid" logic): long blocks
   u 7.66..8.62 alternating with short ones u 7.79..8.49, 0.04 m proud, 0.04 m joints, Z_ENT2 (9.90) to the cornice
   soffit (17.14), over the wide pier between upper windows 2 and 3. `renders/exp_forbes.png` shows the 2 + 2 split.
2. **Procedural Stern box / notch (medium): no model change, integrate step.** The fix is in shared data: add
   `"way/172661098": {"height": 14.2, ...}` to `data/overrides.json`. Carrying the Forbes skin and cornice round
   onto the east wall would project into the real Stern front, which is flush with ours, so I left it out. The note is
   in the manifest too.
3. **Transom colour (low): skipped.** `MAT_GlassLeaded` is shared by name and value with craig_417; changing one lane
   alone would split the material. Leave it, or change both together later.
4. **Duplicate cap faces (low): fixed.** `transoms()` no longer draws the recess-soffit and head-band-top `rect_z`
   faces. The fascia box bottom and the head-band box top close them. Re-running `renders/review/audit.py` finds no
   F_W_skin / F_S_skin stone pairs at Z 8.45 / 7.55; what is left are the massing-internal pairs and sub-0.01 m² trim
   touches already there before.
5. **Split hairline (low): fixed.** `S0 = -0.011`: the open-ended W skin, entablature and cornice detail run 1 mm into
   craig_417's. Audit vs CRAIG_417: 0 same-facing and 0 opposite-facing coplanar overlaps. The roofs still meet with no
   step. `renders/exp_split.png` (close, with 417) shows no seam.
6. **Hand-offs: for the integrate step** (signs.json white on #1e2a24, the craig_417 roof curb, landing soon,
   tree_hero_clash, landscape items).

UVs: box-projected on all 14 meshes (1 unit = 1 m).

**Verify** (`hero.mjs verify --accept-iou "<NOTES waiver>"`): `iou_lidar_tolerant` 0.5553 (waived), roof median
0.064 m, p95 0.132 m, 0 model-only cells, model max Z 18.76 (DSM 18.75), gate ok.
**Stats:** 4,138 tris (4,118 after pack), shadow 72, collider 2,114 (not collapsed), 10 materials, glass naming ok,
signs ok. **Pack:** 140.2 kB, 8 meshes / 10 primitives (2 are the SIGN nodes), `"ok": true`, glass-id 54 punched tris.
