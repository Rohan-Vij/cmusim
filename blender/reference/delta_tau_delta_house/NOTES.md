# Delta Tau Delta House: massing notes (for the facade pass)

OSM way/27591621 (`building=residential`, `residential=university`, `building:levels=4`, operator CMU). Collection
`DELTA_TAU_DELTA_HOUSE`, massing in `DELTA_TAU_DELTA_HOUSE_MASSING` (`src/massing.py`, re-runnable:
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/delta_tau_delta_house.blend --python blender/reference/delta_tau_delta_house/src/massing.py`).
The script rebuilds the collection, runs the lidar check and saves.

**Resumed run.** The stopped earlier run left `ref.json`, the `.blend` (REF only, empty massing collection) and
helper scripts copied from McGill House (`fit.py`, `zgrid.py`, `demgrid.py`, `dsmcheck.py`, `iou_cells.py`, `_pts.npy`).
No massing or notes had been saved. The helpers take `TH` (env, or argv for `zgrid.py`): use **28.07** here, not
McGill's 29.4. `iou_cells.py` has been rewritten for this building; `dsmcheck.py` is still McGill's (gable roof) and
does not apply.

**At integrate (task note):** after `build_buildings.py`, run
`uv run --project pipeline python pipeline/tree_hero_clash.py --hero delta_tau_delta_house --fix`, then
`uv run python build_landscape.py` in `pipeline/`, re-run the check and commit the tree fix with the hero. Expect
clashes from the crowns W of the podium (u 317-321, v -555..-561, 25-27.5, in front of McGill's NE corner) and SW of
the building (u 320-323, v -577..-580, 26-28.9).

## Facts

- CMU Housing lists the **Margaret Morrison Greek Row** as upper-class fraternity / sorority housing, houses
  **101-105**, 13 residents each (a Greek lease calls the facility "houses 101 through 105"). A third-party
  directory puts Delta Tau Delta at 105 Margaret Morrison; not confirmed by CMU. No architect or year found.
  - https://www.cmu.edu/housing/our-communities/greek-housing/margaret-morrison.html (row, houses 101-105, residents)
- Neighbours on the row (same brick, same flat roof at 31.3, same street terrace): the **CMU EMS / Disability
  Resources** house to the E (OSM way/27591646, procedural, not a hero) and the stepped **Margaret Morrison
  Apartments** (hero) S of that. **McGill House** (hero, gabled) is 2.5 m W. **Boss House** (hero) is W of McGill.
- **Survey** (one render-lock burst each; viewed only, nothing saved):
  - Google Maps 3D: top-down, an oblique from the NNW (heading 152, onto the street front) and one from the SSE
    (heading 332, onto the back). Headings 45/90/225/270 were not taken (Chrome was shared with other lanes and
    3D tiles loaded slowly); the facade pass should take the W and E sides.
  - Street View (Nov 2024) from Margaret Morrison St at about (551.0, -331.8), heading 152. This was the most useful view.
- **What it looks like:**
  - **Walls:** red-brown face brick on all sides (same as McGill / the EMS house). Flat roof, white membrane, low
    brick parapet with a light coping.
  - **Street front (N), bottom to top:**
    1. **Street level (18.4-23.0):** a storefront floor (the Street View place card reads "5182 Margaret
       Morrison St"; shop windows with dark frames, glass doors, metal roll-up / louvre panels) between big square
       brick piers. The piers and the brick spandrel band above them carry the terrace deck.
    2. **Terrace (deck 23.05):** a raised walk along the whole row with a solid brick spandrel / parapet band at its
       street edge and a thin metal rail on top.
    3. **Open brick frame:** square brick piers rise from the terrace edge to a continuous brick **beam at 26.65**
       (top). It is open between the piers, so the 2nd-floor windows and the terrace show through. Bays are about
       3.5-5 m (5-6 bays across DTD + link). The W end of the row has a **full-height brick end pier** from the street
       to the beam. Behind it a **stair** climbs from the street up to the terrace, between the end pier and DTD's
       W wall.
    4. **Main block above the terrace:** 3 window rows. Row 1 is just above the terrace (seen through the frame),
       row 2 is level with the beam, and row 3 is the top floor above the beam. The windows are plain punched,
       horizontal-proportioned units in regular bays, some with window AC units. The top floor has about 9 bays
       across the 15.3 m front.
  - **Back (S):** brick, 3 rows of windows in regular bays, at grade 23.1 (= terrace level). Flat roof with parapet.
  - **Link (E):** a lower brick block filling the gap to the EMS house, set back behind the frame, with a row of
    windows at terrace level. A covered passage / stair (S part) leads to an open walk at 23.0 behind it.
  - **Roof:** white membrane. A light metal **duct run** in an H / T shape sits near mid-depth (Google top-down).

## Frame

Grid G: TH = +28.07 deg (CCW from east). The OSM outline's street edges are at 28.07 deg.
- u = x cos + y sin runs **along** Margaret Morrison St (ENE). Larger u is east, toward the EMS house.
- v = -x sin + y cos runs **across** it. Larger v is NNW, toward the street.
- Inverse: x = u cos - v sin, y = u sin + v cos.
- The OSM outline (u 322.95..337.76, v -574.41..-559.10) sits about 0.8 m N of the measured walls. That is the usual
  OSM offset.

## Massing (all heights Z = NAVD88 - 272)

| Object | Plan (G) | Z | Evidence |
|---|---|---|---|
| `M_Body` | u 322.72..338.00, v -575.68..-559.90 (15.28 x 15.78 m) | ground-1 (17.45) → 31.30 (membrane top, `MAT_RoofMembrane`) | Wall-face returns (z 24-31.2) in 0.1 m bins: W peak 322.7-322.8 (roof edge 322.71), E 337.9-338.0, N -560.0..-559.9 (roof edge -559.83), S -575.7..-575.6 (roof edge -575.70). Scanlines flat to < 0.1 m at TH 28.07. Roof deck 3054 pts p5/50/95 31.21/31.26/31.37. |
| `M_Parapet` | 0.35 m ring inside the body edges | 31.25 → 31.62 | Edge strips p50 31.39-31.45, p95 31.60-31.69. The 0.5 m edge column reads 31.6 and the next one reads 31.4-31.5. |
| `M_Roof_Duct` | bar u 325.65..335.24, v -568.15..-567.20; stem u 328.68..329.50, v -569.60..-568.15 | 31.25 → 31.95 | 113 returns over the deck, p10/50/90 31.74/31.89/32.03 (0.25 m grid). Google top-down shows a light metal duct with branches. The facade pass should replace it with a duct on supports plus the branches. |
| `M_Podium` | u 321.80..342.45, v -559.95..-556.90 | ground-1 (17.02) → 23.05 (deck, `MAT_Concrete`) | Deck returns z 22.8-23.35 at v -560.0..-557.27, from u 321.5-322 (W end; W of it only tree crowns) along the whole row to u 362.5. This hero carries it as far as the EMS house's W wall (u 342.45). Deck p50 23.05. DEM below is 18.2-18.6. |
| `M_Frame` | beam u 321.80..342.45, v -557.60..-556.80; W end pier u 321.80..322.60 | beam 25.95 → 26.65; pier 23.00 → 26.00 | Beam-top returns p5/50/95 26.04/26.51/26.69 at v -557.82..-556.60 (p2/p98), u 312.7..362.5 along the row. The returns W of u 321.8 are tree crowns (spread > 1 m). Street View shows square brick piers, open between. |
| `M_Link` | front u 338.00..342.45, v -564.35..-559.90; stair strip u 338.00..340.20, v -566.60..-564.30 | ground-1 → 27.15 (front) / 27.30 (strip) | 0.25 m grid: roof 26.9-27.4 (mode 27.0-27.1). Scattered 28.0-28.5 returns at v -560.8..-563.8 (skylight or units) and a 28.1-28.3 band at v -564.0..-564.3 (an upstand on the S edge: the facade pass can add it). The strip at 27.1-27.4 runs on to v -566.6 at u 338-340. S of that the gap is open. |

Grade, from the DEM (falls toward N and slightly E):
- Street (Margaret Morrison St, N of the podium): 18.0-18.6. N face of the body: 18.9-19.3.
- S face: 22.8-23.3 (= terrace level). W side: 19.3 (N) → 21.0 (mid) → 22.6 (S). E side / gap: 18.7 (N) → 20.4 (mid)
  → 22.7 (S).
- The building is cut into the slope. At the front, the street-level storefront floor (18.4-23.0) is fully exposed
  under the terrace. At the back, grade is at the terrace / first-floor level.

**Floor levels (estimate, check against the window rows):** street-level storefront floor ≈ 18.5 (4.5 m to the
deck). Above the terrace: three floors of about 2.75 m: 23.1 / 25.9 / 28.6, roof 31.3. That makes 4 levels, matching OSM
`building:levels=4`. The beam (25.95-26.65) is level with the 2nd-row window heads or sills. Check in Street View.

Key world points (x, y):

| Point | x, y |
|---|---|
| Body corners NW / NE / SE / SW | 548.22, -342.18 / 561.70, -334.99 / 569.13, -348.92 / 555.65, -356.11 |
| Podium front W end / E end | 546.00, -339.97 / 564.22, -330.25 |
| N face centre / podium front centre | 554.96, -338.59 / 553.55, -335.94 |
| S face centre / W face centre | 562.39, -352.51 / 551.93, -349.15 |
| E face centre (above the link) / link front centre | 565.42, -341.96 / 563.66, -333.95 |
| Building centre / duct centre | 558.67, -345.55 / 558.70, -345.41 |
| Street viewpoint (kerb, 5.4 m N of the podium) | 551.01, -331.18 (look heading ~152) |

Materials in the massing (names shared with other heroes): `MAT_BrickRed` (all walls, podium, frame, link; same
colour as Boss / McGill / Margaret Morrison Apts), `MAT_RoofMembrane` (flat roofs), `MAT_Concrete` (terrace deck),
`MAT_MetalGrey` (duct run, as on Margaret Morrison Apts).

## Meeting the neighbours

- **McGill House (hero)**: its E eave reaches about u 320.0-320.6 in this frame (lidar 33.4-33.7 at u 320). DTD's W wall
  is at 322.72 and the podium's W end at 321.80, so there is a clear gap of about 1.2-2.7 m. The street stair up to the
  terrace sits in it, behind the end pier. Do not extend anything W of u 321.8.
- **EMS / Disability Resources (procedural)**: its W parapet/wall is at u 342.45-342.8 in the lidar, and its OSM
  outline starts at u 342.8. The link and podium stop at u 342.45, so a 0.35 m sliver may show against the procedural
  block. The terrace, frame and storefront floor continue in front of the EMS house in reality (to u 362.5). That part
  is the procedural building's (or a future hero's) job. Finish the frame beam and podium at u 342.45 with a clean
  brick end face, not an open cut.
- **Margaret Morrison Apartments (hero)** is S of the EMS house and does not touch DTD.
- To match the neighbours' detail level (Boss / McGill / Margaret Morrison Apts), use real window reveals, sills and
  lintels, coping, pier and beam profiles, storefront mullions, the terrace rail, and window AC units where seen.
- **Lettering:** if the facade pass adds the Greek letters (ΔΤΔ) or a street number, use real font glyphs
  (text objects converted to mesh, or `SIGN_<n>` panels with `text`), never strokes. None were seen on the street front
  in the Nov 2024 Street View at this distance. The facade pass should look closer before adding any.

## Not modelled (lidar-checked)

- **McGill House**, 52 cells (u 317-320.6, 33-36.5 eave/roof), and the **EMS house** W edge, 6 cells plus 11 mixed edge cells (u 342.4-343.7, 31-31.7).
- **Tree crowns** W of the podium in front of McGill's NE corner (u 317-321, v -555..-561, 25-27.5, spread 1-3 m)
  and SW of the body (u 320-323, v -577..-580, 26-28.9).
- **Raised plaza with a round pavilion** S of the SW corner (u 320-324, v -577..-585, 27.5-28.2; McGill's notes
  class it PLAZA, landscape).
- **Open walk in the S half of the gap** (23.0 slab with a 24.0 strip at u 339.5-340.5, v -566.6..-574): steps or a
  planter wall, landscape.
- **Overhead wires** along Margaret Morrison St.

## Lidar check (hero.py verify, `hero/verify.json`)

```
iou_lidar_tolerant 0.771 (gate 0.95 / target 0.97: missed, explained below)   roof_residual_median_abs 0.02
roof_residual_p95_abs 0.60                                                     roof_bias_median -0.01
cells_lidar_only_beyond_1m 117                                                 cells_model_only_beyond_1m 0
iou_osm 0.685 (OSM outline is ~0.8 m N of the walls; the podium/link lie outside it)
model_max_z 31.95 vs dsm_max_in_footprint 32.19 (duct cell)
triangles 144 (shadow 144, collider 144)
```

**IoU.** `src/iou_cells.py` (approximation, 112 of the 117 cells) classes the lidar-only cells:
- **58 NEIGHBOUR**: McGill House (46 in its outline, 6 at its E eave just outside) and the EMS house (6 in its outline).
  Eleven of the 37 "TREE" cells (u 342.4-343.7) also mix the EMS W wall with gap points (p90 31.4-31.6).
- **26 TREE** (37 minus the 11 EMS edge cells): the crowns W of the podium and SW of the body. These are clash candidates for `tree_hero_clash.py`.
- **17 FLAT**: the raised plaza S of the SW corner (27.5-28), the gap walk (23.0-24.0), and 0-4-point cells at the
  McGill / DTD gap.

None of these cells are DTD structure, and the model has no model-only cells. The export pass needs
`--accept-iou "lidar-only cells are McGill House (hero, W) and the EMS / Disability Resources house's W edge (58 + 11
mixed edge cells), tree crowns W of the podium and SW of the body (26), the raised plaza S of the SW corner and the open
walk in the S half of the gap (17) (src/iou_cells.py); 0 model-only cells"`.

**Roof residuals.** The median is 0.02. The p95 is 0.60, from the cells along the duct run: the 1 m max-surface DSM
picks up the 0.6 m-tall duct (31.9-32.07) in cells the thin duct only partly covers. That is not a deck error.

## Uncertainties for the facade pass

- Frame pier positions: the lidar cannot resolve them (railing and window returns mix in). Take them from Street View.
  Candidate lidar peaks (z 23.7-25.8 at the frame line): u ≈ 326.0, 330.5, 333.7, 337.0, 340.5, 342.5.
- Where the storefront glazing sits (in line with the piers or recessed) and the shop/entrance layout under DTD.
- The W stair from the street to the terrace: cut it into the podium's W end (u 321.8-324?) once its extent is seen.
- The roof of the link: whether the 28.0-28.5 returns are a skylight or rooftop units.
- Exact floor heights and window module, which drive the window rows.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/delta_tau_delta_house.blend --python blender/reference/delta_tau_delta_house/src/facades.py`.
It re-execs `massing.py` (no save), rebuilds every other child collection of `DELTA_TAU_DELTA_HOUSE`, adds box UVs
(1 unit = 1 m), runs the lidar check and saves. Collections: `_FACADE_{N,S,W,E}`, `_FACADE_LINK`, `_FACADE_STREET`
(storefront, street piers, stair, passage), `_STREET_FRAME` (terrace parapet + frame piers), `_ROOFS`,
`_TRIM_DETAIL` (frames, sills, AC boxes, rails, louvres, lights, duct branches: all `cm_collide = 0`).
Every wall is a brick skin 0.10 m proud of its massing face with recessed openings (glass 0.03 m out of the massing).

### Massing change made in this pass (`massing.py`, M_Podium / M_Frame)

The podium is no longer one solid block (nothing above 21.9 changed, so the lidar fit is unchanged):
- a dark-brick band 21.90 → 23.05 (deck on top) over the whole length u 321.80..342.45;
- the W end pier at street level u 321.80..323.05 (full depth);
- a **stair slot** u 323.05..324.30, open from the street; over it the band stays at the front 0.40 m and the deck is
  a 0.40 m slab behind it (soffit 22.65) for head room;
- the shop floor u 324.30..338.83 behind a storefront wall at v -557.40 (0.50 m behind the pier faces at -556.90);
- the link section u 338.83..342.45 is open under the band (a covered passage back to the link front).
New material `MAT_BrickBrown` (shared name, Cyert / Highmark colour) on the podium band, piers, beam and terrace
parapet: the street frame is a darker brown brick than the red walls in both panos.

### Evidence (viewed only, nothing saved; one render-lock burst)

- **Street View Nov 2024, pano A** at world (549.51, -327.82) (G u 330.62, v -547.83), heading 152, square onto the
  front. Pixel columns were cast onto the frame (v -557.2), storefront (-556.9) and wall (-559.9) planes (pinhole,
  vertical fov 80 → f = 381 px). Check: DTD's wall edges land on u 323.06 / 338.00 (lidar 322.72 / 338.00). Rows from a
  fitted pitch 4.4 deg / eye 20.73 against three lidar heights (parapet 31.62, beam 26.65, street 18.45; rms 0.2 m).
- **Street View Nov 2024, pano B** at (540.54, -332.69), heading 120 from the W end: the end pier, the stair slot,
  the frame bays in perspective.
- **Google 3D obliques of the W / E / S faces: still not taken.** Tiles did not load for the requested camera in
  this session either (the URL camera landed far off). The S, W and E window layouts below are **assumed**.

### What was modelled

- **N face above the terrace:** 3 window rows, 8 openings each, symmetric about u 330.36: twin units 1.84 m at ±1.22
  and ±6.07, single units 0.93 m at ±2.97 and ±4.26 (pano A, top row). Rows (sill-head): 24.25-25.35 / 26.75-27.85 /
  29.55-30.60 (top row measured 29.61-30.53; the lower rows are only partly visible through the frame). Dark frames,
  a centre mullion in the twin units, concrete sills, no lintels. AC boxes in the 4 twin units of the top row (as seen)
  and in about half of the 2nd row. A glass door onto the terrace in place of the row-1 unit at u 327.39 (assumed;
  hidden behind the frame in the panos). Three wall lights under the beam line.
- **Terrace:** dark-brick parapet 0.8 m (top 23.85) with a light concrete coping and a thin steel rail to 1.07 m;
  frame piers 0.70 m at u 326.48 / 330.36 / 334.29 / 338.12 (cast from pano A) plus an E end pier at 341.75..342.45
  that finishes the frame cleanly at the EMS house. The W end of the terrace has the same parapet across the deck.
- **Street level:** street piers (dark brick) at u 329.89..330.84 and 337.83..338.83 plus the W end pier. Storefront
  (lighter red brick infill) E bay: shop window u 332.65..335.93 and glass door 330.99..332.27; W bay: glass door
  328.70..329.89 and shop window 325.04..328.27. Shop glass 18.80-20.80 with a centre mullion, doors to 20.05 with a
  metal louvre panel over each to 20.80 (pano A). A light under the band in each bay.
- **Street stair** (pano B): 10 risers of 0.18 m rising S in the slot to a landing at 20.15 against the body's N wall,
  where a dark opening shows the stair carrying on inside (not visible further). Steel handrail on the E side.
  The stair collides (walkable).
- **Link:** front on the terrace with one window (u 339.35) and a glass door (u 341.30), coping rim; under the band a
  wide dark opening at the back of the covered passage. Back faces: a door in the stair strip's S face onto the gap
  walk, one window in the link's S face (assumed). Roof: the brick S-edge upstand to 28.15-28.22 (lidar band 28.1-28.3)
  and a rooftop unit 27.95-28.12 (lidar scatter 28.0-28.5).
- **S face (assumed: the N face's bay system):** 3 rows of 8 openings, a solid back door at grade (u 333.33) with a
  concrete landing and a metal hood. **W face / E face (assumed):** two single-unit columns (s 4.1 / 12.0 from the
  N / S end) per exposed row. A downspout at the SW corner.
- **Roof:** concrete coping cap 31.50-31.68 over the parapet; on the duct run (massing, lidar-measured) low branches
  at both bar ends (≤ 0.22 m: `_pts.npy` has no returns over 31.3 there, so taller legs were ruled out), supports,
  a roof hatch and two vent stacks.
- **Lettering:** none. No Greek letters or street number were legible on the building in either pano (the
  "5182 Margaret Morrison St" is Google's address label, not a sign), so no `SIGN_` panels.

### Renders (`renders/facades/`, WORKBENCH, eye 1.6 m over REF_terrain)

`A_street_152.png` (pano A spot), `B_west_120.png` (pano B spot), `C_back.png` (S plaza), `D_gap.png` (E gap).
A and B match the panos: frame rhythm, band, storefront layout, stair slot, top-row rhythm and AC boxes.

### Check (`hero.mjs verify` / `stats`)

```
iou_lidar_tolerant 0.7734 (was 0.771; gate needs --accept-iou as before)   roof_residual_median_abs 0.02
roof_residual_p95_abs 0.59 (was 0.60)   roof_bias_median -0.01   cells_lidar_only_beyond_1m 116 (was 117)
cells_model_only_beyond_1m 0   model_max_z 31.95   triangles 4480 (shadow 204, collider 2766), 7 materials
```

### For the review / export pass

- The S, W and E window layouts and the terrace / back doors are assumptions (no eye-level views exist; 3D obliques
  failed again). A review with Google 3D of those sides should correct them.
- The 0.35 m sliver between the podium / link end (u 342.45) and the procedural EMS outline (u 342.8) is unchanged.
- Integrate step (unchanged): `tree_hero_clash.py --hero delta_tau_delta_house --fix`, `build_landscape.py`, re-check,
  commit the tree fix with the hero.
