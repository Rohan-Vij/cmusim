# Disability Resources (CMU EMS house): independent fidelity review

Reviewer pass 3, 2026-12-03 (resumed run; the first review attempt was stopped before it wrote this file). I did not
build this model and changed nothing in it. Every probe and render ran from read-only scripts in Blender `-b` with no
`save_mainfile`. The .blend (saved 14:24) has not changed since the facade pass. Scripts in `renders/review/`:
- `audit.py` (from the earlier attempt, re-read): object audit, massing closure, coplanar scan, lidar-only classes. Output
  in `audit.txt` and `lidar_only.json`.
- `multi.py`: WORKBENCH renders. `NB=1` links Delta Tau Delta, Margaret Morrison Apts and mm_house_27591588 read-only.
- `review2.py` (new): `multi.py` plus `se2` (the old `se` camera stood inside the Tudor house), `seam` and `band`.
- `pano.py`: the model from the two Street View pano spots (vertical fov 90, 1536 x 695).
- `junction.py`: faces of both models at the DTD joint (u 330.5-334).

Every render and the Chrome session held a `render-lock.mjs` slot (owner `disability_resources`). The slot left by the
stopped run (dead pid 12916) was re-entered and released at the end.

Frame: grid G (+29.1 deg) from NOTES.md. u runs along Margaret Morrison St (larger u = ENE), v across it (larger v =
the street). Model: `DISABILITY_RESOURCES`, 39 mesh objects, 5,018 tris, 7 materials, 0 signs.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run: identical to the facade pass (below).
- The raw lidar (`src/_uv.npy`) profiled along the street frame: band/parapet top, frame face, beam top, deck.
- Street View Nov 2024, viewed only (nothing saved or traced):
  - pano "5123 Margaret Morrison St" (world about (567.1, -318.3)) at heading 152 / fov 90, heading 118 / fov 90, and
    headings 150 and 128 at fov 35 (storefront close-ups);
  - pano "5198 Margaret Morrison St" at heading 200 (the E face and the E gap).
- Google Maps 3D, viewed only: from the SSE (heading 331, tilt 55-62, about 45-60 m out). This is the first 3D view of
  this building in the run: the S face and the roof.

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | The body walls sit on the wall-return peaks on all four sides, the roof is dead flat at 31.27 (median residual 0.03), the beam top is 26.65 (lidar p50 26.54, p90 26.66) and the deck is 23.05 (lidar p50 23.08). Two street-frame heights are off: the band top / coping is 0.25 m high, and the frame face is 0.12 m proud (defect 2). |
| Massing | 4 | Flat-roofed brick block, parapet with overhanging coping, terrace deck, open street frame with band, beam, piers and end pier, two duct bars with S branches. All agree with Street View and Google 3D. The band proportions are wrong (defect 1). |
| N face (street) | 4 | Above the terrace it matches pano 5123 opening for opening (twin / single pattern, AC boxes, the top row above the beam). At street level the three piers (0, 4, 6), the full-height E end pier and the run of shop windows and doors line up with the pano to about 0.5 m. Missing: a second louvred door W of the glass door (defect 4), the legible window lettering (defect 3) and the pendant lamps (defect 8). |
| S face | 3 | Assumed. Google 3D from the SSE shows 3 rows of punched windows with many AC units, about 13-15 openings per row in an even rhythm. The model's 12-column twin / single system reads close to that at this resolution. The back door and landing are unconfirmed (MM Apartments hide the bottom row). |
| E / W faces | 4 | E face: blank brick from the planted slope to the coping, confirmed in pano 5198 at heading 200. W face: hidden behind DTD's link and walk, so the assumed windows cost little. |
| Roofs | 4 | White membrane, light coping ring, two T-shaped duct runs with their branches toward the S. The branch positions agree with Google 3D to within about 0.5 m. Dark roof hatch, vents and drains. |
| Ground contact | 4 | Every skin, pier and storefront reaches below the DEM. The shop doors meet the arcade floor (`n_close`), and the back door sits at grade 23.07-23.27 (`se2`). There are no floating doors. |
| Joint with Delta Tau Delta | 2 | `seam.png`: a 0.12 m dark slot runs from the street to the beam between DTD's E end pier (u 331.67-332.38) and pier 0 (u 332.50-333.10). The band bottom steps (21.70 here vs DTD 21.90) and so does the band top (24.17 vs 23.92), and the frame faces step by 0.12 m (defect 2). |
| Model quality (web) | 4 | 5,018 / 60k tris. Glass naming ok (`MAT_GlassDark`, the only glass, double-sided), opaque materials back-face culled. SHADOW 288 / 3,000, COLLIDER 3,263 / 16,000, 0 boxed. All 24 massing volumes are closed (0 non-manifold edges, positive volume). TRIM_DETAIL and roof-detail objects have `cm_collide = 0`. Two small coplanar overlaps (defect 6). |
| Signs / lettering | 2 | `SIGN_` count is 0, but the storefront has legible real lettering (defect 3). The facade pass's "no lettering" is wrong. |

## Lidar metrics

`hero.mjs verify disability_resources`, re-run 2026-12-03, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.03 m | <= 0.15 ok |
| roof_residual_p95_abs | 0.54 m | <= 1.0 ok (the DSM smears the narrow duct bars into their neighbour cells) |
| roof_bias_median | -0.03 m | |
| iou_lidar (raw) | 0.6975 | |
| iou_lidar_tolerant | **0.8119** | gate >= 0.95 missed (needs a waiver), target >= 0.97 missed |
| iou_osm | 0.7366 | the OSM outline is about 1 m N of the walls; the frame and arcade lie outside it |
| cells lidar-only > 1 m | 120 | see below |
| cells model-only > 1 m | 0 | ok |
| model_max_z / dsm_max | 32.20 / 32.19 | |

The 120 lidar-only cells by class (`audit.py`): 48 multi-return (the utility pole, wires and street clutter in front of
the terrace, and the MM Apartments wall spread), 23 solid > 4 m (19 are Delta Tau Delta's link block, terrace and frame
at u 326.9-331 and 4 are the pole), 12 Delta Tau Delta outline, 11 low < 4 m (pavement clutter and DTD's E-gap walk at
u 329-330.5), 11 Margaret Morrison Apartments, 8 way/27591588 (the Tudor house, u 359.5+), and 7 DSM-only. None is this
building's structure, and the model has 0 model-only cells. The IoU miss is the 6 m check ring taking in three
neighbours within 5 m, so the export needs `--accept-iou`. The NOTES reason still holds; recount it after the fixes.

## Prioritized defects

### HIGH

None. The block, roof, frame rhythm and storefront are right. What is left is proportion, detail and the joint.

### MEDIUM

**1. The street band is too deep: its bottom is too low and its top too high, so the arcade reads squat.**
- **Where:** `M_Band` (u 332.50-357.25, v -563.65..-562.85, z 21.70-24.10), `F_Band_coping` (24.08-24.17), `F_DeckEnd`
  parapet (to 24.10), and the upper piers `M_Pier_k_Up` (from 24.10). Compare `pano_5123.png` / `band.png` with the
  pano.
- **Evidence:**
  - Lidar band and parapet top, measured in 1 m bins between the piers (u 334-354, v -563.9..-562.6): maxima 23.81-24.01,
    typically 23.85-23.95. DTD's band and parapet coping top is 23.92. The model's coping top is 24.17, 0.25 m high.
    The NOTES' "band-top returns 24.0-24.3" are the pier feet.
  - Street View 5123 at heading 152: the band bottom sits at 25-27% of the span from the band top to the pier foot. The
    model render from the same spot puts it at 37%. Solving with the same camera gives a real band bottom of about
    22.1-22.2. A tighter fov-35 view gives 21.7-22.1, depending on the lens. DTD has it at 21.90. In the pano the band
    underside meets the shopfront wall almost flush with the arcade soffit; there is no deep downstand.
- **Fix** (`massing.py` M_Band / M_Pier_k_Up, `facades.py` band coping and DeckEnd):
  - Set the band to 21.90-23.85 and the concrete coping to 23.85-23.92. That matches DTD exactly and the lidar.
  - Extend the upper piers down to 23.85, keeping their top at 25.95.
  - Bring the `F_DeckEnd` parapet and coping to the same 23.85 / 23.92.
  - The street piers 0, 4 and 6 and `M_EndPier_E` run to the new band bottom.
  - Row 1 sills (24.25) stay clear of the coping.

**2. The joint with Delta Tau Delta: a dark slot, and steps in the band and frame face.**
- **Where:** u 332.38-332.50, z 17.3-26.65 (`seam.png`, `nw_seam.png`). DTD: `M_Frame` / `F_Terrace` end pier
  u 331.67-332.38, front face v -562.97. Here: `M_Pier_0_Low` / `M_Pier_0_Up`, `M_Band`, `M_Beam` W ends at u 332.50,
  front face v -562.85.
- **Evidence:**
  - `junction.py` prints DTD's E faces at u 332.37-332.38 and ours at 332.50, which leaves a 0.12 m open slot with sky
    showing through it, from the street up to the beam.
  - The lidar frame-face peak is at v -563.1..-563.0 on both buildings. DTD is at -562.97, while this model is 0.12 m
    proud at -562.85.
  - In the pano the band, beam and frame run on as one flush plane across the joint. DTD's review called DTD's E end
    pier invented, but its export kept it. The lidar and the pano both put the real pier here, at u 332.5-333.1.
- **Fix:**
  - In this lane, run the W ends of `M_Band`, `M_Beam`, `M_Pier_0_Low/_Up`, `M_Deck` and `F_Band_coping` to u 332.40.
    They then tuck 2 cm into DTD's end faces, so the slot closes and no coplanar face is left.
  - Move the frame's outer face (band, beam, piers, end pier) from v -562.85 to v -562.97, so it is flush with DTD and
    on the lidar face.
  - Defect 1 makes the band heights the same as DTD's.
  - At integrate, note that DTD's E end pier and DR's pier 0 now read as one wide pier. Removing DTD's pier is a DTD
    change, not this lane's.

**3. The storefront has legible real lettering, and the model has no `SIGN_` panels.**
- **Where:** the shop windows in `F_Shop_skin` (glass at v -564.82).
- **Evidence:** Street View 5123, Nov 2024, headings 150 and 128 at fov 35:
  - Shop window u 342.05-345.65: a white window decal, "Carnegie Mellon University" over "The Intersection Lounge",
    across the upper middle of the glass at about z 19.9-20.3.
  - Shop window u 347.40-350.30 (E of pier 4): a decal reading "Carnegie Mellon University" over "Emergency Medical
    Service" (CMU EMS), with the lower words partly hidden by bikes and reflections.
  - Shop window u 334.05-337.40: the street number "5140" in white on the glass, at about u 335.0, z 20.0.
  - A small red-on-white "FDC" plaque on the brick E of the Intersection Lounge window. It is optional.
- **Fix:**
  - Add flat panels 5-10 mm proud of the glass (v about -564.80), each ≤ 48 tris, with `text`:
    - `SIGN_1`: `Carnegie Mellon University\nThe Intersection Lounge`, about 2.4 x 0.45 m, centred at u 343.9, z 20.1;
    - `SIGN_2`: `Carnegie Mellon University\nEmergency Medical Service`, about 1.9 x 0.45 m, at u 348.9, z 20.1;
    - `SIGN_3`: `5140`, about 0.5 x 0.15 m, at u 335.0, z 20.0.
  - Give the panels an existing material (`MAT_MullionDark`) so the pack stays at 7 meshes. Do not use a `Glass`
    material, or night lighting will treat the decals as windows.
  - The runtime draws real font glyphs. Never use strokes or boxes.
  - The styles (white text, small size) belong in `data/signs.json`, which is shared. Leave them to integrate, or keep
    the default style.

### LOW

**4. A second louvred door between the glass door and the W shop window is missing.**
- **Where:** `F_Shop_skin` / `F_Shop_detail`, plain brick at u 337.40-340.35.
- **Evidence:** in pano 5123 (heading 150, fov 35, and heading 152) a dark door with a grey louvre panel over it stands
  just E of the "5140" window, behind the two utility poles. Its edges are at about u 337.6-338.8, and two small wall
  louvres sit high on the brick beside it.
- **Fix:** add a door of about 0.95 m at u 337.75-338.70, matching the existing louvred doors: leaf to 20.05, louvre
  to 20.80, `MAT_MullionDark` / `MAT_MetalGrey`. Check it against the pano.

**5. The S face rhythm is assumed.**
- **Where:** `F_S_skin` / `F_S_detail`.
- **Evidence:** Google 3D from the SSE shows 3 rows with an even spacing of about 13-15 openings per row, many with AC
  units. The model has 12 per row in the N face's paired twin / single system. The ground row and back door are hidden
  by MM Apartments.
- **Fix:** optional. Re-space the S face at an even rhythm of about 14 openings, mixing single and twin widths, with no
  pier-driven gaps. Otherwise record "S face assumed" in the manifest `note`.

**6. Coplanar faces with different materials or objects.**
- The `M_Beam` and `M_EndPier_E` top faces coincide at z 26.65 over u 357.25-358.10 (0.85 x 0.8 m). This z-fights
  from above. **Fix:** stop the beam at u 357.25 so the end pier caps it, or drop the end pier top to 26.64.
- `F_S_detail` (concrete landing) and the `F_S_skin` concrete overlap at z 23.3 at the back door, u 349.75
  (0.59 x 0.93 m). **Fix:** raise the landing top by 0.01 m or drop the duplicate face from the skin.
- The `M_Deck` / `F_DeckEnd` overlap at u 355.00-355.05 (top 23.05, end face) is small. Start `F_DeckEnd` at u 355.05.
- The `F_Roof_copings` / `F_Roof_detail` hit at 31.72 is a false positive: the bbox test sees the hatch top inside the
  coping ring's box. The duct, parapet and store bottoms that sit on other faces are hidden.

**7. The front-face numbers from the massing pass that are still estimates.**
- The shopfront line (v -564.85, a 1.2 m clear arcade behind the piers) and the arcade soffit (22.45) were set from
  Street View, and nothing measures them.
- The pano is consistent with them. After defect 1, keep the soffit at or just above the new band bottom (21.90-22.45);
  do not leave a downstand deeper than about 0.3 m.
- **Fix:** none required. Say so in the manifest `note`.

**8. Lighting detail.**
- The real storefront has a dark gooseneck / pendant lamp hanging in front of each shop bay at about z 21.8. The model
  has flush downlights in the soffit.
- **Fix:** optional. Small pendant shades (`MAT_MullionDark`, `cm_collide = 0`) at the bay centres u 335.7, 343.9 and
  348.9, at v -564.4.

**9. Site items for integrate or landscape, not this hero:**
- the utility poles and wires at u 339.6-341 in front of the terrace;
- the "CMU Emergency Vehicle Parking Only" and parking signs at the kerb;
- the bike racks and planters;
- the planted slope and its retaining wall in the E gap;
- `tree_hero_clash.py --hero disability_resources --fix` (task note). The lidar shows no crowns over the building, so
  expect only pole or wire candidates.

## Notes for the export lane

- **Fix order:**
  1. Defect 1 (band heights).
  2. Defect 2 (close the DTD slot and move the frame face to -562.97).
  3. Defect 3 (`SIGN_1..3`).
  4. Defect 4 (door).
  5. Defect 6.
  6. Defects 5, 7 and 8 are optional or go into the manifest note.
- **After the fixes:**
  - Re-run `facades.py`; it re-execs `massing.py`.
  - Run `renders/review/audit.py`: massing closed, coplanar list without the beam/end-pier and landing pairs.
  - Inside the render lock, with `NB=1`, render `pano.py` and `review2.py -- <abs outdir> seam band se2`. Pass an
    absolute output path: a relative one lands in `C:/blender/...`.
  - Then run `verify` (recount the waiver), `stats` (expect `signs: 3`), `export` and `pack`.
- **Budgets:** plenty of room (5.0k / 60k tris, collider 3.3k / 16k). Keep to the existing 7 materials so the pack
  stays ≤ 8 meshes.
- **Waiver reason (recount after the fixes):** "lidar-only cells are the neighbours inside the 6 m check ring (Delta
  Tau Delta's link block, frame and body W, way/27591588 E, Margaret Morrison Apartments' N wall S) and the utility
  pole, wires and street clutter in front of the terrace (renders/review/audit.py: 120 cells, 0 model-only)".
- **Manifest `note`:**
  - The S and W window layouts are assumed (S agrees with Google 3D at low resolution).
  - The shopfront line and the arcade soffit are estimates.
  - The OSM name "Disability Resources" is out of date: the house is now CMU EMS and The Intersection Lounge, street
    number 5140 on the glass.
- **Integrate (task note):**
  - After `build_buildings.py`, run `uv run --project pipeline python pipeline/tree_hero_clash.py --hero
    disability_resources --fix`.
  - Then run `uv run python build_landscape.py` in `pipeline/` and re-check to 0 unresolved.
  - Commit the tree fix with the hero.

## Fixes after review (export pass, 2026-12-03)

All fixes are scripted in `src/massing.py` and `src/facades.py` (re-run `facades.py`; it re-execs `massing.py`).
The pre-fix scripts are kept as `src/massing_prefix.py.bak` and `src/facades_prefix.py.bak`. Renders after the fixes
(WORKBENCH, `NB=1`, inside the render lock) are in `renders/fix/`: `seam`, `band`, `se2`, `n_close`, `arcade`,
`nw_seam`, `s_back`, `pano_5123`, `pano_5198`. The audit re-run is `renders/review/audit_after_fix.txt`, and the DTD
joint probe is `renders/review/junction_after_fix.txt`.

| # | Defect | Fix |
|---|---|---|
| 1 (M) | Street band too deep | `Z_BAND_BOT` 21.70 → 21.90 and `Z_BAND_TOP` 24.10 → 23.85. The concrete coping is now 23.83-23.92, and the upper piers start at 23.85. The `F_DeckEnd` parapets and coping follow the same constants. The street piers 0, 4, 6 run to 21.90. These are DTD's heights exactly (`junction_after_fix.txt`: DTD band 21.90-23.85, coping to 23.92). |
| 2 (M) | DTD joint slot, steps, face 0.12 m proud | `V_FRONT` -562.85 → -562.97 and `V_BAND_IN` -563.65 → -563.77, so the depth stays 0.8 m and the face is flush with DTD's frame (-562.97..-562.95, depth to -563.77). New `U_FRAME_W` 332.34: the W ends of `M_Band`, `M_Beam`, `M_Deck`, `M_Pier_0_Low/_Up` and `F_Band_coping` stop 3-4 cm inside DTD's E end faces (332.37-332.38). The review's 332.40 would have left a 2 cm slot. `seam.png` and `pano_5123.png` now show one continuous band, beam and coping across the joint. DTD's E end pier and pier 0 read as one wide pier, which is recorded in the manifest note. |
| 3 (M) | No lettering | `SIGN_1` "Carnegie Mellon University\nThe Intersection Lounge" (u 342.70-345.10, z 19.875-20.325), `SIGN_2` "Carnegie Mellon University\nEmergency Medical Service" (u 347.95-349.85, same z), `SIGN_3` "5140" (u 334.75-335.25, z 19.925-20.075). Each is a 12-tri box, 1 cm thick, in `MAT_MullionDark`, with `cm_collide = 0`. It sits just in front of the shop-window mullions (w 0.115-0.125 from the storefront line; the mullions stand to 0.11), because a panel 5-10 mm off the glass would be cut by them. The runtime draws real font glyphs. Styles in `data/signs.json` are left to integrate. |
| 4 (L) | Missing louvred door | A dark door (no glass) at u 337.75-338.70, leaf to 20.05 and louvre to 20.80, the same as the other storefront doors. |
| 5 (L) | S face rhythm | Re-spaced to 14 single openings (0.95 m) at an even 1.61 m pitch in all 3 rows, AC units on about a third. The back door is the 11th column (u 349.4). The downspouts moved to 0.25 m from the corners, clear of the end openings. The layout is still assumed and is noted in the manifest. |
| 6 (L) | Coplanar overlaps | `M_Beam` now stops at the end pier's W face (u 357.25), so the end pier caps it. The back-door landing top is now 3 cm over the door line, which buries the threshold. `F_DeckEnd` starts at `M_Deck`'s E end (u 355.05), with no overlap. The audit's remaining Beam/EndPier, Deck/DeckEnd and Band/DeckEnd entries are its world-axis bbox test on rotated faces that only share an edge, or tops hidden under the coping. The S landing pair is gone. |
| 7 (L) | Shopfront line and soffit are estimates | The soffit was raised 22.45 → 22.20, so the band hangs 0.30 m below it. The shopfront line is unchanged (v -564.85). Both are recorded as estimates in the manifest note. |
| 8 (L) | Pendant lamps | Dark pendant shades (0.3 x 0.3 m, z 21.80-21.95) on thin stems from the soffit at u 335.7, 343.9 and 348.9, v -564.4, in `F_Street_detail` (`cm_collide = 0`). |
| 9 (L) | Site items | Left to integrate and landscape, and listed in the manifest note. |

Re-check after the fixes:
- `hero.mjs verify --accept-iou`: iou_lidar_tolerant 0.8119, roof median 0.03, p95 0.54, 120 lidar-only cells and 0 model-only cells, all unchanged. The waiver reason carries the recount.
- `hero.mjs stats`: ok. 5,410 tris, 42 objects, 7 materials, signs `SIGN_1..3`, SHADOW 288, COLLIDER 3,563 (0 boxed, no collapse).
- Pack (`--glass-id`): ok. 183.4 kB, 7 meshes / 7 primitives, 5,374 tris, 3 signs kept as their own nodes.
