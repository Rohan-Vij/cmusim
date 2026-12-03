# Pi Kappa Alpha house (Greek Quad, 1063 Morewood Ave), `greek_house_27630030`, OSM way/27630030

Massing pass notes for the facade pass. Script: `src/massing.py` (re-runnable, rebuilds `GREEK_HOUSE_27630030_MASSING`,
runs the lidar check, saves). Lidar-only classifier: `src/lidar_only.py` (`cd pipeline && uv run python
../blender/reference/greek_house_27630030/src/lidar_only.py [-v]`). Points in grid G: `src/_uv.npy` (u, v, z).

## Identity

- OSM tags this way `addr:housenumber 1063, Morewood Avenue`. CMU's "Polling Locations by Housing Address, Fall 2024"
  list gives **Pi Kappa Alpha at 1063 Morewood Ave** (and Kappa Kappa Gamma at 1065). Google Maps pins
  "Pi Kappa Alpha Beta Sigma" on this roof (seen from the N oblique, over the N half). Manifest name: **Pi Kappa Alpha
  House**.
- Built 1970: Kappa Sigma's chapter history says its house at 1063 Morewood Ave in the Fraternity Quadrangle was
  "completed in March 1970". Kappa Sigma no longer holds it.
- **Uncertainty: one or two houses.** The building is two blocks with different roof levels (S block 28.57, N block
  29.52), joined at v 183.4, and a Street View pano at the SE door is tagged "1065 Morewood Pl". The S block may be
  1065 (Kappa Kappa Gamma) with Pi Kappa Alpha in the N block. Street View of the E (Morewood Pl) face is
  privacy-blurred over the S block's entrance, so no letters were readable (Nov 2020). The W (Quad) side has no
  Street View. If letters are found in the facade pass, put them on `SIGN_*` panels and fix the name.
- No architect found. It is the same 1970-era family as the other Quad houses: red-brown brick, flat roofs, narrow
  full-height window slots, punched windows with AC sleeves.

## Frame

Grid G, rotated -23.6 deg from world (the same grid as greek_house_27630033 / 31; edge-gradient fit of this roof
outline gives 66.4 deg = -23.6 mod 90): `u = x cos + y sin`, `v = -x sin + y cos`; `x = u cos - v sin`,
`y = u sin + v cos` (cos 0.91636, sin -0.40035). +u = ESE (toward Morewood Pl), +v = NNE (up the Quad). The OSM
outline is roughly right but misses the bays and annexes and is 1-3 m off on several edges; the lidar wall returns are clean.

## Plan (wall faces, grid G; faces ~0.1-0.15 m outside the last roof return)

| Part | Object | u | v | Top z | Notes |
|---|---|---|---|---|---|
| S block | `M_Body_S` | 282.65 - 304.95 | 162.65 - 172.6 | 28.57 flat | W face steps from 282.65 to 284.8 at v 168.6; SW corner cut back to v 163.35 for u < 285; E part S face 162.85 |
| S block NE wing | `M_Body_S` | 294.35 - 304.1 | 172.55 - 183.4 | 28.57 flat | E face 304.1 (0.85 m behind the S block's E face) |
| N block | `M_Body_N` | 291.25 - 301.25 | 183.4 / 185.1 - 205.15 | 29.52 flat | SW corner cut: S face 185.1 for u < 295.3; W face 288.35 for v 194.8-198.9 (meets the NW bay) |
| NW wing | `M_Body_N` | 278.3 - 291.25 | 198.9 - 204.25 | 29.52 flat | N face 0.9 m behind the N block's (step at u 291.25) |
| S bay | `M_Shed_S` | 292.3 - 300.1 | 161.35 - 166.8 | 31.43 (S) to 29.52 (N) | projects 1.3 m S of the S face |
| centre bay | `M_Shed_C` | 292.85 - 298.7 | 175.5 - 183.4 | 31.5 (W) to 29.4 (E) | projects 1.5 m W of the NE wing's W face into the courtyard |
| NW bay | `M_Shed_NW` | 280.25 - 288.35 | 193.9 - 198.9 | 32.17 (S) to 30.4 (N) | against the NW wing's S face, opens S onto the courtyard |
| NE bay | `M_Shed_NE` | 297.0 - 302.6 | 192.5 - 200.1 | 32.39 (E) to 30.6 (W) | projects 1.35 m E of the N block's E face, toward Morewood Pl |
| E annex | `M_Annex_E` | 302.6 - 304.95 | 192.6 - 200.0 | 24.11 flat | one storey, against the NE bay |
| NE annex | `M_Annex_NE` | 301.25 - 303.65 | 200.0 - 205.3 | 24.47 flat | one storey, N end of the E face (Street View: brick with a steel door) |
| SE lean-to | `M_Annex_SE` | 304.95 - 307.0 | 163.4 - 167.9 | 22.85 (wall) to 22.05 (E) | metal lean-to roof falling E (Street View: low sloped metal roof by the SE doors) |
| S canopies | `M_Canopy_S1`, `M_Canopy_S2` | 292.3 - 298.6 / 300.4 - 305.0 | 159.3 - 161.35 / 159.95 - 162.85 | 23.18 / 23.34 | 0.3 m slabs; see Uncertainties |

Brick stacks (chimneys or stair shafts), grade to top, 0.9 m above the roof they sit on:

| Object | u | v | Top z |
|---|---|---|---|
| `M_Stack_S` | 286.7 - 290.7 | 161.95 - 163.0 | 29.45 (straddles the S face, 0.7 m proud) |
| `M_Stack_N` | 286.7 - 290.7 | 172.2 - 173.45 | 29.45 (straddles the S block's N face, mirror of `M_Stack_S`) |
| `M_Stack_N2` | 293.3 - 294.35 | 172.0 - 174.2 | 29.45 (inside corner of the NE wing) |
| `M_Stack_E2` | 303.6 - 305.0 | 176.8 - 180.9 | 29.50 (NE wing E face, 0.9 m proud) |
| `M_Stack_W` | 290.15 - 291.6 | 187.4 - 190.5 | 30.40 (N block W face, 1.1 m proud) |
| `M_Stack_E` | 300.6 - 302.1 | 187.4 - 191.0 | 30.40 (N block E face, 0.85 m proud) |
| `M_Stack_SW` | 289.5 - 291.6 | 192.7 - 194.85 | 30.40 (between the NW bay and the N block) |

World points: S block SW (282.65, 163.35) = (324.41, 36.53); S block SE (304.95, 162.85) = (344.64, 27.14); N block NE
(301.25, 205.15) = (358.19, 67.39); NW wing NW (278.3, 204.25) = (336.80, 75.75); S bay S face centre = (336.02, 29.27);
NE bay E face centre = (355.88, 58.74); SE lean-to centre = (346.70, 29.24).

## Heights

- Grade (DEM): 19.3-19.6 along the S face (walk to Forbes), 19.5-20.6 along the E face (Morewood Pl rises N),
  18.5-18.8 W of the S block and 18.2 W of the NW wing (Quad lawn), 18.2-20.6 along the N face. Massing base z 17.92
  (lowest ring cell 18.22 minus 0.3).
- Flat roofs (plane fits, median |res| <= 0.02 m): S block 28.57, N block 29.52. No coping step was resolvable (edge
  returns sit at the roof level); the facade pass can add a thin metal coping.
- Shed roofs: all four pitch at 0.353-0.355 rise/run (19.5 deg), each fitted on 390-580 smooth returns with median
  |res| 0.012-0.020 m. The fitted planes are the tops of the `M_Shed_*` boxes:
  S `z = -0.0052u - 0.3528v + 89.91`, centre `z = -0.3549u + 0.0048v + 134.53`, NW `z = -0.0068u - 0.3548v + 102.87`,
  NE `z = 0.3541u - 0.0027v - 74.24`.
- Storeys: three above grade in both blocks (S block 19.5 -> 28.57, N block 20.5 -> 29.52, about 3.0 m each), the N
  block about 0.95 m higher: a split level at the v 183.4 join. The W side shows an exposed lower level where the lawn
  drops to 18.2-18.8 (NW wing W face is about 11 m tall). The S canopies (23.2-23.3) sit at about the second-floor level.

## Elevations (Google 3D obliques N / NW / W / SW / S and Street View Nov 2020 from Morewood Pl)

- **Material**: red-brown face brick everywhere (`MAT_BrickRed`); light grey membrane on the flat roofs
  (`MAT_RoofMembrane`); the shed roofs read pale grey and smooth in the top-down (`MAT_MetalRoof`, probably standing-seam
  or membrane over a sloped deck).
- **Bays**: each shed bay has a deep dark recess under its high eave: slatted / screened balconies or sun porches
  (Google 3D from the S and W shows dark horizontal slats on the S bay's S face and the NW bay's S face). Model them as
  recessed porch openings with dark timber slats in the facade pass.
- **E face (Morewood Pl)**: tall blank brick planes stepping in and out, with narrow full-height window slots (stair
  windows) and punched windows with through-wall AC units; a light precast band runs across the S block's E face near
  the top. A brick one-storey annex with a steel door at the N end (`M_Annex_NE` / `M_Annex_E`), AC condensers and a
  fenced service yard between v 184 and 192 (not modelled, 2.3-3.8 m), double steel doors near the S end beside the
  metal lean-to (`M_Annex_SE`), dumpsters on the street side.
- **S face**: brick with the S bay projecting in the middle; trees screen it from the walk.
- **W side (Quad)**: an open courtyard (u 281-291, v 174-193) between the S block's W part, the centre bay and the
  NW bay; a patio with umbrella tables sits SW of the S block on the Quad lawn (landscape).
- **Entrances**: double steel doors on the E face near the S end (Street View, "1065 Morewood Pl" pano) and the N
  annex door; the main entrances are probably off the W courtyard. Not confirmed.

## Lidar check (hero/verify.json)

- `roof_residual_median_abs` 0.03, `p95` 0.20, `cells_model_only_beyond_1m` 0, `iou_lidar_tolerant` 0.78, waived with
  `--accept-iou` (reason in verify.json). Triangles: 288 (massing, 18 objects).
- The 266 lidar-only cells (`src/lidar_only.py -v` lists each one, with a per-side summary): 180 rough tree-crown cells
  (90 under the big Quad tree W of the house, u 268-284, crown to z 34+; 48 in the N trees; 18 in the courtyard tree;
  15 S; 9 E), 33 flat-topped crown cells (the W tree's dome falling smoothly from 28.9 to 23 m at u 275-281, v 164-175;
  the SE tree at u 306-309, v 158-160; the N tree at u 296-302, v 206-210; a 4-5 m flat patch S of the S walk at u
  289-292.5, v 157-158.3), 24 low flat cells (the E service yard u 303-308, v 186-191, hedges W and N), 13 low
  vegetation, 15 DSM-only, 1 neighbour.
- Worst roof cells (DSM 0.2-1.2 m over the model) are the step lines between the 28.57 and 29.52 roofs and the shed
  eaves: DSM max-surface smear, not missing geometry.

## Uncertainties

- **S canopies** (`M_Canopy_S1/S2`): flat, smooth returns 3.7 m above the walk along the S face; trees hide them in
  every 3D view. They may be porch roofs over S doors, second-floor balconies, or the tops of low walls. The facade pass
  should confirm with Street View from the Forbes Ave walk; drop them if they are tree undersides.
- **House identity** (one house or two, see Identity).
- The W courtyard has a small low thing at u 288-291, v 180-186 (3.3-3.9 m, few points): perhaps an entrance canopy or
  vestibule off the centre bay. Not modelled.

## Not modelled / for later passes

- Trees: the big Quad tree W (its crown overhangs the NW wing and the S block's W end), the courtyard tree, the N, SE and
  E trees. At integration `tree_hero_clash.py --hero greek_house_27630030 --fix`.
- E service yard fence and AC condensers, the Quad patio furniture, dumpsters (landscape).
- Roof vents and small skylights (light boxes in the top-down: a few on each flat roof).

## Sources

- Google Maps 3D obliques (headings 0, 45, 90, 135, 180, top-down) and Street View Nov 2020 from Morewood Pl
  (headings 200-320): reference only, nothing saved.
- CMU Polling Locations by Housing Address, Fall 2024:
  https://www.cmu.edu/student-affairs/celd/voter-resources/polling-locations-by-housing-address.pdf
- CMU Greek Quad (12 house addresses incl. 1063 and 1065 Morewood Ave):
  https://www.cmu.edu/housing/our-communities/greek-housing/greek-quad.html
- Kappa Sigma Delta Alpha chapter history (house at 1063 Morewood Ave completed March 1970):
  https://www.andrew.cmu.edu/user/kapsig/DAhistory.htm

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/greek_house_27630030.blend --python blender/reference/greek_house_27630030/src/facades.py`
(re-execs `massing.py`, rebuilds every other child collection, box UVs 1 unit = 1 m, lidar check, saves).

- **Method**: every vertical face of every massing volume is clipped against the others; each exposed band gets a brick
  skin 0.10 m proud of the massing with recessed openings (0.08 m reveal), so the massing stays the shadow / collider
  source and the roof fit is unchanged. Collections: `_FACADE_E/S/W/N` (skins, collide), `_WINDOW_DETAIL` (frames, AC
  units, slats, lamps, `cm_collide = 0`), `_ROOFS` (`F_Coping`: metal coping / shed fascias), `_ROOF_DETAIL` (stack caps,
  hatch, vents, skylights, canopy fascia and posts, `cm_collide = 0`).
- **E face (Morewood Pl, Street View Nov 2020)**, hand-placed: S block two grey steel doors with wall packs and a
  galvanised exhaust hood, two small windows; NE wing precast band with a ribbon window under it and a steel door; the
  E2 stair stack with two full-height bronze-framed slots; the N block two full-height slots with window AC units and a
  projecting box pane; the NE bay two rows of windows, a precast slab band and the recessed porch; the E annex in
  board-formed concrete; the NE annex steel door and N louvre; the SE plant room louvres; the red-stained board lean-to
  with grey steel double doors (E) and a light door (N); a timber shed N of the NE annex (under the N crown, sized from
  the pano).
- **Shed bays**: recessed top-storey porch under each high eave, screened with horizontal slats (dark on the S and
  centre bays, light on the NW bay, Google 3D). The S bay has a glazed double door under the flat S canopy (`M_Canopy_S1`,
  fascia + two posts). The N block's short S face into the courtyard has a glazed double door (assumed main entrance).
- **Faces no view reached** (S, W, N, courtyard; trees): the house's window rhythm (`auto_windows`): 1.2 m two-pane
  sliders on the three storey rows (S block sills 20.45 / 23.45 / 26.45, N block +0.95), about every third with a
  window AC unit; a lower-level row (19.05-19.95) where the Quad lawn drops below 19 on the NW wing. Windows whose
  local grade (max over the window +0.2 m, 0.6 m out) is within 0.30 m of the sill are skipped.
- **Lettering**: none readable in any view (E face Street View privacy-blurred over the S block entrance; no Street View on
  the W / Quad side; Google Maps place photos show only the service drive). No `SIGN_*` panels. If letters are found
  later, add a flat `SIGN_<n>` panel with `text` (runtime draws real font glyphs), never stroked geometry.
- **Identity**: duplex like 27630031 (1069 / 1071). CMU Polling Locations Fall 2024 lists Pi Kappa Alpha at 1063 and
  Kappa Kappa Gamma at 1065 Morewood Ave; Google Maps "Pi Kappa Alpha Beta Sigma" (1063 Morewood Ave) pins at
  40.44560, -79.94140 (over the N block); the Street View pano at the S block's SE door is tagged "1065 Morewood Pl".
  Manifest name: **Pi Kappa Alpha & Kappa Kappa Gamma (Greek Quad)** (N block 1063 PiKA, S block 1065 KKG; the split by
  block is inferred, not signed).
- Result: 6,866 triangles, 8 materials (`MAT_BrickRed`, `MAT_Concrete`, `MAT_DarkBronze`, `MAT_GlassDark`,
  `MAT_MetalPanel`, `MAT_MetalRoof`, `MAT_RoofMembrane`, `MAT_WhitePanel`); lidar unchanged (roof median 0.03, p95 0.20,
  IoU tolerant 0.80 waived, 0 model-only cells).

## Export pass (fixes after the independent review)

See REVIEW.md "Fixes after review": brick pier `M_Pier_E` between the 1065 doors (hood on it), lean-to with one light
E door and a blank N face, NE-wing door moved to the corner on the N block's E face, courtyard door raised onto a landing,
`SIGN_1` "1065" address plate. 6,892 packed tris, 236.6 KB, 8 meshes.
