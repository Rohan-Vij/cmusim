# McGill House: massing notes (for the facade pass)

OSM way/27591456 (5128 Margaret Morrison St, `building=dormitory`, `building:levels=4`). Collection `MCGILL_HOUSE`,
massing in `MCGILL_HOUSE_MASSING` (`src/massing.py`, re-runnable:
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/mcgill_house.blend --python blender/reference/mcgill_house/src/massing.py`).
The script rebuilds the collection, runs the lidar check and saves. `ref.json` and `blender/mcgill_house.blend` were
created fresh in this pass (`hero.mjs ref` / `blend`).

## Facts

- **McGill is the mirror twin of Boss House** (`blender/reference/boss_house`, already a hero), 15 m west across their
  shared courtyard. Same grid angle (29.4 deg), same width/length within 0.3 m, same roof form and chimney, but
  **mirrored about the courtyard**: Boss has its chimney breast on its W wall, McGill on its **E** wall. Boss's
  courtyard face is its E face; McGill's courtyard face is its **W** face. Reuse Boss's facade decisions
  (`blender/reference/boss_house/NOTES.md` "Facades", `src/facades.py`) mirrored, and check against the views below.
- CMU Housing lists the pair as among the oldest residence halls; floor plans for Boss list Ground, First, Second and
  Third floors (OSM `building:levels=4` for both). A "McGill Hall" already has officers in the 1926 Thistle yearbook,
  so it predates 1926. No architect or construction year found in published CMU pages.
- Sources (published, for the manifest):
  - https://www.cmu.edu/housing/our-communities/residences/mcgill.html (CMU Housing page, confirmed in the facade
    pass: Ground/First/Second/Third floors, 71 residents in semi-suite singles and doubles, window AC units, first-floor
    lounge, courtyard shared with Boss House; no year or architect)
  - https://www.e-yearbook.com/yearbooks/Carnegie_Mellon_University_Thistle_Yearbook/1926/Page_33.html (Boss / McGill Halls in 1926)
- **Google Maps 3D survey** (one render-lock burst, viewed only, nothing saved). The machine was heavily loaded (other
  lanes rendering) and each view took 30-60 s to load, so the burst covered: a wide oblique from the E (heading 270),
  a close oblique from the SE (heading 290), from the W across the courtyard (heading 110) and from the N over
  Margaret Morrison St (heading 175), plus the Maps place card (Street View thumbnail of the N gable). Headings
  0/45/135/225 and top-down were not taken; Street View was not opened. The facade pass should do Street View on
  Margaret Morrison St (N gable, and the E face along the street side) and look for courtyard coverage (W face).
  - **Walls:** dark red brick on all sides, plain punched windows in regular rows (same as Boss). The place-card
    Street View thumbnail shows the N gable with a **grey stone base storey** under the brick, as on Boss.
  - **N gable (street end):** brick, window columns on the gable in the heading-175 view (3 columns near the ridge
    line, like Boss). Stairs from the street run up between Boss and McGill (courtyard side).
  - **Roof:** one broad dark-grey gable, no dormers. The **brick chimney** (two stacks joined by a lower saddle) rises
    from the E eave at mid-length; a **small white box** sits on the E slope near the ridge, about level with the
    chimney's S stack (u ~300.5-301.5, v ~-590..-588, read from three obliques, +-1 m; the mirror of Boss's box,
    which its notes put just W of its ridge by its chimney). It is too low for the 0.25 m lidar grid (keep it
    <= 0.25 m high as on Boss). The lidar shows nothing else above the slopes.
  - **E face** looks onto a paved raised plaza with a **round pavilion/gazebo** and steps (between McGill and the
    Roselawn / Delta Tau Delta brick buildings) right in front of the chimney breast, then trees further S.
  - **W face** is the courtyard face (shared with Boss): trees, paving, a small low shed at the courtyard's S end.
  - **S gable** faces Hamerschlag House across a narrow gap (v -604 to -608).

## Frame

Grid G: TH = +29.4 deg (CCW from east), identical to Boss House.
- u = x cos + y sin runs **across** the bar (ENE). Larger u is east (plaza / DTD side). Smaller u is the courtyard.
- v = -x sin + y cos runs **along** it. Larger v is north (NNW, Margaret Morrison St).
- Inverse: x = u cos - v sin, y = u sin + v cos.
- At 29.4 the per-6 m-band ridge fits hold u 299.80-300.27 end to end (28.9 and 29.9 scatter by 1.5-7 m).

## Massing (all heights Z = NAVD88 - 272)

| Object | Plan (G) | Z | Evidence |
|---|---|---|---|
| `M_Walls` | u 294.25..305.45, v -604.25..-570.03 (11.20 x 34.22 m) | ground-1 (18.53) → roof underside +0.05 (33.18 at the long walls, 36.47 under the ridge) | Wall-face returns under the eaves (z 23-33): W u p25/p50/p75 294.18/294.27/294.34 (174 returns; window reveals push it in) → 294.25; E 305.32/305.41/305.55 (287, chimney excluded) → 305.45 (centre 299.85 = ridge u). N gable v p50 -570.03 (397 returns, z 22.9-32.0); S gable p50 -604.25 (182). One pentagonal prism: the gable walls run up to the roof underside, so the gable triangles are wall, not roof. |
| `M_Roof_W`, `M_Roof_E` | eaves u 293.30 / 306.35, rakes v -605.05 / -569.25; ridge u 299.83 | top: eaves 33.43, ridge 36.72; slab 0.30 thick (vertical) | `src/roofplanes.py` (chimney + W crowns excluded, one 3-sigma pass): W +0.5042 (26.8 deg, rms 0.053, 3245 pts), E -0.5043 (26.8 deg, rms 0.054, 3270 pts), meeting at u 299.83, z 36.74; ridge set 36.72 (raw ridge p50 36.60 / p95 36.69 / p99 36.72, rounded cap; level end to end, p95 per 4 m 36.65-36.72). Eave 3rd-extremes W 293.17-293.58 where no crown hangs over, E 306.15-306.44. Rakes N -569.19..-569.38, S -604.88..-605.13. **Overhangs:** 0.95 m (W), 0.90 m (E), 0.78 m (N rake), 0.80 m (S rake). Closed slabs: shingle top, `MAT_Soffit` underside, fascia and rake ends. |
| `M_Chimney_Breast` | u 305.40..305.90, v -589.30..-585.10 | ground-1 → 33.43 | Wall-face returns z 24-33 at u p50 305.90 (p25-p75 305.86-305.96) for v -589.5..-585.3: a breast 0.45 m proud of the E wall, 4.2 m wide. The E eave is **missing** in front of it (eave 3rd-extreme drops out for v -589.5..-585.5, 305.87-306.05 at its ends), so `M_Roof_E` is notched there (EXACT boolean in `massing.py`). |
| `M_Chimney_Saddle` | u 304.70..305.90, v -589.30..-585.10 | 33.31 → 35.30 | 0.25 m grid: 34.7-35.3 between the two stacks (v -587.6..-586.6). |
| `M_Chimney_Stack_N`, `_S` | u 304.70..305.90; v -586.6..-585.1 (N), -589.3..-587.6 (S) | 35.25 → 36.58 | Stack tops 36.5-36.6 (0.25 m grid). Google 3D (headings 290 / 110): two brick stacks with light caps, just below the ridge line. Flue caps / clay pots are facade detail. |

Grade, from the DEM (falls toward N and slightly toward E at the N end):
- N gable: 21.7 (W corner) / 21.0 (mid) / 20.4 (E corner). S gable: 25.0-25.1. **4.1-4.6 m fall along the building.**
- W side (courtyard): 21.6 (N) → 22.3 → 22.8 (mid) → 23.8 → 25.0 (S).
- E side (plaza): 20.0 (N) → 22.0 → 23.2 (mid, at the chimney) → 24.7 → 25.1 (S).
- Wall height to the eave line (33.1 at the wall faces): about 12.1-13.1 m at the N gable, 8.1 m at the S gable.

**Floor heights (estimate, for the facade pass to check against window rows):** same as Boss. Boss's facade pass
measured window rows (sill-head) Ground 21.85-23.45, First 25.00-26.75, Second 28.20-29.95, Third 31.30-32.95 with
the grey stone storey up to z 24.0. McGill's eave (33.43 vs Boss 33.41) and grade (N gable 20.4-21.7 vs Boss
20.6-21.1, S gable 25.0-25.1 vs 25.0-25.2) match within 0.6 m, so start from the same rows and drop a row wherever
grade is within 0.3 m of its sill. Note McGill's N gable grade falls 1.3 m W → E (Boss's is nearly level), so the
stone storey shows more at the NE corner.

Key world points (x, y):

| Point | x, y |
|---|---|
| Roof corners NW / NE / SE / SW | 534.97, -351.96 / 546.34, -345.55 / 563.92, -376.74 / 552.55, -383.15 |
| Ridge ends N / S | 540.66, -348.75 / 558.24, -379.94 |
| Wall corners NW / NE / SE / SW | 536.18, -352.17 / 545.94, -346.67 / 562.74, -376.48 / 552.98, -381.98 |
| N gable centre (street) | 541.06, -349.42 |
| S gable centre | 557.86, -379.23 |
| E wall centre / chimney | 554.34, -361.58 / 554.24, -361.70 |
| W wall centre (courtyard) | 544.58, -367.08 |
| Building centre | 549.46, -364.33 |
| Plaza / round pavilion (E) | 558.1, -361.0 |

Materials used in the massing (names shared with Boss and other heroes):
- `MAT_BrickRed`: walls and chimney. The Ground storey should become stone (`MAT_Fieldstone`, as on Boss) where it
  is exposed (N end, the N halves of the long sides).
- `MAT_RoofShingle`: dark grey roof (the same as Boss in every view).
- `MAT_Soffit`: eave/rake underside, fascia, roof slab ends.

## Not modelled (lidar-checked)

- **Raised plaza / round pavilion E of the chimney:** flat returns 27.6-28.2 at u 306.5-311, v -584.5..-592.5 (in-cell
  spread 0.2-0.8 m; DEM 23.2-23.9 below, so 4-4.5 m over the bare earth), a second flat level 30.4-31.0 at
  u 307-310, v -593..-595. Google 3D (heading 110) shows a paved terrace with steps and a round pavilion/gazebo here,
  between McGill's E wall and the brick buildings to the E; it is outside McGill's OSM outline and is not part of
  the house. Landscape work (flag for the landscape-area skill). `iou_cells.py` classes these cells PLAZA.
- **Delta Tau Delta House** roof (flat 31.3-31.7) at u 308.5-312, v -567..-583, partly outside its OSM outline
  (u 309.6+): the 1 m OSM offset. Not McGill.
- **Tree crowns** W of the W wall over the courtyard (u 290-294, v -604..-592 and -585..-576, spread 3-9 m, to 41),
  SE of the building (u 306-313, v -594..-601, spread 4-7 m) and off the N gable (u 298-310, v -568..-560, z 22-28,
  spread 1-9 m; the yellow-leaved tree at the street corner in Google 3D).
- **Courtyard shed** at 26.5-26.7 (u 288-291, v -603..-604), 1.6 m over grade: the low courtyard roof Boss's notes
  also list. Landscape.
- Hamerschlag House at 29.5-30.8 / 38.8 south of v -607.

## Lidar check (hero.py verify, `hero/verify.json`)

```
iou_lidar_tolerant 0.6314 (gate 0.95: waived, see below)      roof_residual_median_abs 0.184 (target 0.15: missed)
roof_residual_p95_abs 0.323                                     roof_bias_median -0.177
cells_lidar_only_beyond_1m 338                                  cells_model_only_beyond_1m 0
iou_osm 0.946                                                   model_max_z 36.72 vs dsm_max_in_footprint 39.68 (tree)
triangles 104 (shadow 102, collider 102)
```

**IoU.** `src/iou_cells.py` (approximation, 329 of the 338 cells) classes the lidar-only cells:
- **193 TREE**: raw-point spread p90-p10 > 1 m (courtyard crowns W, SE crowns, N-gable crowns).
- **80 NEIGHBOUR**: Delta Tau Delta House (40, in its OSM outline), Hamerschlag House (5 in its outline, 35 south
  of v -606).
- **25 PLAZA**: the raised plaza / round pavilion E of the chimney (above).
- **31 FLAT**: DTD roof cells just W of its OSM outline (31.3, u 308.5-312), the courtyard shed (26.5), smooth tops of
  the N-gable crowns (22.7-26.7) and 0-3-point cells under the canopies.

None is McGill House structure, and the model has no model-only cells. The `--accept-iou` waiver recorded in
verify.json: "lidar-only cells are tree crowns in the Boss/McGill courtyard, west of the wall and off both gables
(193 rough cells), Delta Tau Delta House east of the N half and Hamerschlag House south of the S gable (80), the
raised plaza with a round pavilion east of the chimney (25), and DTD roof-edge, courtyard-shed and under-canopy
cells (31) (src/iou_cells.py); 0 model-only cells".

**The roof median 0.184 is the DSM's max-of-cell bias on 26.8 deg slopes, not a geometry error** (same finding as
Boss, Henderson, Newell-Simon and Tepper). `src/dsmcheck.py` on 299 slope cells (chimney and tree cells excluded):
- The DSM equals the maximum of the raw points in the centred 1 m cell (median difference -0.01).
- That maximum sits +0.28 above the model planes. On a 0.504 slope the upslope corner of a 1 m cell rotated 29.4 deg
  is 0.35 m above its centre.
- The DSM sits +0.27 above the model.

The planes fit the raw points to rms 0.05 m, so the roof stays on the points and is not lifted to chase the DSM.

## Helper scripts (`src/`, run from `blender/reference/mcgill_house` with `../../../pipeline/.venv/Scripts/python.exe`)

- `fit.py edge|level ...`: edge extremes and level percentiles on raw points in G (TH from env, default 29.4).
- `zgrid.py u0 u1 v0 v1 step [TH] [max|p50|min|n|spread]` (vectorised), `demgrid.py ... [dem|dsm]`.
- `roofplanes.py [TH]`: the slope-plane / ridge / eave fit.
- `dsmcheck.py`, `iou_cells.py [-v]`: the two verify explanations above.
- `_pts.npy`: the ref.json points as an array (regenerated from ref.json; not source).

## Uncertainties for the facade pass

- Window columns on the long faces were not readable in the loaded views; assume Boss's W-face rhythm (mirrored
  onto McGill's E face, symmetric about the chimney breast centre v -587.2) and Boss's E-face layout (courtyard
  stair-hall arch + door at mid-length) mirrored onto McGill's **W** face. Confirm with Street View if possible.
- Whether the plaza level (z ~27.8) meets McGill's E wall at a door (a raised entrance from the plaza into the
  First floor at the chimney) is unknown; the trees and pavilion hide the wall foot in Google 3D.
- Boss's facade pass saw an AC unit on McGill's W face from the Boss side: window AC boxes are likely.
- Integration follow-up (not this pass): run
  `uv run --project pipeline python pipeline/tree_hero_clash.py --hero mcgill_house --fix`, then
  `uv run python build_landscape.py` in pipeline/, re-check, and commit the tree fix.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/mcgill_house.blend --python blender/reference/mcgill_house/src/facades.py`. The
script re-execs massing.py without saving it and rebuilds these collections:
- `MCGILL_HOUSE_FACADE_{N,S,E,W}`
- `MCGILL_HOUSE_ROOFS`
- `MCGILL_HOUSE_TRIM_DETAIL` (every detail object has `cm_collide = 0`)

It then adds box UVs, runs the lidar check and saves. The massing is unchanged. The script is Boss House's
`src/facades.py` mirrored about the courtyard: every wall gets a skin proud of its massing face with recessed openings
(grey stone 0.15 m, brick 0.12 m, glass plane 0.03 m), and the **E** skins stop at the sides of the chimney breast,
which stays as massing brick, 0.45 m proud.

### Evidence (viewed only, nothing saved)

All views were taken in one Chrome session inside the render lock.
- **Street View, Nov 2024, pano A** on Margaret Morrison St at world (540.5, -332.7) (G u 307.6, v -555.2), 15 m N of
  the N gable, heading 155. The N gable straight on, partly behind a street tree; DTD House on the left hides the E face.
- **Street View, Nov 2024, pano B** at (522.4, -342.8) (G u 286.9, v -555.1), at the foot of the stair between Boss and
  McGill, headings 60, 115 and 130. The N gable and the W (courtyard) face from the NW, plus Boss's E face across the
  courtyard.
- **Massing-pass Google 3D obliques** (headings 270 / 290 / 110 / 175): the E chimney, the notched E eave and the
  small white box on the E slope.
- **Not available:** any eye-level view of the E or S faces. Requests for panos on the E plaza and in the courtyard
  snap back to Margaret Morrison St, and Google 3D URLs would not hold the requested camera in this session.

### What was modelled

- **Storeys:** 4 (CMU Housing: Ground, First, Second, Third). Rows as on Boss (sill-head): Ground 21.85-23.45, First
  25.00-26.75, Second 28.20-29.95, Third 31.30-32.95. A row is left out wherever grade is within 0.3 m of its sill.
- **Stone storey:** `MAT_Fieldstone` from grade to z 24.0 with a cast-stone water table; exposed at the N end and the
  N parts of both long faces, buried at the S gable (grade 25.0-25.1). Stone-storey windows have cast-stone lintels.
- **N gable (street), from both panos:** 3 window columns at u 297.83 / 299.83 / 301.83 round the ridge line with blank
  brick outboard; 3 brick rows plus 3 windows in the stone storey; the round-headed louvred vent with a brick arch ring
  under the apex. **One window AC box** in the E column, Second-floor row (pano B), the only one readable.
- **S gable:** assumed to match the N gable (twin plan; not visible in any view). Grade leaves the upper rows + vent.
- **E face (chimney side):** Boss's W-face rhythm, symmetric about the breast centre v -587.20: a single beside the
  breast, then two pairs per half (offsets ±3.225, ±6.125, ±7.925, ±11.425, ±13.525).
- **W face (courtyard):** the same columns (Boss's E face mirrored); pano B shows singles and pairs in rows with the
  stone base at the N end, consistent with it. At mid-length the stair hall: a tall round-headed window
  (z 27.05-30.35, 1.4 m wide, cast-stone keystone) over a glazed double door with a transom at courtyard grade, with a
  cast-stone hood and step. **The door is an assumption carried over from Boss** (trees hide the wall foot there).
- **Windows:** white double-hung sashes with a meeting rail, `MAT_GlassDark`, cast-stone sills; 0.95 m wide in the
  brick, 0.90 m in the stone.
- **Roof:** `MAT_RoofShingle`, a ridge cap, white gutters on both eaves (the **E** one broken at the chimney notch),
  dark downspouts at both ends of both long faces with offsets back to the wall, cast-stone caps on both stacks and
  the saddle.
- **Roof item:** the low white box on the E slope by the S stack (u 300.80-301.40, v -589.00..-588.40), 0.25 m over the
  slope at its ridge side (no lidar bump). Boss's two vent pipes were not seen on McGill and are not modelled.
- **No `SIGN_*`:** no lettering was readable in any view.

### Not modelled / uncertain

- **E face behind the raised plaza:** the plaza (z 27.6-28.2 from u 306.5) and the round pavilion east of the
  chimney are landscape. Whether a door from the plaza enters McGill's E wall at First-floor level is still unknown;
  the E face is modelled at DEM grade with Boss's mirrored windows.
- **AC units:** more window units are likely (CMU Housing: window AC), but only the N-gable one could be placed.
- **Decorative brick panels:** pano A shows faint patterned brick panels high on the N gable beside the vent; they are
  within the brick colour and are not modelled.
- **Exact E/W bay positions:** taken from Boss (±0.3 m there); pano B agrees on the W face only qualitatively.
- **Landscape:** the stair between Boss and McGill, the retaining walls along the street, the plaza and pavilion.

### Check

- Renders (EEVEE, in the render lock), in `renders/`:
  - `f_n_street.png`: pano A, heading ~165. The 3 x 3 brick grid round the ridge line, the stone storey with its 3
    windows, the vent under the apex, the top row at the eave line and the AC box all match Street View.
  - `f_nw_street.png`: pano B, heading 115. The gable grid with the AC box in the E column, and the W face receding
    with its rows and the stone base at the N end, match Street View. The REF terrain hides the gable foot a little more
    than the real lawn does.
  - `f_w_court.png`: courtyard eye level, the W face with the stair-hall arch and door. There is no Street View here.
  - `f_oblique_e.png`: aerial from the ENE. It shows the breast, the saddle between the stacks, the notched E eave, the
    white box and the single + 2 pairs rhythm on each half, as in the massing-pass Google 3D obliques.
- **`hero.mjs verify`** (re-run with the same `--accept-iou` reason; no regression):
  - `iou_lidar_tolerant` 0.639, up from 0.631. The gate is still waived for the reasons above.
  - `roof_residual_median_abs` 0.177, down from 0.184; `p95` 0.323; `roof_bias_median` -0.175.
  - `cells_lidar_only_beyond_1m` 331, down from 338; `cells_model_only_beyond_1m` 0.
  - `iou_osm` 0.931; `model_max_z` 36.75 (ridge cap) vs DSM 39.68 (tree).
- **`hero.mjs stats`:** 3975 triangles (massing 104, facades N 195 / S 83 / W 503 / E 370, trim detail 2580, roofs
  140), 16 objects, 8 materials: `MAT_BrickRed`, `MAT_CastStone`, `MAT_Fieldstone`, `MAT_GlassDark`,
  `MAT_MullionDark`, `MAT_RoofShingle`, `MAT_Soffit` and `MAT_WhiteMetal`. Shadow 102 triangles, collider 2651.
- **Integration follow-up (not this pass):** `uv run --project pipeline python pipeline/tree_hero_clash.py --hero
  mcgill_house --fix`, then `uv run python build_landscape.py` in pipeline/, re-check, and commit the tree fix.
