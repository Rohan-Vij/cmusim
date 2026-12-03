# Boss House: massing notes (for the facade pass)

OSM way/27591450 (5126 Margaret Morrison St, `building=dormitory`, `building:levels=4`). Collection `BOSS_HOUSE`,
massing in `BOSS_HOUSE_MASSING` (`src/massing.py`, re-runnable:
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/boss_house.blend --python blender/reference/boss_house/src/massing.py`).
The script rebuilds the collection, runs the lidar check and saves. `blender/boss_house.blend` was re-created
fresh with `hero.mjs blend` at the start of this pass (the stopped earlier run left only the empty file).

## Facts

- CMU Housing calls it "one of the oldest residence halls on campus". 72 first-years in semi-suite singles and
  doubles, 3 RAs. Floor plans list **Ground, First, Second and Third** floors.
  - Amenities: large outdoor courtyard shared with **McGill House** (its twin, 15 m east), first-floor community
    lounge, recreation/TV and study lounges, laundry, shared kitchen. Air-conditioning by window units (expect AC
    boxes in some windows).
- A "Boss Hall" and a "McGill Hall" already have officers in the 1926 Thistle yearbook, so the pair predates 1926.
  No architect or construction year found in published CMU pages. The Margaret Morrison Street Neighborhood
  Commons (Bohlin Cywinski Jackson) sits uphill, between Boss and McGill, built into Hamerschlag House.
- Sources (published, for the manifest):
  - https://cmu.edu/housing/our-communities/residences/boss.html (floors, capacity, courtyard, amenities)
  - https://www.e-yearbook.com/yearbooks/Carnegie_Mellon_University_Thistle_Yearbook/1926/Page_33.html (Boss Hall in 1926)
  - https://www.bcj.com/projects/academic/carnegie-mellon-university-margaret-morrison-street-neighborhood-commons/ (context)
- **Google Maps 3D survey** (one render-lock burst, viewed only): top-down, headings 0, 90, 135, 180, 270, 315 and
  two close obliques of the N gable (135, 180). Headings 45 and 225 were not taken; Street View was not opened.
  The facade pass should do Street View on Margaret Morrison St (N gable) and from the courtyard (E face).
  - **Walls:** dark red brick on all sides. The N gable shows a **grey stone base storey** at the bottom (the
    extra storey grade exposes at the low N end). Plain punched windows in regular rows.
  - **N gable (street end):** 3 window bays wide, about 4 rows of windows + the stone base; a window in the gable
    triangle is likely (check). Stairs run down to the street on both sides of the N end (between Boss and
    McGill, and a long flight NW of the building toward Skibo/Welch).
  - **Roof:** one broad dark-grey gable, no dormers. A small white box (vent/hatch) near the ridge about mid-length
    and the **brick chimney** on the W side (below). Lidar shows nothing else above the slopes.
  - **East face** looks into the courtyard (brick paving, a small pavilion/shed, trees). **West face** faces a
    service drive / parking strip and steps down from Margaret Morrison toward Skibo Drive.
  - **South gable** faces Hamerschlag House / the Commons across a narrow gap (v -604 to -606).

## Frame

Grid G: TH = +29.4 deg (CCW from east). The OSM outline's short edges are at 29.40 deg.
- u = x cos + y sin runs **across** the bar (ENE). Larger u is east (courtyard side).
- v = -x sin + y cos runs **along** it. Larger v is north (NNW, Margaret Morrison St).
- Inverse: x = u cos - v sin, y = u sin + v cos.

## Massing (all heights Z = NAVD88 - 272)

| Object | Plan (G) | Z | Evidence |
|---|---|---|---|
| `M_Walls` | u 266.15..277.65, v -604.03..-569.81 (11.50 x 34.22 m) | ground-1 (19.89) → roof underside +0.05 (33.52 W / 33.56 E at the long walls, 36.30 under the ridge) | Wall-face returns under the eaves (z 22-33): W u 266.0-266.5 (peak 266.25-266.5; window reveals push it in) → 266.15; E 277.25-277.75 → 277.65; centre 271.90 = ridge u. N gable v -569.81 (p50 of 412 returns, z 22.7-32.9); S gable v -604.03 (p50, 189 returns). One pentagonal prism: the gable walls run up to the roof underside, so the gable triangles are wall, not roof. |
| `M_Roof_W`, `M_Roof_E` | eaves u 265.28 / 278.55, rakes v -604.95 / -568.95; ridge u 271.89 | top: eave 33.35 (W) / 33.38 (E), ridge 36.55; slab 0.30 thick (vertical) | `src/roofplanes.py`: planes on raw points, chimney and tree cells excluded: W +0.4841 (25.8 deg, rms 0.056, 3197 pts), E -0.4761 (25.5 deg, rms 0.040, 2976 pts), meeting at u 271.89, z 36.59. Raw ridge points p50 36.47 / p95 36.56 (rounded ridge cap); ridge level end to end (p95 per 4 m 36.51-36.58). Eave extremes W 265.02-265.37 (median 265.28), E 278.36-278.63 where no crown hangs over. Rakes N -568.74..-569.05, S -604.78..-605.07. **Overhangs:** 0.87 m (W), 0.90 m (E), 0.86 m (N rake), 0.92 m (S rake). Closed slabs: shingle top, `MAT_Soffit` underside, fascia and rake ends. |
| `M_Chimney_Breast` | u 265.85..266.20, v -588.95..-584.60 | ground-1 → 33.38 | Wall-face returns z 25.4-33.2 at u 265.77-265.98 for v -589.0..-585.1: a breast 0.3 m proud of the W wall, 4.35 m wide. The W eave is **missing** in front of it (eave extreme moves to 265.8 for v -589..-585), so `M_Roof_W` is notched there (boolean in `massing.py`). |
| `M_Chimney_Saddle` | u 265.85..267.00, v -588.95..-584.60 | 33.28 → 35.30 | 0.5 m grid (`src/zgrid.py 263 270 -591 -582 0.5`): 35.2-35.3 between the two stacks. |
| `M_Chimney_Stack_N`, `_S` | u 265.85..267.00; v -586.5..-584.6 (N), -588.95..-587.5 (S) | 35.25 → 36.55 | Stack tops 36.4-36.6. Google 3D: brick, rising just past the ridge line in obliques. Flue caps / clay pots are facade detail. |

Grade, from the DEM (falls toward N and E):
- N gable: 20.6-21.1. S gable: 25.0-25.2. **4.5 m fall along the building.**
- W side: 21.0 (N) → 24.0 (mid) → 25.1 (S). E side (courtyard): 21.8 (N) → 22.9 (mid) → 24.8 (S).
- Wall height to the eave line: about 12.8 m at the N gable, 8.2 m at the S gable.

**Floor heights (estimate, for the facade pass to check against window rows):** 4 levels per CMU
(Ground/First/Second/Third). With grade 20.6 at N and the wall top at ~33.0 under the eave, a ~3.1-3.3 m
floor-to-floor fits Ground ≈ 21.0, First ≈ 24.2, Second ≈ 27.4, Third ≈ 30.6 (third-floor windows just under the
eave). At the S end grade (25.2) is above the first floor, so the Ground floor is a full basement there and the
first floor is partly below grade: the S gable likely shows only 2-2.5 window rows plus the gable triangle.
The grey stone base seen on the N gable is the Ground storey.

Key world points (x, y):

| Point | x, y |
|---|---|
| Roof corners SW / NE | 528.09, -396.81 / 521.98, -358.94 |
| Ridge ends N / S | 516.17, -362.21 / 533.85, -393.57 |
| Wall corners NW / NE / SE / SW | 511.60, -365.77 / 521.61, -360.13 / 538.41, -389.94 / 528.39, -395.59 |
| N gable centre (street) | 516.60, -362.95 |
| S gable centre | 533.40, -392.76 |
| W wall centre / chimney | 519.99, -380.68 / 520.15, -380.45 |
| E wall centre (courtyard) | 530.01, -375.03 |
| Building centre | 525.00, -377.86 |

Materials used in the massing (names shared with other heroes):
- `MAT_BrickRed`: walls and chimney. The Ground storey should become stone (grey) where it is exposed (N end,
  the N halves of the long sides).
- `MAT_RoofShingle`: dark grey roof. Rename to `MAT_Slate` if Street View shows slate.
- `MAT_Soffit`: eave/rake underside, fascia, roof slab ends.

## Not modelled (lidar-checked)

- **Two crowns 1 m off the N gable**: u 261-268 and 273-283, v -568..-559, tops 26.0 and 28.6. In-cell spread
  1.1-1.2 m, with returns down to 21-23 inside them (a roof would block those). Trees/shrubs: Google 3D shows a
  yellow-leaved tree at the NE corner.
- Tree crowns W of the wall (u 258-263, v -582..-572, spread 5.4 m) and in the E courtyard (spread 5-6.5 m, up to
  43.6 near the SE corner).
- A thin line of returns at z 26.3-26.9 along v -594..-597 W of the wall (u 258-265): a handrail or wire, 1.6-2 m
  over grade. Check in Street View; possibly a stair rail down the W side.
- Hamerschlag House / Commons terrace at 29.4-30.7 south of v -606.

## Lidar check (hero.py verify)

```
iou_lidar_tolerant 0.6851 (gate 0.95: MISSED, waiver needed)    roof_residual_median_abs 0.209 (target 0.15: missed)
roof_residual_p95_abs 0.320                                       roof_bias_median -0.208
cells_lidar_only_beyond_1m 267                                    cells_model_only_beyond_1m 0
model_max_z 36.55 vs dsm_max_in_footprint 36.62                  triangles 104 (shadow 102, collider 102)
```

**IoU.** `src/iou_cells.py` (approximation, 262 of the 267 cells) classes the lidar-only cells:
- **177 TREE**: raw-point spread p90-p10 > 1 m. The E courtyard crowns (between Boss and McGill), the SE crown,
  the W crowns.
- **40 NEIGHBOUR**: Hamerschlag House (5 in its OSM outline) and the Hamerschlag/Commons terrace south of
  v -606 (35).
- **45 FLAT**: 21 are the two vegetation crowns off the N gable (their tops are smooth domes, but they have
  returns down to 21-23 inside them). The other 24 are mostly 0-3-point cells under the courtyard and W tree
  lines, where the DSM is interpolated, plus a few flat cells beyond the eaves: 26.9-27.1 at u 283.6, v -602.8 (a low
  courtyard roof or shed, 2.2 m over grade, outside the Boss walls) and crown tops at 29-33.

None is Boss House structure. The model has no model-only cells.

Suggested `--accept-iou` reason: "lidar-only cells are tree crowns in the Boss/McGill courtyard, west of the wall
and at the SE corner (177 rough cells), Hamerschlag House and its terrace south of the S gable (40), and the two
vegetation crowns off the N gable plus sparse under-canopy cells (45) (src/iou_cells.py); 0 model-only cells".

**The roof median 0.209 is the DSM's max-of-cell bias on 25.6 deg slopes, not a geometry error.**
`src/dsmcheck.py` shows, on 292 slope cells (chimney and tree cells excluded):
- The DSM equals the maximum of the raw points in the centred 1 m cell (median difference -0.01).
- That maximum sits +0.29 above the model planes. On a 0.48 slope, the upslope corner of a cell rotated 29.4 deg
  is 0.33 m above its centre.
- The DSM sits +0.28 above the model.

The planes fit the raw points to rms 0.04-0.06 m. As on Henderson, Newell-Simon and Tepper, the roof stays on
the points and is not lifted to chase the DSM.

## Helper scripts (`src/`, run from `blender/reference/boss_house` with `uv run --project ../../../pipeline python ...`)

- `fit.py edge|level ...`: edge extremes and level percentiles on raw points in G (TH 29.4).
- `zgrid.py u0 u1 v0 v1 step [TH] [max|p50|min|n]`, `demgrid.py ... [dem|dsm]` (TH from env, default 29.4).
- `roofplanes.py`: the slope-plane / ridge / eave fit.
- `dsmcheck.py`, `iou_cells.py [-v]`: the two verify explanations above.
- `_pts.npy`: the ref.json points as an array (regenerated from ref.json; not source).

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/boss_house.blend --python blender/reference/boss_house/src/facades.py`. The script
re-execs massing.py without saving it and rebuilds these collections:
- `BOSS_HOUSE_FACADE_{N,S,E,W}`
- `BOSS_HOUSE_ROOFS`
- `BOSS_HOUSE_TRIM_DETAIL` (every detail object has `cm_collide = 0`)

It then adds box UVs, runs the lidar check and saves. The massing is unchanged. Every wall gets a skin proud of its
massing face, with recessed openings: grey stone 0.15 m, brick 0.12 m, glass plane 0.03 m. The W skins stop at the
sides of the chimney breast, which stays as massing brick, 0.3 m proud.

### Evidence (viewed only, nothing saved)

All views were taken in one Chrome session inside the render lock.
- **Street View, Nov 2024, pano A** on Margaret Morrison St at world (513.1, -348.0), 15 m N of the N gable.
  Headings 150, 155, 167, 175 and 200, with zooms on the gable. Margaret Morrison St bends here and runs SSW past
  the W side.
- **Street View, Nov 2024, pano B** at (496.2, -357.2), NW of the building, heading 140. It shows the N gable and
  the W face receding along the long stair up the W side.
- **Google 3D, W face:** camera WSW of the W wall, heading 60.
- **Google 3D, E face:** camera over McGill, heading 240. The E face is mostly behind courtyard trees.
- **Not available:**
  - A frontal 3D view of the N gable. The camera landed on Hamerschlag House.
  - Any eye-level view of the E or S faces. Street View near the W side snaps to an indoor Scobell House
    sphere, and there is no courtyard coverage.

### What was modelled

- **Storeys:** 4, as CMU Housing lists. The N gable shows 1 window row in the grey stone storey and 3 in the brick.
  The top brick row sits right at the eave line.
  - Window rows (sill-head): Ground 21.85-23.45, First 25.00-26.75, Second 28.20-29.95, Third 31.30-32.95.
  - A row is left out wherever grade is within 0.3 m of its sill. So the uphill S end shows only rows 2 and 3, and
    the long faces lose the ground row and then row 1 going south.
- **Stone storey:** `MAT_Fieldstone` (shared with Henderson) from grade up to z 24.0, with a cast-stone water table
  on top.
  - It is exposed at the N end and on the N parts of both long faces, and buried at the S end (grade 25.2).
  - The stone-storey windows have cast-stone lintels.
- **N gable (street), from Street View:**
  - 3 window columns at u 269.89 / 271.89 / 273.89, about 2 m apart round the ridge line, with blank brick outboard.
  - The 3 brick rows plus the stone row.
  - A round-headed louvred vent under the apex (z 34.05-35.4), with a brick arch ring and a stone sill.
- **S gable:** assumed to match the N gable (the twin plan). It is not visible in any view. Grade leaves rows 2 and
  3 plus the vent.
- **W face (Google 3D heading 60):** symmetric about the chimney breast, whose centre is at v -586.78.
  - Each half has a single beside the breast, then two pairs.
  - Window columns at v offsets of ±3.225, ±6.125, ±7.925, ±11.425 and ±13.525 from the breast centre.
  - Same rows as the gables.
- **E face (courtyard):** same columns as the W face (twin, corridor plan).
  - At mid-length there is a tall round-headed stair-hall window, z 27.05-30.35, 1.4 m wide, with a cast-stone
    keystone. This is the arch seen in the heading-240 oblique.
  - Below it is a glazed double door with a transom at the courtyard grade (z ≈ 23.0), with a cast-stone hood and
    step. **The door is an assumption.** It is the stair hall's half-landing entrance, but the trees hide the wall
    foot.
- **Windows:**
  - White double-hung sashes with a meeting rail (Street View shows light sashes).
  - `MAT_GlassDark`.
  - Cast-stone sills.
  - 0.95 m wide in the brick, 0.90 m in the stone.
- **Roof:**
  - `MAT_RoofShingle` kept: dark grey, with no slate texture in the views.
  - A ridge cap.
  - White gutters on both eaves, the W one broken at the chimney notch.
  - Dark downspouts at both ends of both long faces, with offsets back to the wall.
  - Cast-stone caps on both chimney stacks and on the saddle.
- **Roof items:**
  - A low white box just W of the ridge by the chimney (u 270.3-270.9, v -587.9..-587.3). It is kept 0.25 m high
    because the 0.5 m lidar grid shows no bump over the slope there.
  - Two white vent pipes near the ridge at v -573.5 and -596.5.
- **No `SIGN_*`:** no lettering was readable in any view.

### Not modelled / uncertain

- **AC units:** the window AC boxes CMU Housing mentions. One is visible on McGill's W face, but none could be
  placed on Boss.
- **Landscape:** the stairs on both sides of the N end and the long stair up the W side (landscape work). The thin
  line of lidar returns at v -594..-597 W of the wall is probably a rail on that W-side path.
- **Exact W/E bay positions:** read from a low-resolution oblique, so expect ±0.3 m. The E columns are assumed to
  mirror the W.

### Check

- Renders (EEVEE, in the render lock), in `renders/`:
  - `f_n_street.png`: pano A, heading 167. Compare with Street View: the 3 x 3 brick grid near the centre line, the
    stone storey with its row, the vent under the apex, and the top row at the eave line all match.
  - `f_w_street.png`: pano A, heading 200. It matches the Street View at heading 200.
  - `f_nw_street.png`: pano B, heading 140. The gable grid, the W face rows, and the chimney breast and stacks
    mid-length all match.
  - `f_e_court.png`: courtyard eye level, E face with the stair-hall arch and door. There is no Street View here.
  - `f_oblique_w.png`: matches Google 3D heading 60. It shows the breast, the saddle between the stacks, the eave
    notch, and the single + 2 pairs rhythm on each half.
- **`hero.mjs verify`** (no regression):
  - `iou_lidar_tolerant` 0.691, up from 0.685. The gate is still missed for the reasons above, so the waiver is
    still needed.
  - `roof_residual_median_abs` 0.208, down from 0.209; `p95` 0.313; `roof_bias_median` -0.206.
  - `cells_lidar_only_beyond_1m` 262, down from 267.
  - `cells_model_only_beyond_1m` 0.
  - `iou_osm` 0.906.
  - `model_max_z` 36.58 vs DSM 36.62.
- **`hero.mjs stats`:** 3981 triangles (massing 104, facades 1135, trim detail 2558, roofs 184), 16 objects, 8
  materials: `MAT_BrickRed`, `MAT_CastStone`, `MAT_Fieldstone`, `MAT_GlassDark`, `MAT_MullionDark`,
  `MAT_RoofShingle`, `MAT_Soffit` and `MAT_WhiteMetal`. Shadow and collider proxies are 102 triangles each.
- **Integration follow-up (not this pass):** the task notes ask for
  `uv run --project pipeline python pipeline/tree_hero_clash.py --hero boss_house --fix`, then
  `uv run python build_landscape.py` in pipeline/, a re-check and a commit of the tree fix after integration.
