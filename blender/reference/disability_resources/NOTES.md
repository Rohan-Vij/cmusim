# Disability Resources (Margaret Morrison Plaza), `disability_resources`, OSM way/27591646

Massing pass notes for the facade pass. Script: `src/massing.py` (re-runnable: it rebuilds `DISABILITY_RESOURCES_MASSING`,
runs the lidar check and saves). Lidar-only cell classifier: `src/iou_cells.py` (`cd pipeline && uv run python
../blender/reference/disability_resources/src/iou_cells.py [-v]`). Points in grid G: `src/_uv.npy` (u, v, z).

**At integrate (task note):** after `build_buildings.py`, run
`uv run --project pipeline python pipeline/tree_hero_clash.py --hero disability_resources --fix`, then
`uv run python build_landscape.py` in `pipeline/`, re-run the check, and commit the tree fix with the hero. The lidar
shows no tree crowns over this building. Expect clash candidates only from the street side: the wooden utility pole and
wires at u 339.6-341, v -559..-560.3 (z 30-32, in front of the terrace), and a few low returns over the pavement.

## Identity

- OSM: `building=yes`, `name=Disability Resources`, no levels or address. CMU's Office of Disability Resources used to
  be at **"Margaret Morrison Plaza A30, 5136 Margaret Morrison Street"** (2017 provost announcement; older forms
  such as the interpreter request form use the same address). The office has since moved to Posner Hall (4980 Margaret
  Morrison St). The OSM name is out of date, but the task keeps it. The Street View place card at the kerb reads
  "5123 Margaret Morrison St". The Delta Tau Delta notes call this the "CMU EMS / Disability Resources" house.
  - https://www.cmu.edu/leadership/the-provost/campus-comms/2017/2017-01-24.html
  - https://www.cmu.edu/disability-resources/about/index.html
- It is the E end of the **Margaret Morrison Plaza / Greek Row** block (CMU Housing: Margaret Morrison Greek houses
  101-105). It has the same brick, the same flat roof at 31.3 and the same street terrace and frame as **Delta Tau Delta**
  (`delta_tau_delta_house`, the lane next door, 5 m W). No architect or year found.
- **Lettering:** none seen on the street front at Street View distance (Nov 2024). If the facade pass finds a sign
  (office name, street number "5136" or a storefront name), use real font glyphs: a `SIGN_<n>` panel with `text`, or
  text converted to mesh. Never strokes.

## Survey (render lock held; viewed only, nothing saved)

- Street View, Nov 2024, from the kerb of Margaret Morrison St at about world (572, -322) (pano "5123 Margaret Morrison
  St"), headings 152 (square onto the front) and 105 (along the row to the E end). These were the useful views.
- Google Maps 3D obliques did not load on the shared Chrome in time. The URLs from `landscape_context.py geo gmaps`
  centred on Gesling Stadium. **The facade pass should take the E side and the back (S) from 3D** before modelling them.
- What it looks like (Street View):
  1. **Street level (grade 17.7-18.0 → 22.45):** a storefront **arcade**. Glazed shopfronts with dark frames, glass
     doors and a roll-up / louvre panel sit behind freestanding square **dark-brown brick piers**. Planters and bike
     racks are on the pavement.
  2. **Spandrel + terrace parapet band (21.70 → 24.10):** one solid dark-brown brick band along the whole row, carried
     by the piers. A raised terrace (deck 23.05) is behind it.
  3. **Open frame:** square brick piers rise from the band to a continuous **beam (25.95 → 26.65)**. It is open between
     the piers, so the terrace and the first row of upper windows show through. At the E end a **full-height end pier**
     runs from the pavement to the beam, with a gap / stair behind it.
  4. **Main block (red-brown brick) above the terrace:** 3 floors of punched horizontal windows in regular bays, many
     with window AC units. The top floor is above the beam line. Flat roof with a low parapet and a light coping.

## Frame

Grid G, rotated **+29.1 deg** (CCW) from world. Wall-return histogram sharpness peaks at 29.0-29.15. Delta Tau Delta
uses 28.07, so the two blocks are about 1 deg apart. The OSM outline's long edges are at 29.2.
- `u = x cos + y sin` runs **along** Margaret Morrison St (ENE). Larger u is E.
- `v = -x sin + y cos` runs **across** it. Larger v is NNW, toward the street.
- `x = u cos - v sin`, `y = u sin + v cos` (cos 0.87377, sin 0.48629).
- The OSM outline (u 331.7-353.6, v -565.4..-580.6) is about 0.5-1 m short on W/E and about 1 m N of the measured
  walls. The usual OSM offset.

## Massing (all heights Z = NAVD88 − 272; base 17.34 = lowest grade within 1 m − 0.3)

| Object | Plan (G) | Z | Evidence |
|---|---|---|---|
| `M_Body` | u 332.50-355.05, v -581.60..-565.85 (22.55 x 15.75 m) | base → 31.27 (membrane, `MAT_RoofMembrane`) | Wall-return peaks (z 24-30.5, 0.1 m bins): W 332.5-332.6, E 354.9-355.1, N -565.9..-565.8, S -581.6..-581.5. Roof plane fit over 5241 returns: 31.26-31.28 at the corners, median abs residual 0.019, so dead flat. |
| `M_Parapet_N/S/W/E` | ring: outer edge 0.25 m outside the wall faces (W 332.25, E 355.30, N -565.60, S -581.85), 0.30 m inside them | 31.27 → 31.70 | Edge maxima N 31.75-31.87, S 31.68-31.75, W 31.60-31.70, E 31.62-31.68. Roof returns run 0.25-0.4 m past the wall peaks on **all four** sides, so the coping overhangs. A flight-line shift would move one side out and the opposite side in. The facade pass should model a light coping (cast stone or metal, see MMA's `MAT_CastStone`) over a brick parapet. |
| `M_Store` | u 332.50-355.05, v -565.85..-564.85 | base → 22.45 | Shopfront line under the terrace. **The lidar can't see it.** Estimated from Street View at 2.0 m behind the pier faces, which leaves a 1.2 m clear walk behind the piers. Confirm before glazing. |
| `M_Deck` | u 332.50-355.05, v -565.85..-563.65 | 22.45 → 23.05 (top `MAT_Concrete`) | Deck returns 22.99-23.10 (p50 23.05) from the N wall to v -563.6. The deck ends at the E wall (u 355.0-355.3). The 0.6 m slab depth is assumed. |
| `M_Band` | u 332.50-357.25, v -563.65..-562.85 | 21.70 → 24.10 | Band-top returns 24.0-24.3 at v -563.9..-563.6. The street-level pier and band faces (19.7-22.0) stop at v -562.9. The band bottom (21.70) is read from Street View: the band is about as tall as the shopfront glazing head-to-deck. |
| `M_Beam` | u 332.50-358.10, v -563.65..-562.85 | 25.95 → 26.65 | Beam-top returns 26.3-26.75 (p50 26.5) at v -563.6..-562.9 along the row. Depth 0.8 m and soffit 25.95, as Delta Tau Delta has them. |
| `M_Pier_k_Low` / `M_Pier_k_Up` (k 0-6) | 0.60 m wide at u 332.80, 336.35, 339.90, 343.45, 347.00, 350.55, 354.10; v -563.65..-562.85 | low: base → 21.70; up: 24.10 → 25.95 | Pier-height returns cluster (z 24.4-25.9 and 19-22.6, v -563.8..-562.7) at u 332.5-333, 336.5, 340, 343.5, 347, 350.5-351, 353.5-354. That is a **3.55 m bay rhythm**. Pier 0 is against the W wall line and meets the end of Delta Tau Delta's frame. |
| `M_EndPier_E` | u 357.25-358.10, v -563.65..-562.85 | base → 26.65 | Full-height returns 19.7-26.6 at u 357.2-358.1. Street View heading 105 shows the brick end pier running from the pavement to the beam. |
| `M_Duct_W`, `M_Duct_E` | bar v -574.10..-573.25; u 335.00-342.45 and 345.40-352.40 | 31.27 → 31.95 | 144 returns over the deck, p10/50/90 31.76/31.89/32.02, with a gap at u 342.5-345.4. Light metal duct (same family as DTD's and MMA's `MAT_MetalGrey` runs). |
| `M_Branch_W`, `M_Branch_E` | u 339.00-339.85 / 349.55-350.40, v -575.60..-574.10 | → 32.15 / 32.20 | Short branches S off the bar, maxima 32.22 / 32.29. In the facade pass, make the duct a run on supports with these branches. |

Materials (names shared with the neighbours): `MAT_BrickRed` (main block, parapet, shopfront wall), `MAT_BrickBrown`
(the street frame: piers, band, beam, end pier; the darker brick DTD's facade pass uses), `MAT_RoofMembrane`,
`MAT_Concrete` (terrace deck), `MAT_MetalGrey` (duct). 336 triangles.

## Grade (DEM) and floor levels

- N (street, Margaret Morrison St pavement): 17.7-18.0. S (back, the alley to Margaret Morrison Apartments): 23.1-23.2
  = terrace level. The E gap falls from 21.8 (S) to 17.7 (N). The W side is Delta Tau Delta's link block.
- The building is cut into the slope. The street-level arcade floor (≈18.0) is only exposed on the N. At the back,
  grade is at the first upper floor.
- Floors (estimate; check against the window rows): arcade 18.0 (about 4.4 m to the soffit). Above the terrace:
  three floors of about 2.75 m at 23.1 / 25.85 / 28.6, roof 31.27. That makes 4 levels, matching DTD's
  `building:levels=4`. The beam (25.95-26.65) sits level with the second floor's sill zone. The top-floor windows are
  above it.
- Window modules (facade pass): the frame bays are 3.55 m. Expect 2 windows per bay on the upper floors (DTD has
  about 9 windows across 15.3 m).

## Key world points (x, y)

| Point | x, y |
|---|---|
| Body corners NW / NE / SE / SW | 565.72, -332.72 / 585.43, -321.75 / 593.09, -335.51 / 573.38, -346.48 |
| Frame front W end / E end pier front | 564.26, -330.10 / 586.63, -317.65 |
| N face centre / S face centre / E face centre | 575.58, -327.23 / 583.24, -340.99 / 589.24, -328.61 |
| Building centre | 579.40, -334.09 |
| Street viewpoint (kerb, 5 m N of the frame) | 571.53, -319.93 (look heading ~150) |
| E stair gap (behind the end pier) | 585.77, -320.01 |
| Back alley (S) | 584.42, -343.08 |

## Meeting the neighbours

- **Delta Tau Delta (lane, `delta_tau_delta_house`)**: its body's E wall is at u 327.5 here. Its **link block** (roof
  27.0-28.4, terrace 23.0, frame and beam) fills u 327.5-332.5 and ends at this building's W wall. DTD's notes put
  that end at u 342.45 in its own frame, the same line. The frame and band here start at u 332.50, so the two models
  meet there with no overlap. If they show a seam or 1 deg kink at the joint, settle it at integrate. Do not extend
  anything W of u 332.5.
- **E neighbour way/27591588 (procedural)**: its W wall is at u 359.6 (roof 28.1-28.8). The 4.5 m gap u 355-359.5 holds
  a stair / walk from the street up to the back (low returns 21.8-23.0, railings) and the stair behind the end pier.
  That is landscape, not modelled.
- **Margaret Morrison Apartments (hero)**: its N wall is at v -586.1, across a 4.5 m alley (sparse 24.8-25.1 returns at
  v -582.1..-583.6: a fence or rail, not modelled).

## Lidar check (`node scripts/hero.mjs verify disability_resources`, `hero/verify.json`)

```
iou_lidar_tolerant 0.807 (gate 0.95 / target 0.97: missed, explained below)   roof_residual_median_abs 0.03
roof_residual_p95_abs 0.54                                                     roof_bias_median -0.03
cells_lidar_only_beyond_1m 123                                                 cells_model_only_beyond_1m 0
iou_osm 0.755 (OSM outline ~1 m N of the walls; the frame/arcade lie outside it)
model_max_z 32.20 vs dsm_max_in_footprint 32.19
```

**IoU.** The check ring is 6 m around the OSM outline. That takes in three neighbours that sit within 5 m of this
building. `src/iou_cells.py` (numpy approximation, 121 of the 123 cells) classes the lidar-only cells:
- **54 DTD_LINK**: Delta Tau Delta's link block, terrace and frame in the gap u 327.7-332.3 (roof 27-28.4, deck 23.0,
  beam 26.5-26.7).
- **19 NEIGHBOUR_DTD**: DTD's body roof edge (31.3-31.8) at u ≤ 327.7.
- **13 NEIGHBOUR_E**: way/27591588 (27-29.3) at u ≥ 359.5.
- **12 NEIGHBOUR_MMA**: Margaret Morrison Apartments' N wall at v -585.3..-586.0, 27.4-30.2. The script prints 7 as
  MMA and 5 as "TREE" because of the wall spread.
- **13 STREET + 7 TREE (street)**: the wooden utility pole and wires in front of the terrace (u 339.6-341, v -559..-560.3,
  up to 32.3, spread 11-12 m) and low returns over the pavement (signs, bikes, cars, 21-24).
- **3 LOW/OTHER**: DSM interpolation in the E stair gap (u 356.7-357.2, v -567..-568, 23.6, 0-1 points) and one MMA
  alley cell.

None of these is Disability Resources structure, and the model has no model-only cells. The export pass needs
`--accept-iou` with a reason like: "lidar-only cells are the neighbours inside the 6 m check ring (Delta Tau Delta's
link block and body W, way/27591588 E, Margaret Morrison Apartments' N wall S) and the utility pole, wires and street
clutter in front of the terrace (src/iou_cells.py: 73 DTD, 13 E neighbour, 12 MMA, 20 street/pole, 3 DSM gap); 0
model-only cells". The roof p95 of 0.54 comes from the DSM smearing the narrow duct run into its neighbour cells. The
median is 0.03.

## Uncertainties for the facade pass

- Shopfront line (`V_STORE` -564.85) and arcade soffit (22.45): estimated from Street View, not measured.
- Band bottom (21.70) and beam soffit (25.95): from Street View and DTD's frame, not the lidar.
- The E and S elevations were not seen (3D obliques did not load). The back is at grade 23.2 and probably has doors
  onto the alley.
- Whether the coping overhang (0.25 m) is a stone coping or a metal cap.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/disability_resources.blend --python blender/reference/disability_resources/src/facades.py`.
It re-execs `massing.py` (no save), rebuilds every other child collection of `DISABILITY_RESOURCES`, adds box UVs
(1 unit = 1 m), runs the lidar check and saves. Collections: `_FACADE_{N,S,E,W}`, `_FACADE_STREET` (storefront line),
`_STREET_FRAME` (band coping, terrace deck end with its parapets), `_ROOFS`, `_TRIM_DETAIL` (frames, sills, AC boxes,
louvres, lights, arcade soffit, downspouts: all `cm_collide = 0`). Every wall is a brick skin 0.10 m proud of its
massing face with recessed openings (glass 0.03 m out of the massing face).

### Evidence (viewed only, nothing saved or traced; render lock held for each Chrome burst)

- **Street View Nov 2024, pano "5123 Margaret Morrison St"** (snapped to about world (567.1, -318.3), G u 340.7,
  v -553.9; heading 152, square onto the front, **E is on the left**). Pixel columns were cast onto the frame plane
  and anchored on piers 4 / 0. The upper frame piers then land at 346.8 / 343.15 / 339.7 / 336.3 / 332.8 against the
  lidar 347.0 / 343.45 / 339.9 / 336.35 / 332.8, so the lidar pier rhythm is confirmed. The pier further right in
  the view is DTD's.
- **Street View Nov 2024, pano "5198 Margaret Morrison St"** (about world (597, -304.5), heading 200, from the ENE):
  the E end and the E elevation.
- **Google 3D obliques: still not taken.** The tiles loaded once, aimed past the building at the soccer field. The
  next camera did not load. The Chrome extension also dropped once mid-session. **The S and W window layouts are
  assumed.** DTD's review saw "3 regular rows of punched windows" on this S face from a low-resolution Google 3D view
  from the SSE, which supports the assumption.

### Massing change in this pass (`massing.py`, street-level piers)

Below the band **only piers 0, 4 and 6 stand** (u 332.8 / 347.0 / 354.1, `LOW_PIERS`). The band spans the storefront
between them. The massing pass's 19-22.6 "pier" returns at 336.5 / 340 / 343.5 / 350.5 are the band's underside and
the shopfront. `M_Pier_{1,2,3,5}_Low` are gone; the upper piers are unchanged. The massing is now 25 objects and 288
triangles. Nothing above 21.7 changed, so the lidar fit is unchanged.

### What was modelled

- **N face over the terrace:** 3 rows (sill-head 24.25-25.35 / 26.75-27.85 / 29.55-30.60, the rows DTD measured on the
  same row and floors), 12 openings per row: two per 3.55 m frame bay, paired around the pier lines as DTD's pano A
  shows (twin 1.62 m with a centre mullion | pier | twin, single 0.85 m | pier | single). Dark frames, a sash rail,
  concrete sills, no lintels. AC boxes in about a third of the openings (Street View: many window AC units). Two glass
  doors onto the terrace in the singles either side of the centre pier (u 343.45). These are assumed, because the
  frame hides row 1. Three wall lights under the beam line.
- **Street level (storefront line, v -564.85):** cast from the 5123 pano, W to E: shop window u 334.05-337.40,
  brick, glass door 340.35-341.85 with a metal louvre panel over it, shop window 342.05-345.65; E of pier 4 a shop
  window 347.40-350.30 and a door 350.50-351.60 under a louvre panel, then plain brick to the E wall. Shop glass
  18.80-20.80 over a brick stallriser, doors to 20.05 with louvres to 20.80, red brick above to the arcade soffit
  (22.45), as on DTD. The arcade soffit is light concrete with a downlight per bay. **The shopfront line (v -564.85)
  is still the massing pass's estimate.** It is consistent with the pano, but nothing measured it.
- **Terrace:** concrete coping on the band (24.08-24.17). The terrace deck runs on past the E wall to the end pier
  (u 355.0-357.25, top 23.05, soffit 22.45). That matches the lidar level at 22.8-22.9 just behind the band there and
  the beam returns over it. Its open S and E sides get the band's dark-brick parapet to 24.10 with a coping. The
  arcade under it stays open to the end pier.
- **E face:** plain brick from the planted slope to the coping, with no openings (5198 pano), plus a downspout at the
  SE corner. **The E gap is a planted slope**, from a low retaining wall at the sidewalk up to the Tudor house
  way/27591588. Its sparse 19.4-23.0 lidar returns are shrubs, not a stair: an earlier draft of this pass modelled a
  street stair and a raised walk there, and the pano ruled them out. The slope and its retaining wall are landscape.
- **S face (back, grade 23.07-23.27; assumed):** the N face's 12-column system in 3 rows, and a solid back door at grade
  (u 349.7) with a concrete landing and a metal hood. Downspouts at both back corners.
- **W face (assumed):** in this grid DTD's link (roof 27.15, upstand to 28.2) covers v -566.0..-570.4, and DTD's
  E-gap walk (23.05) covers the rest to the back line. One single window in the top row over the link and two single
  columns in all three rows over the walk. The skin runs to grade everywhere; where DTD's link stands, it is hidden.
- **Roof:** a cast-stone coping ring 31.52-31.72 sits over the massing parapet. The parapet overhangs 0.25 m, so the
  coping reaches 0.29 m outside the walls and 0.34 m inside them. Under it the parapet reads as a small corbel over
  the 0.10 m skin. Joint flanges on the massing duct runs, a roof hatch, two vent stacks and two drains at the back.
  All are low, because the lidar has no returns over 31.4 at those spots.
- **Lettering:** none. No sign, office name or street number is legible on this building in either pano. "5123" and
  "5198 Margaret Morrison St" are Google's place cards, not signs. So there are no `SIGN_` panels. If a later view
  finds lettering, use a `SIGN_<n>` panel with `text` (real font glyphs at runtime), never strokes.

Materials (7, all shared names): `MAT_BrickRed`, `MAT_BrickBrown`, `MAT_RoofMembrane`, `MAT_Concrete`,
`MAT_MetalGrey`, `MAT_GlassDark` (double-sided), `MAT_MullionDark`.

### Renders (`renders/facades/`, WORKBENCH, eye 1.6 m over REF_terrain)

`A_pano_5123_h152.png` (the 5123 pano spot) matches the pano opening for opening: the storefront run, the 3
street piers, the band and frame rhythm, and the top row with its AC boxes. `B_pano_5198_h200.png` (the 5198 pano
spot) shows the blank E face, the end pier and the deck end. `F_oblique_ne.png` shows the roof, coping and ducts.

### Check (`hero.mjs verify` / `stats`)

```
iou_lidar_tolerant 0.8119 (massing 0.8066; still needs --accept-iou)   roof_residual_median_abs 0.03
roof_residual_p95_abs 0.54 (duct smear, unchanged)   roof_bias_median -0.03   cells_lidar_only_beyond_1m 120 (was 123)
cells_model_only_beyond_1m 0   iou_osm 0.737   model_max_z 32.20 vs dsm 32.19
triangles 5018, 39 objects, 7 materials, SHADOW 288 / 3000, COLLIDER 3263 / 16000, stats ok
```

The `--accept-iou` reason in the massing section still applies. The lidar-only cells are the same neighbours, pole
and street clutter, recounted to 120.

### For the review / export pass

- Take Google 3D of the S (back) and W faces. The window layouts there are assumptions.
- The shopfront line (v -564.85) and the arcade soffit (22.45) are still estimates.
- At integrate: check the seam with DTD at u 332.5. DTD's E end pier stands at about u 331.7-332.4 here, next to pier
  0 at 332.5-333.1 (DTD's review called its pier invented), and the two grids differ by about 1 deg.
- At integrate (task note, unchanged): `tree_hero_clash.py --hero disability_resources --fix`, `build_landscape.py`,
  re-check, then commit the tree fix with the hero.

## Export pass (2026-12-03)

The review fixes changed several numbers in the tables above. The band is now 21.90-23.85 with a coping to 23.92, the
soffit is 22.20 and the frame face is at v -562.97 (depth to -563.77). The frame's W end is at u 332.34, inside DTD's
end faces. There are 3 `SIGN_` panels, a fourth storefront door and an even 14-column S face. See REVIEW.md "Fixes
after review". The glb is `public/models/disability_resources.glb` and the manifest is
`data/heroes/disability_resources.json`. Integrate, the tree clash fix and the commit are still to do.
