# Welch House: massing notes (for the facade pass)

OSM way/27591484 (5110 Skibo Drive, `building=dormitory`, no `building:levels`). Collection `WELCH_HOUSE`,
massing in `WELCH_HOUSE_MASSING` (`src/massing.py`, re-runnable:
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/welch_house.blend --python blender/reference/welch_house/src/massing.py`).
The script rebuilds the collection, runs the lidar check and saves. `ref.json` and the `.blend` were created
fresh in this pass with `hero.mjs ref` / `hero.mjs blend`.

**At integrate (task note):** after `build_buildings.py`, run
`uv run --project pipeline python pipeline/tree_hero_clash.py --hero welch_house --fix`, then
`uv run python build_landscape.py` in `pipeline/`, re-run the check and commit the tree fix with the hero.
Expect clashes from the tree belt hugging the S eave (crowns 36-39 m from v -627.5 south, one right against the
chimney) and the small tree / shrub 4 m off the N wall (see "Not modelled").

## Facts

- CMU Housing: on "the Hill" (Margaret Morrison neighbourhood), one of the three **WHeSco** houses (Welch, Henderson,
  Scobell, about 200 residents together). Welch itself: **56 residents** (conference page and housing page; the
  housing page also says "under 90"), first-years, gender-inclusive, semi-suite singles and doubles, 3 RAs.
  Floor plans name a **First, Second and Third floor** (rooms x01-x14 on each); the **ground floor** holds the central
  lounges, laundry and kitchen. Central air (no window AC units expected). House colour maroon, symbol penguin.
- No construction year, architect or wall material is published on the CMU pages found. Henderson House (25 m
  south, same orientation) is an original Hornbostel dormitory rebuilt in 2003-04 inside its fieldstone walls; Welch
  may be of the same family, but **nothing confirms it**: the facade pass must take materials from imagery.
- Sources (published, for the manifest):
  - https://cmu.edu/housing/our-communities/residences/welch.html (floors, capacity, WHeSco, amenities)
  - https://www.cmu.edu/conferences/accommodations/portfolio/welch-house.html (capacity, room types)
- **Google Maps survey: only the top-down view loaded.** One render-lock burst; every tilted 3D view (heading 160,
  then retried in a fresh tab) and a Street View pano hung the tab (Chrome shared with other lanes). The facade pass
  must do the 8-heading obliques and Street View (Skibo Drive runs along the N side and round the W end).
  Top-down shows:
  - one broad **grey gable roof**, ridge along the bar, no dormers; small dark and white roof fixtures along the
    S slope (the three vents below) and the **chimney** as a dark block at mid-length on the S eave.
  - at the **NW corner, beside Skibo Drive, a separate low square flat-roofed enclosure with round fan units on top**
    (mechanical / condenser yard) and a blue object (dumpster or bin) west of it: the 28.0 flat surface in the lidar.
  - trees close along the whole S side (between Welch and Henderson) and a planted strip / courtyard N of the house
    toward Scobell House, which stands 15 m north (its S wall at v -601).

## Frame

Grid G: TH = +29.0 deg (CCW from east).
- u = x cos + y sin runs **along** the bar (ENE). Larger u is east.
- v = -x sin + y cos runs **across** it. Larger v is north (NNW, toward Skibo Drive / Scobell House).
- Inverse: x = u cos - v sin, y = u sin + v cos.

At 29.0 the per-2 m wall-face medians drift 0.01 deg (N wall) and -0.06 deg (S wall); at the OSM edge angle (28.8)
they drifted 0.2 deg (0.13 m over the length). The OSM outline is the roof outline shifted about 0.9 m north.

## Massing (all heights Z = NAVD88 - 272)

| Object | Plan (G) | Z | Evidence |
|---|---|---|---|
| `M_Walls` | u 221.20..256.72, v -626.75..-616.78 (35.52 x 9.97 m) | ground-1 (24.58) → roof underside +0.05 (36.58 N / 36.57 S at the long walls, 39.49 under the ridge) | 0.1 m histograms of wall-face returns under the eaves (z 28.8-35.8): N densest -616.9..-616.7 → -616.78; S densest -626.8..-626.6 → -626.75 (centre -621.77 = ridge v); W gable 221.1..221.4 → 221.20; E gable 256.6..256.8 → 256.72. One pentagonal prism: the gable walls run up to the roof underside, so the gable triangles are wall, not roof. |
| `M_Roof_N`, `M_Roof_S` | eaves v -615.92 (N) / -627.60 (S), rakes u 220.58 (W) / 257.44 (E), ridge v -621.73 | top: eave 36.83 (N) / 36.82 (S), ridge 39.74; slab 0.30 thick (vertical) | `src/measure.py`: planes on raw points (chimney and vents excluded, no outliers > 0.3 m): N 0.5012 (26.6 deg, rms 0.030, 3485 pts), S 0.4974 (26.4 deg, rms 0.043, 2857 pts), meeting at v -621.73, z 39.74. Raw ridge p50 39.63 / p95 39.70 (rounded cap), level end to end (p95 per 4 m 39.68-39.71). Eave extremes N -615.92 (36 strips, -616.04..-615.82); S -627.54 over the 12 strips clear of crowns → -627.60. Rakes W 220.58, E 257.44. **Overhangs:** N 0.86, S 0.85, W 0.62, E 0.72. Closed slabs: shingle top, `MAT_Soffit` underside, fascia and rake ends. |
| `M_Chimney` | u 236.55..241.15, v -626.85..-625.65 | ground-1 (25.81) → 39.10 | `src/profile.py`: returns run vertically 28.6 → 40.2 on a face at v -626.85 (0.10 m proud of the S wall) for u 236.55..241.15, so it is an **exterior chimney breast on the S wall rising through the eave**. Its top reaches back to v -625.65. The S eave is **missing** in front of it (no returns in v -627.4..-627.0 for u 237-241), so `M_Roof_S` is notched there (boolean). |
| `M_Chimney_Stack_W`, `_E` | u 236.55..238.35 (W), 239.55..241.15 (E); v as the chimney | 39.05 → 40.15 | Stack tops 40.1-40.2, with a 39.0-39.2 saddle between them (u 238.4..239.5). Flue caps / pots are facade detail. |
| `M_Vent_W`, `_C`, `_E` | W u 230.35..230.90 v -623.80..-623.25; C u 236.30..236.75 v -623.40..-623.00; E u 242.55..243.60 v -624.20..-622.85 | slab underside → 39.93 / 39.97 / 40.04 | `src/bumps.py`: clusters of returns 0.9-1.3 m above the fitted S plane, 1.2-1.6 m south of the ridge. Kind unknown (small brick stacks, vent hoods or plumbing stacks): `MAT_MetalGrey` placeholder. The E one is bigger (1.05 x 1.35 m) and may be a second small chimney. |

Grade, from the DEM (nearly flat):
- N side: 25.5-25.7 at the W half, a **raised 26.2-26.3 strip** along the N wall for u 231-256 (v -614..-609),
  0.6-0.7 m above the drive: a terrace / walk (entrance side?). Skibo Drive runs along the N and round the W end.
- S side: 26.7-27.0 along the wall, rising to 27.3-27.9 at v -630 (toward Henderson).
- W end: 25.6-26.0; E end: 25.8-26.3.
- Wall height to the eave line: about 10.5 m on the N, 9.9 m on the S.

**Floor heights (estimate, for the facade pass to check against window rows):** CMU names a ground floor plus First,
Second and Third. 10.5 m of wall over grade under a 36.8 eave fits a **ground floor partly below grade** (sill-level
or half-sunk windows, possibly areaways) plus three ~3.1-3.2 m storeys: Ground ≈ 24.8-25.0 (floor), First ≈ 27.0,
Second ≈ 30.2, Third ≈ 33.4, third-floor windows just under the eave. Gable triangles (2.9 m high) may hold a small
attic window or louvre. Check every number against Street View.

Key world points (x, y):

| Point | x, y |
|---|---|
| Roof corners SW / NE | 497.19, -441.97 / 523.77, -413.89 |
| Roof corners NW / SE | 491.53, -431.76 / 529.43, -424.10 |
| Ridge ends W / E | 494.34, -436.84 / 526.58, -418.97 |
| Wall corners NW / NE / SE / SW | 492.49, -432.21 / 523.55, -414.99 / 528.39, -423.71 / 497.32, -440.93 |
| N wall centre (Skibo Dr side) / S wall centre | 508.02, -423.60 / 512.85, -432.32 |
| W gable centre / E gable centre | 494.90, -436.57 / 525.97, -419.35 |
| Chimney face centre (S) | 512.81, -432.46 |
| Vents W / C / E | 503.99, -433.54 / 509.00, -430.40 / 514.88, -427.50 |
| Building centre | 510.44, -427.96 |

Materials used in the massing (names shared with other heroes):
- `MAT_BrickRed` (**replaced by `MAT_BuffBrick` in the facade pass**): walls and chimney. **Placeholder**: the wall material is not known (brick, stone, or stone base
  under brick like Henderson/Boss). Re-assign in the facade pass from imagery.
- `MAT_RoofShingle`: grey roof (top-down). Rename to `MAT_Slate` if Street View shows slate.
- `MAT_Soffit`: eave/rake underside, fascia, slab ends.
- `MAT_MetalGrey`: the three vent stacks (placeholder; switch to brick if they are small chimneys).

## Not modelled (lidar-checked)

- **Mechanical enclosure W/NW of the W gable**: flat 27.9-28.2 surface, 2.3-2.6 m over grade, u 216..221, v
  -626..-609 (world around 489.3, -433.1), points flat within 0.3 m; Google top-down: square flat roof with round fan
  units. Separate from the house and outside its OSM outline: landscape / site item.
- **Sparse returns 0.3-1.4 m off the W gable** at z 29-34 (u 219.8..221.0, v -623.5..-620.5), 1-3 points per
  0.25 m cell: an open structure (fire escape, exterior stair, or a pipe/vent run). Check in Street View.
- **Object 4 m off the N wall**, u 239..245, v -613..-609 (world around 507.9, -417.1), top 30.0-30.5 (4.2-4.6 m over
  grade), returns down to 28.2 inside: most likely a small tree or large shrub; possibly an entrance canopy with
  foliage. Check in Street View (it sits on the raised N strip, a plausible entrance position).
- **Dome 0.5-2.5 m off the E gable**, u 257.2..259.4, v -620..-616 (world around 525.5, -415.3), top 29.4-29.7:
  shrub or a small entrance canopy at the E end.
- Low 27.1-28.2 returns along v -613..-609, u 216..228: hedges / shrubs (or part of the mechanical yard).
- Tree belt along the S side (crowns 36-39 from v -627.5 to -633, one dense crown against the chimney at
  u 239-243, v -627..-629), and Scobell House north of v -601.

## Lidar check (hero.py verify)

```
iou_lidar_tolerant 0.7411 (gate 0.95: MISSED, waiver needed)    roof_residual_median_abs 0.171 (target 0.15: missed)
roof_residual_p95_abs 0.321                                       roof_bias_median -0.166
cells_lidar_only_beyond_1m 189                                    cells_model_only_beyond_1m 0
model_max_z 40.15 vs dsm_max_in_footprint 40.14                  triangles 128 (shadow 126, collider 126)
```

**IoU.** `src/iou_cells.py` (approximation outside Blender, 179 of the 189 cells) classes the lidar-only cells:
- **134 TREE** (raw-point spread p90-p10 > 1 m): the S tree belt (v -627..-633, full length), the crowns W of the
  W gable (u 214-216, on the slope toward the golf course), the N small tree / shrub (u 240-245) and the NW hedges.
- **38 FLAT**: 15 are smooth crown tops in the same S belt (v -629.5..-632.5, 32-38.4, 5.5-11 m over grade, beyond
  the S eave edge at -627.6), 2 crown tops W of the W gable (40.5), 4 low crowns off the SE corner (28.7-32.5,
  u 259-263), and 17 the N object and the N hedge line (27.7-30.5).
- **7 MECH**: the flat mechanical enclosure W of the W gable.

None is Welch House structure. The model has no model-only cells.

Suggested `--accept-iou` reason: "lidar-only cells are the tree belt along the S eave, the crowns W of the W gable and
off the SE corner (134 rough cells + 21 smooth crown tops), the small tree/shrub and hedges N of the N wall (17), and
the separate flat-roofed mechanical enclosure W of the W gable (7) (src/iou_cells.py); 0 model-only cells".

**The roof median 0.171 is the DSM's max-of-cell bias on 26.5 deg slopes, not a geometry error.**
`src/dsmcheck.py` shows, on 241 slope cells (chimney, vents and wall-face cells excluded):
- The DSM equals the maximum of the raw points in the centred 1 m cell (median difference -0.01).
- That maximum sits +0.26 above the model planes. On a 0.50 slope, the upslope corner of a cell rotated 29 deg is
  0.34 m above its centre.
- The median raw point sits +0.001 above the model (p10 -0.02, p90 +0.02): the planes are on the points.

As on Boss, Henderson, Newell-Simon and Tepper, the roof stays on the points and is not lifted to chase the DSM.

## Helper scripts (`src/`, run from `blender/reference/welch_house` with `python` or `uv run --project ../../../pipeline python ...`)

- `measure.py`: orientation, wall-face histograms, eave/rake extremes and the roof-plane fit (writes `_planes.npy`).
- `bumps.py`: returns above the fitted planes (chimney, vents) and the vent extents.
- `profile.py u0 u1 v0 v1 u|v step`: vertical point profiles; `wallmap.py ...`: point counts per (u, v) cell.
- `zgrid.py u0 u1 v0 v1 step [TH] [max|p50|min|n]`, `demgrid.py ... [dem|dsm]`, `fit.py edge|level ...` (TH 29.0).
- `dsmcheck.py`, `iou_cells.py [-v]`: the two verify explanations above.
- `_pts.npy`, `_dem.npy`, `_dsm.npy`, `_planes.npy`: regenerable caches of ref.json / measure.py (not source).

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/welch_house.blend --python blender/reference/welch_house/src/facades.py`. It re-execs
massing.py (no save), rebuilds `WELCH_HOUSE_FACADE_{N,S,E,W}`, `WELCH_HOUSE_ROOFS`, `WELCH_HOUSE_TRIM_DETAIL`,
`WELCH_HOUSE_FIRE_ESCAPE_DETAIL` and `WELCH_HOUSE_SIGN_DETAIL` (every detail object has `cm_collide = 0`), adds box UVs,
runs the lidar check and saves. Every wall gets a skin proud of its massing face with recessed openings: fieldstone
0.16 m, brick 0.12 m, glass 0.02 m (0.10 m reveals). Massing geometry is unchanged.

**Massing material change (massing.py):** `MAT_BrickRed` → `MAT_BuffBrick` (walls, chimney); `MAT_Soffit` and
`MAT_MetalGrey` folded into `MAT_DarkBronze` (eave underside / fascia, the three S-slope stacks). The model now uses
**7 materials**: `MAT_BuffBrick`, `MAT_Fieldstone`, `MAT_CastStone`, `MAT_GlassDark`, `MAT_DarkBronze`, `MAT_DoorGreen`,
`MAT_RoofShingle` (colours as Henderson / Baker / Smith use them).

### Evidence (viewed only, nothing saved)

- **Street View, Sep 2022** (one render-lock Chrome session; Skibo Drive has coverage on the N side and round the W end):
  - pano 11 m off the N wall (40.441268, -79.9396044; local u 236.6, v -604.9), heading 151 = square-on to the N face,
    plus 100 and 210 along it;
  - NE pano (40.4413477, -79.9393894), heading 200: the E part of the N face, the NE corner;
  - W lane between Scobell and Welch (40.4412061, -79.939805), heading 75: NW corner, yard fence, fire escape;
  - NW pano (40.4412624, -79.9399085), heading 150 at fov 35: the W gable with its fire escape and the yard.
  - No coverage of the S face (tree belt toward Henderson) or of the E gable (it faces Hamerschlag House's corner;
    the E pano at 40.4413066, -79.9393066 sees only the drive between Hamerschlag and Scobell).
- **Google 3D obliques:** the tilted-view URLs again landed hundreds of metres off target; not used.
- Measuring: the Street View viewer's `fov` is the **vertical** fov (90 = f 319.5 px on a 639 px tall view). On the
  square-on N pano, x is linear in u along a row; the scale came from the W corner (u 221.20) and the entrance axis
  (assumed at the wall centre, u 238.96: the E/W column offsets came out symmetric to 0.1 m, and the S chimney is
  centred there too). Heights: pinhole solve (f 319.5, pitch 15) with the soffit/wall junction at 36.96: camera
  11.2 m off the wall (the pano position says 11.8), eye 27.0. Expect 0.1-0.2 m on any one number.

### What was built

- **Walls:** pale buff brick (`MAT_BuffBrick`) over a **rubble fieldstone base** with a cast-stone **water table** at
  27.56-27.72. Patterned-brick **corner pilasters** (0.9 m, 0.03 proud) from the water table to a **frieze band**
  36.40 → soffit (Street View: basket-weave pilasters and a vertical-brick frieze at the corners).
- **Window rows** (sill-head): 1st 28.68-30.38, 2nd 31.70-33.38, 3rd 34.62-36.33 (floors ≈ 27.8 / 30.8 / 33.8; the
  ground floor sits ~1 m below grade). Regular windows 1.30 x 1.70, dark-bronze frames with a meeting rail
  (1-over-1), cast-stone sills; narrow singles 0.62 wide, no rail. Basement windows in the stone (head 27.40, sill
  grade + 0.2, only where ≥ 0.45 m fits: the N face and the W gable; none on the S, where grade is 26.7-27.0).
- **N face (Skibo Drive), symmetric about u 238.96:** per side from the axis, a triplet at ±3.0 / 5.3 / 7.4, a narrow
  single at ±10.05, a pair at ±12.7 / 14.8, then 2.3 m of plain brick to the corner pilaster; 12 columns x 3 rows
  plus 10 basement windows. Downspouts at ±9.13.
  - **Entrance:** a cast-stone round-arched surround (outer r 2.15, spring 30.65, top 32.80, 0.08 proud) round an
    arched opening (r 1.30, spring 29.95, fanlight top 31.25); glazed green double doors with sidelights 26.62-28.90;
    the cast-stone lintel 28.95-29.45 carries **`SIGN_1` = "WELCH HOUSE"** (the lettering cut in it); a fanlight with
    five radial bars and a half-round hub; two globe lamps on brackets at ±1.85 (z 28.7); a cast-stone stoop (top
    26.62, 2.2 m deep) and two steps down to the walk (DEM 26.3 at v -613), green handrails both sides.
  - **Oval window** centred over the entrance in the top row: horizontal, 2.30 x 1.32 outside the cast-stone ring,
    glass 1.84 x 0.88, with a cross bar.
- **S face** (not seen): the N face's columns and rows, the chimney breast in place of the entrance; the two columns
  beside the chimney are 1.0 wide at ±3.25 so they clear it. Downspouts at ±9.13. The skin, water table and frieze
  stop at the chimney.
- **Chimney:** fieldstone base + water table, buff brick to the 39.10 saddle, two stacks with cast-stone caps
  (top 40.13, under the lidar 40.15). No flue pots (they would rise over the DSM max).
- **W gable:** one window column at v -619.3 (rows 1-3 + a basement window); **fire-exit doors** at v -622.0 on each
  landing; a **green steel fire escape** (Street View from the NW; lidar: sparse returns 0.3-1.4 m off the gable,
  v -623.5..-620.5, z 29-34): three grated landings at 27.80 / 30.82 / 33.76 (u 219.74-221.07, v -623.6..-620.4) with
  outer rails, two 45° flights between them and a last flight south to grade at v -626, two posts to grade.
- **E gable** (not seen): two window columns at v -624.2 and -619.3, rows 1-3 (+ basement where grade allows).
  **Assumed.**
- **Mechanical yard** NW of the W gable (the massing pass's "not modelled" enclosure): lidar flat top 27.9-28.2 over
  u 215.0-220.0, v -619.9..-610.8; Street View: beige louvred panels on a low buff-brick wall; top-down: flat top with
  round fan units. Modelled solid (it collides): brick plinth to 26.75 with a cast-stone cap, louvred panels to 28.00
  (`MAT_CastStone`, louvre slats as detail), a dark grille top with four near-flush fan rims.
- **Roof:** grey shingle kept; dark-bronze box gutters on both eaves (the S one broken at the chimney notch),
  downspout heads, a shingle ridge cap. The three S-slope stacks stay as massing (now `MAT_DarkBronze`).

### Answers to the massing pass's open questions

- Wall material: **buff brick over fieldstone**, not red brick.
- Sparse returns off the W gable: **a fire escape** (modelled).
- Object 4 m off the N wall (u 239-245, top 30.0-30.6): **a red-leaved Japanese maple** just E of the entrance steps
  (Street View), not a canopy. The E-end dome: shrubs. Neither is modelled.
- The 28.0 flat surface W/NW of the W gable: **the mechanical yard** (now modelled, see above).
- Floor heights: as estimated (ground floor part-sunk; rows above).

### Not modelled / uncertain

- The S face and E gable layouts are assumed (not seen). The fanlight's real tracery is more ornate than five bars.
- Two maroon plaques beside the doors (wording unreadable) have no `SIGN_*`.
- The retaining wall and dumpster enclosure W of the yard, the site stairs down to Skibo Drive, the lamp posts.

### Check

- Renders (EEVEE, in the render lock), in `renders/`:
  - `f_n_front.png`: the square-on N pano spot (eye 1.6 m over REF_terrain). Columns, rows, entrance, oval and
    downspouts line up with Street View.
  - `f_ne_corner.png`: the NE pano spot, heading 200: the corner pair + basement pair, narrow single, triplet.
  - `f_nw_gable.png`: the NW pano spot, heading 150: the W gable, fire escape and the yard in front.
  - `f_w_lane.png`: the W lane spot, heading 75.
  - `f_entrance.png`, `f_s_aerial.png`, `f_nw_aerial.png`: close-up and aerial checks.
- **`hero.mjs verify`** (verify.json):
  - `iou_lidar_tolerant` **0.7759**, up from 0.7411 (skins and the yard). The gate is still missed for the reasons
    above, so a waiver is still needed. `iou_lidar` 0.6061, `iou_osm` 0.767.
  - `roof_residual_median_abs` 0.171, `p95` 0.321, `roof_bias_median` -0.166 (unchanged: the roof is the massing).
  - `cells_lidar_only_beyond_1m` 166, down from 189 (the yard's cells now match).
  - **`cells_model_only_beyond_1m` 3**, up from 0: world (488-490, -436), u 215.4-218.1, v -617.9..-619.4 = the S
    half of the **mechanical yard**. The lidar sees it there (DSM 28.0-28.2) but only 2.25-2.40 m over the rising
    grade (DEM 25.7-26.0), under verify's 2.5 m lidar threshold, while the model's 28.00 top is over its 2.0 m model
    threshold. A real structure, not an overshoot. Dropping the yard (the `yd` / `fb` block in facades.py) returns
    this to 0 and loses the 23 matched cells; the review should decide.
  - `model_max_z` 40.15 vs DSM 40.14.
- **`hero.mjs stats`:** ok, **5842 triangles**, 23 objects, 7 materials, `SIGN_1`; SHADOW 126 tris, COLLIDER 4367 tris.
- Suggested `--accept-iou` reason (updated): "lidar-only cells are the tree belt along the S eave, the crowns W of the
  W gable and off the SE corner, the Japanese maple and hedges N of the N wall (src/iou_cells.py); 0 model-only cells
  on the house (3 on the low mechanical yard, which stands 2.25-2.4 m over grade, under the 2.5 m lidar threshold)".
