# Alpha Phi house (Greek Quad, 1079 Morewood Ave), `greek_house_27630033`, OSM way/27630033

> Identity corrected in the facade pass: the house is **Alpha Phi**, not Kappa Alpha Theta (see Facades / Identity).
> The massing notes below keep their original wording.

Massing pass notes for the facade pass. Script: `src/massing.py` (re-runnable, rebuilds `GREEK_HOUSE_27630033_MASSING`,
runs the lidar check, saves). Lidar-only classifier: `src/lidar_only.py`. Points in grid G: `src/_uv.npy` (u, v, z).

## Identity

- **Kappa Alpha Theta** sorority house on CMU's Greek Quad, **1077 Morewood Ave** (Greek listing found by web search;
  Google Maps labels this roof "Kappa Alpha Theta"; the Street View pano in front of it is tagged 1079 Morewood Ave).
- Uncertainty: the Apr 2023 Street View from Morewood Ave shows stacked Greek letters (lilac / white, about 1 m tall) high on
  the W end wall near its N end. At pano resolution they read "A" over a circled letter. That fits a ΚΑΘ stack with the K
  hidden or faded (the Θ's bar is not resolvable). Before writing the sign text, check a closer pano. Use `"(...)"` note
  text if it stays unreadable.
- Neighbours: Sigma Nu S across the parking lot, Delta Delta Delta E (1071), Alpha Chi Omega SE, Alumni House further
  S on Forbes. Morewood Ave runs along the W end, Morewood Pl (the Quad's internal drive and lawn) N.
- No architect or year found in this pass. It is one of the 1960s-era flat-roofed brick Greek Quad houses (same family as
  Tri Delt and Sigma Nu next door: red brick, flat roof, punched windows with AC sleeves).

## Frame

Grid G, rotated -23.6 deg from world: `u = x cos + y sin`, `v = -x sin + y cos`; `x = u cos - v sin`, `y = u sin + v cos`
(cos 0.91636, sin -0.40035). +u = ESE (along the long S face), +v = NNE. All eight OSM edges are within 0.1 deg of this grid.
The model sits 0.5-1 m outside the OSM outline on every side (OSM is undersized / offset; the lidar wall returns are clean).

## Plan (wall faces, grid G)

| Part | u | v | Notes |
|---|---|---|---|
| main block | 227.40 - 258.80 | 119.35 - 132.05 | 31.4 x 12.7 m |
| SE projection | 254.80 - 258.80 | 118.95 - 119.35 | 0.40 m proud of the S face, full height (min-v returns 118.86-119.08 from u 255.0) |
| N wing, inner | 236.25 - 250.25 | 132.05 - 137.30 | 14.0 m wide |
| N wing, outer | 235.65 - 250.90 | 137.30 - 141.30 | 0.6-0.65 m wider on both sides; a sharp step at v 137.3 in both edges |
| N wing recess | 242.30 - 244.10 | 139.50 - 141.30 | open full height (added in the export pass, review defect 1: roof returns stop at v 139.3-139.5, none inside) |
| S chimney | 241.40 - 244.20 | 118.30 - 119.35 (cap back to 120.20) | full-height brick stack on the S face, top z 27.05 |

World corners: main SW (u 227.40, v 119.35) = (256.16, 18.33); main SE (258.80, 118.95) = (284.77, 5.39).

## Heights

- Grade: DEM 13.8 (SW, parking lot) - 14.5 (SE) along the S face; 14.1-14.5 along the W face (Morewood Ave side); 14.6
  on the N side of the main block W of the wing, but the **NW notch holds a raised deck at z 16.2** (very flat returns,
  p5-p50 16.20-16.30); 14.7-14.8 N of the wing (Morewood Pl); 15.2-16.3 E of the wing and main block (upper lawn toward Tri Delt).
  Massing base z 13.37 (lowest DEM within 1.5 m, 13.67, minus 0.3).
- Roof membrane z **25.45** over the whole plan (p10/p50/p90 25.40/25.44/25.48; the wing drains slightly, 25.42 to 25.52).
- Coping: a thin edge, modelled as a 0.30 m ring at z 25.60 (`M_Coping_00..13`; edge returns p90 25.61).
- Wing N parapet: z 25.95, v 140.80-141.30 across the whole wing (`M_Parapet_WingN`).
- Storeys (to confirm in Street View): the main entrance is probably at the deck / upper-lawn level, about z 16.2. Three floors
  at about 3.05 m (16.2 / 19.25 / 22.3, roof 25.45), plus a basement fully exposed on the S (parking lot, grade 13.8-14.5)
  and partly on the W. Google 3D from the S shows four window rows on the S face.

## Elevations (Google 3D + Street View Apr 2023)

- **Material**: red-brown face brick on all sides (`MAT_BrickRed`), light grey / white membrane roof (`MAT_RoofMembrane`), thin
  light metal coping.
- **W end (Morewood Ave)**: a tall **blank brick wall**, no windows, with the Greek letters near its N end, high up (about the
  third-floor level). There is a wall light at its NW corner and shrubs along its foot.
- **N wing W face (seen across the NW notch from Morewood Ave)**: red-brick end piers framing a **tan / beige panel infill** with
  punched windows (AC sleeves), and a narrow full-height vertical glazed strip (probably a stair) at the wing's W edge.
- **NW notch**: a raised paved **deck with white metal railings** at z 16.2 (u 222-236, v 132-145; railing tops to about z
  17.3-18.4). It reaches W past the wing toward the Morewood Ave sidewalk, with steps down at its W end. It is landscape-scale
  and not in the massing, but the facade pass can add it as `GREEK_HOUSE_27630033_DECK_DETAIL` (slab + rails, `cm_collide`
  on the slab only).
- **S face (parking lot)**: long brick face with regular punched windows in four rows, many with window AC units. The chimney
  stack projects at u 241.4-244.2 and rises 1.6 m above the coping. The SE 0.4 m projection marks the E bay.
- **N face of the wing**: brick, with similar pale panel infill between brick piers (Google 3D from the N), and a raised parapet.
- **E face**: brick, facing a narrow service strip toward Tri Delt (low structures / shrubs at u 262-264).
- **Entrances**: not seen directly. They are most likely off the NW deck (upper level) and/or on the E side from the Quad
  lawn. Check Morewood Pl Street View in the facade pass.

## Roof elements (all in `GREEK_HOUSE_27630033_MASSING`)

| Object | u | v | top z | Evidence |
|---|---|---|---|---|
| `M_Roof_Bulkhead_W` | 230.40 - 232.00 | 119.90 - 125.90 | 26.65 | 158 returns, p50 26.4-26.7, max 26.84; top-down: white box with a sloped (glazed?) top and a red end |
| `M_Roof_Vent_A` | 240.40 - 242.00 | 129.70 - 131.50 | 26.95 | p50 26.95, one 27.9 pipe; dark hooded box in top-down |
| `M_Roof_Vent_B` | 244.40 - 246.00 | 129.40 - 131.60 | 26.95 | p50 26.91, max 27.12 |
| `M_Chimney_S` | 241.40 - 244.20 | 118.30 - 120.20 | 27.05 | 40 cap returns p50 26.88, max 27.08 |

Small items not modelled: vent pipes at (241.1, 126.6) and (244.9, 126.6), top z 26.2, and a small box at (255.6, 119.6), z 26.0.

## Lidar check (hero/verify.json)

- `roof_residual_median_abs` 0.04, `p95` 0.16, `cells_model_only_beyond_1m` 0, `iou_lidar_tolerant` 0.8958 (waived with
  `--accept-iou`, reason in verify.json). Triangles: 280 (massing).
- The 75 lidar-only cells (`src/lidar_only.py -v` lists each one): 25 under the large NE tree (u 253-257, v 138-144, crown to
  z 30, 7 of them DSM-only), 6 in the SW tree, 20 rough shrub cells along the W face and E side, and 24 flat-ish low cells
  (the NW deck with railings and furniture, and the clipped hedge line along the W face, 2.5-3.3 m). None is in a
  neighbour's outline.
- Worst roof cells (DSM 0.3-0.55 m over the model) are the vent stacks and the bulkhead edges, from the DSM max-surface smear.

## Not modelled / for later passes

- NW deck + railings + steps (facade detail), shrubs and hedges (landscape), NE and SW trees (tree pass; at integration
  `tree_hero_clash.py --hero greek_house_27630033`: the NE tree's crown overhangs the wing's NE corner).
- Window AC units, the wall light, the Greek letters (`SIGN_1`, text once read: see Identity).

## Sources

- Google Maps 3D obliques (N, W, S and top-down) and Street View Apr 2023 from Morewood Ave: reference only, nothing saved.
- Greek Quad addresses: https://cmu.edu/housing/our-communities/greek-housing/greek-quad.html (12 houses on Morewood Ave
  1055-1091 + Forbes); Kappa Alpha Theta at 1077 Morewood Ave per a Greek listing found by web search.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630033.blend --python
blender/reference/greek_house_27630033/src/facades.py`. It re-execs `massing.py` (no verify / save), rebuilds every other
child collection of `GREEK_HOUSE_27630033`, adds box UVs (1 unit = 1 m), runs the lidar check and saves. The run was paused
mid-pass and resumed from the saved .blend and this script; the resume re-ran it unchanged except for the sign panel size.

### Identity (resolved)

- **Alpha Phi**, 1079 Morewood Ave. The W end wall carries stacked Greek letters "Α" over "Φ" (lilac / pink with a white
  outline), read clearly in Street View Apr 2023 (pano at 40.4452927, -79.9426773, heading 98, fov 20, re-checked on
  2026-12-03) and Nov 2020. CMU's polling-locations-by-housing list (Oct 2024) gives Alpha Phi at 1079 Morewood Ave.
  The Google Maps "Kappa Alpha Theta" pin floats over this roof but is stale; the massing pass name is wrong.

### What is modelled

| Collection | Content |
|---|---|
| `_FACADE_S` | S face (parking lot): brick skin 0.10 m proud of the massing, 8 two-pane sliders on floors 2 and 3, 6 on floor 1, narrow stair lights at both ends (half-landing heights), basement row of louvres, glass-block lights (W half), small windows (E half) and a louvred basement door; SE bay with the E stair's narrow lights; sills; the chimney splits the skin |
| `_FACADE_E` | E end: blank brick (Google 3D from the E, 2026-12-03); wing E inner face tan stucco, 2 sliders per floor |
| `_FACADE_N` | N notches either side of the wing: tan stucco over a brick plinth (z < 16.2), 2 sliders per floor, brick piers at the corners; NW notch adds a glazed double door at deck level (z 16.2, u 235.2) with a flat metal canopy; wing N face and outer side faces blank brick (Google 3D from N, NE and E) |
| `_FACADE_W` | W end: blank brick with `SIGN_1` and a wall lamp near the SW corner; wing W outer face brick with the full-height glazed stair strip (v 139.0-139.8); wing W inner face stucco, 2 sliders per floor |
| `_WINDOW_DETAIL` (`cm_collide 0`) | slider frames and meeting stiles, window AC units (white, louvred), louvre blades, glass-block grid, door frames, two galvanised exhaust hoods with conduit and meter boxes on the S face, wall lamp |
| `_SIGN_DETAIL` | `SIGN_1`, text `"Α
Φ"`, brick-coloured panel 0.9 x 1.8 m at z 19.95-21.75, 0.70-1.60 m from the NW corner |
| `_ROOFS` | light metal coping cap over every wall (and the raised wing-N parapet step) |
| `_ROOF_DETAIL` (`cm_collide 0`) | dark hood caps on the two vent stacks, glazed top of the W bulkhead, chimney cap, two vent pipes, SE box, roof hatch |
| `_DECK` | NW deck: brick plinth, concrete slab at z 16.20 over the notch and the strip N of it, 19-riser concrete stair down W to the Morewood Ave lawn (bottom z 12.9 at u 218.6) |
| `_RAIL_DETAIL` (`cm_collide 0`) | white picket railings round the deck, stair handrails |

Levels: basement lights z 15.10-16.00 (S only), floor 1 sills 17.55, floor 2 20.40, floor 3 23.20 (heads 1.10 m higher).
Materials: `MAT_BrickRed`, `MAT_StuccoTan`, `MAT_GlassDark`, `MAT_DarkBronze`, `MAT_WhitePanel`, `MAT_Concrete`,
`MAT_MetalPanel`, `MAT_RoofMembrane` (8; the sign panel reuses `MAT_BrickRed`).

### Checks

- Triangles 7,162 (massing 280, window detail 2,596, rail detail 2,264). Stats ok: SHADOW 280, COLLIDER 5,624.
- Verify (with the deck): roof median 0.04 m, p95 0.16 m, 0 model-only cells, `iou_lidar_tolerant` 0.9015 (waived: trees,
  shrubs, hedge, deck furniture), 71 lidar-only cells.
- Renders (EEVEE, `--hide-ref`, eye 1.6 m over the DEM) in `renders/fac_*.png`: `s_lot` (parking-lot pano position,
  heading 24), `w_morewood` / `nw_morewood` (Apr 2023 pano, headings 100 / 135), `w_2020` (Nov 2020 pano, heading 125),
  `n_pl` (Morewood Pl, heading 200), `e_strip` (heading 260), `aerial_sw`, `aerial_ne`. They match Google 3D from the N, NE,
  E and NW (2026-12-03): blank brick E end, W end and wing N face; stucco notches with two windows per floor; the glazed
  stair strip on the wing's W face; the deck with white rails; bulkhead at the W end, two hooded vents mid-roof.

### Export pass changes (review fixes; REVIEW.md "Fixes after review")

- Wing N face recess (u 242.3-244.1, back v 139.5) cut into the massing, with brick recess skins, coping returns and a
  full-height glazed stair strip on its back face. The massing coping ring is dropped (`F_Coping` covers it).
- Deck entrance moved to the foot of the wing's W stair strip (glazed single door, flat dark canopy over it, Apr 2023
  pano heading 132). `N_West` now has a row-1 window at u 235.2 and a 2.9 m sliding patio door at u 228.2-231.1.
- W end: grade-level beige panel service door near the SW corner, a wall light over it, a metal band at z 17.9 and an
  exhaust elbow.
- Deck stair: 12 risers W to a landing (z 14.11), then 5 risers turning N to the lawn.

### Uncertain

- The wing W inner face's ground floor under the deck (a dark opening under the deck rail in the Apr 2023 pano).
- The N recess at grade (a door to Morewood Pl, or not): not seen in any view reached. The recess glazing starts 0.45 m
  over grade.
- The lower deck flight's exact direction and length (the review read about 5 steps turning N/NE onto the Morewood Pl
  walk; the lidar there is tree canopy only, so the landing height comes from the DEM).
- Google 3D (older than the Apr 2023 pano) shows letters reading like "ΚΑΘ" low on the stucco N face of the NE notch
  (u 251-255, v 132.05), consistent with the stale Kappa Alpha Theta pin. They are not in current Street View and are
  not modelled.
- Which windows carry AC units changes year to year; the pattern follows the 2020 / 2023 panos.
- The SIGN text colour (lilac / pink with white outline) needs a `data/signs.json` style entry, a shared file this lane
  does not edit; at integration add `{"greek_house_27630033": {"SIGN_1": {...}}}` if the default reads wrong.
