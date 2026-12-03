# Margaret Morrison Apartments: massing notes (for the facade pass)

OSM way/27591681 (`building=dormitory`, `residential=university`, no `building:levels`). Collection
`MARGARET_MORRISON_APTS`, massing in `MARGARET_MORRISON_APTS_MASSING` (`src/massing.py`, re-runnable:
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/margaret_morrison_apts.blend --python blender/reference/margaret_morrison_apts/src/massing.py`).
The script rebuilds the collection, runs the lidar check and saves. `ref.json` and the `.blend` were created
fresh in this pass with `hero.mjs ref` / `hero.mjs blend`.

**At integrate (task note):** after `build_buildings.py`, run
`uv run --project pipeline python pipeline/tree_hero_clash.py --hero margaret_morrison_apts --fix`, then
`uv run python build_landscape.py` in `pipeline/`, re-run the check and commit the tree fix with the hero.
Expect clashes from the big crowns (37-50 m, 12-20 m over grade) that hang over the S unit (E) and the S wall, and
from the shrubs / small trees along the W side (see "Not modelled").

## Facts

- CMU Housing: **Margaret Morrison Apartments**, upper-class housing, **townhouse-style apartments with private
  entrances**, two-bedroom units of two apartment doubles (4 residents each), 80 residents in all, 2 RAs, window A/C
  units in bedrooms only, laundry, a sidewalk-level study lounge and a common lounge. Apartment numbers
  **101-105**, **111-130** and **131-134** (the 131-134 and 101-105 groups are also used as the "Maggie Mo" first-year
  houses). Floor-plan sets: 101-105 street level / entry level / 2nd / 3rd; **111-130 lower level / entry level /
  upper (bedroom) level**; 131-134 entry / 2nd / 3rd.
- Which numbers sit in this building is **not confirmed**. Its five stepped units of three short levels fit the
  111-130 type (lower / entry / upper). Google labels the building **5148** (Margaret Morrison St); that is a map
  label, not a source.
- No construction year, architect or wall material is published on the CMU pages found.
- Sources (published, for the manifest):
  - https://cmu.edu/housing/our-communities/residences/margaret-morrison.html (units, levels, capacity, amenities)
  - https://www.cmu.edu/housing/our-communities/residences/mma.html (101-105 / 131-134 "Maggie Mo" houses)
- **Google Maps survey (one render-lock burst):** top-down, and 3D obliques from headings 241 (onto the E side)
  and 61 (onto the W side). The 3D mesh is coarse here. The other headings and Street View are still to do in the
  facade pass. What the imagery shows:
  - **five flat-roofed units in a row, staggered alternately** (matches the lidar), **white membrane roofs** with a
    light coping rim, and on each roof a light duct / pipe run with short cross arms plus small dark boxes
    (vents / hatches).
  - **red-brown brick walls** on the E and W sides; ground floors on both long sides partly hidden by shadow and
    planting. The E side faces a narrow lane / courtyard toward the Roselawn houses row; the W side faces a paved
    court (round fountain or planter W of the N units) and the building W of it (way/27591674).
  - In top-down, small dark-grey items sit against the W side of each unit, and a grey strip runs along the E side.
    They could be stoops, areaways or entry canopies. Check them in Street View.
  - Trees close over the S end; the ground rises steeply S of the building.

## Frame

Grid G: TH = +28.5 deg (CCW from east).
- u = x cos + y sin runs **across** the row (ENE). Larger u is east.
- v = -x sin + y cos runs **along** it (NNW). Larger v is north, toward the Disability Resources building
  (way/27591646, 4 m N across an alley).
- Inverse: x = u cos - v sin, y = u sin + v cos.

The OSM outline is a slightly skewed quad (long edges at 118.4 / 119.5 deg, short at 27.2 / 29.9). The wall
histograms are sharp at 28.5 (0.1 m peaks on every face).

## Massing (all heights Z = NAVD88 - 272)

Five units, N (A) to S (E). Each unit is a brick box `M_Unit_X` from ground-1 to the membrane, with a closed coping
ring `M_Coping_X` (0.30 wide, membrane-0.05 to membrane+0.30) and a low rooftop run `M_RoofRun_X`.

| Unit | u (W wall .. E wall) | v (S .. N) | membrane | coping top | grade outside (N/E/W) | wall over grade |
|---|---|---|---|---|---|---|
| A | 342.35 .. 358.05 | -589.80 .. -582.45 (7.35) | 29.67 | 29.97 | 22.7-23.1 | ~6.7 m |
| B | 341.45 .. 357.10 | -597.15 .. -589.80 (7.35) | 30.08 | 30.38 | 22.8-23.6 | ~7.0 m |
| C | 342.50 .. 358.15 | -604.45 .. -597.15 (7.30) | 30.49 | 30.79 | 23.2-24.2 | ~7.0 m |
| D | 341.55 .. 357.20 | -611.75 .. -604.45 (7.30) | 30.88 | 31.18 | 23.6-24.6 | ~6.9 m |
| E | 342.60 .. 358.25 | -619.20 .. -611.75 (7.45) | 31.30 | 31.60 | 24.4-25.2 (N half), 27-28 at the S wall | 6.5 m N, **~3.5 m at the S wall** (hillside) |

How these were measured:
- **Walls:** 0.1 m histograms of wall-face returns at z 24-29.3 (`src/wallhist.py`):
  - A: W 342.3-342.4, E 357.9-358.1. B: W 341.3-341.6, E 357.0-357.1.
  - C: W 342.4-342.6, E 358.0-358.2. D: W 341.5-341.6, E 357.1-357.3.
  - E is under tree crowns. Its roof-edge extremes are W 342.7-343.3 and E 358.2-358.4, so W was taken as 342.6
    (the A/C pattern) and E as 358.25.
  - The units are **staggered about 0.95 m** in u: A, C and E sit east; B and D sit west. Every unit is 15.65-15.7 m
    deep.
- **N wall** -582.45: 200 returns peak at -582.5 / -582.4. **S edge** -619.2 is the 3rd extreme per 1 m strip
  (-618.5 .. -619.4) under the crowns. No wall returns survive there.
- **Steps:** the units step up **0.4 m each** toward the S. Taken at the mid-rise of each step in 0.1 m roof
  profiles: A/B -589.8, B/C -597.15, C/D -604.45, D/E -611.75. Each step face is the higher unit's brick wall rising
  0.4 m plus its coping above the lower roof.
- **Membrane:** the median of roof returns per unit, with p10..p90 within ±0.05.
- **Coping rim:** returns within 0.4 m of the roof edges sit +0.20..+0.30 above the membrane (p90). A's N edge is
  +0.45. Imagery shows a light cap. `MAT_CastStone` is a placeholder: it may be metal coping.
- **Rooftop runs** (`src/bumps.py`, returns +0.3..+0.8 over the membrane):
  - A narrow run along v at **u 349-350** on every roof: A v -589.4..-586.0, top 30.30; B v -595.8..-590.5, top
    30.65; C v -601.8..-598.4, top 31.10; D v -611.4..-608.4, top 31.55.
  - A bigger block at E's N end, u 348.0-351.2, v -614.0..-612.6, top 32.05, plus a run S of it (u 350.3-351.0,
    v -615.8..-614.0, top 31.95).
  - These are the duct / pipe runs and vent boxes seen in top-down. They are low (0.6-0.8 m), so the facade pass can
    swap them for pipe + box detail. `MAT_MetalGrey`.

**Levels (estimate, for the facade pass to check against window rows):** CMU's 111-130 plans name a lower level, an
entry level and an upper (bedroom) level.
- About 6.7-7.0 m of wall over grade under the coping fits a **lower level about 1 m below grade** (areaway or
  half-sunk windows) plus two storeys of about 2.8 m. That puts the floors near grade-1.0 (lower), grade+1.3
  (entry, reached by a short stoop) and grade+4.1 (upper).
- Each unit's floors sit 0.4 m higher than the unit to its N, following the roof steps.
- The doors are probably on the W side (paved court) or the E lane. The facade pass should confirm which, and how
  many doors each unit has (one apartment per unit, or two back-to-back).
- The **S wall of E is mostly buried** by the hill (grade 27-28 against a 31.6 coping).

Key world points (x, y):

| Point | x, y |
|---|---|
| A corners NW / NE / SE / SW | 578.78, -348.51 / 592.58, -341.02 / 596.09, -347.48 / 582.29, -354.97 |
| B corners NW / NE / SE / SW | 581.50, -355.40 / 595.25, -347.93 / 598.76, -354.39 / 585.01, -361.86 |
| C corners NW / NE / SE / SW | 585.93, -361.36 / 599.68, -353.89 / 603.17, -360.31 / 589.41, -367.77 |
| D corners NW / NE / SE / SW | 588.58, -368.23 / 602.33, -360.76 / 605.82, -367.18 / 592.06, -374.64 |
| E corners NW / NE / SE / SW | 592.98, -374.14 / 606.74, -366.67 / 610.29, -373.22 / 596.54, -380.69 |
| W wall mids A..E | 580.54, -351.74 / 583.25, -358.63 / 587.67, -364.57 / 590.32, -371.44 / 594.76, -377.42 |
| E wall mids A..E | 594.34, -344.25 / 597.01, -351.16 / 601.43, -357.10 / 604.07, -363.97 / 608.52, -369.95 |
| N wall centre / S wall centre | 585.68, -344.77 / 603.39, -376.97 |
| Building centre | 594.26, -360.99 |

Materials used in the massing (names shared with other heroes):
- `MAT_BrickRed`: walls (red-brown brick in Google 3D).
- `MAT_RoofMembrane` (0.82 grey-white): flat roofs (white in top-down).
- `MAT_CastStone`: coping rim (placeholder; may be metal).
- `MAT_MetalGrey`: rooftop duct / vent runs.

## Not modelled (lidar-checked)

- **W side, 1.5-4 m off the W walls** (u 337.5..341.3), along the whole row:
  - a 25.2-26.3 surface at v -599.5..-594.3 (cell spread 0.6);
  - rough 26.5-28.4 returns at v -608.5..-601.3 (cell spread 1.1);
  - 25-28 returns in every 0.3 m bin from u 339.2 to 341.
  These are 2-4 m over grade (DEM 23.5-24.5). They are most likely shrubs / small trees, possibly with entry stoops,
  canopies or railings in them (top-down shows dark-grey items against each unit). Check in Street View.
- **E side:** no solid outside the E walls. Sparse returns 0.3-1.2 m out at roof height rising 0.2-0.4 m outward
  (gutters, downpipe heads or wires), and nothing at all from u 359.7 to 362 (a narrow lane in shadow).
  - The 27.4-27.9 DSM cells along u 358.6-359.8 are **DSM interpolation** across that unlit lane, not a canopy.
  - Low 24.0-24.5 returns at u 363-365 are a fence or low wall.
- **N alley** v -578..-582 (4 m to Disability Resources): almost no returns. The 25.7-26.8 DSM there is
  interpolation between the two walls. The neighbour's S wall face is at v -576.5..-577 (returns 25-31.6).
- **Flat 27.9-28.1 surface SW of E** (u 337-342, v -616.5..-617), about 1.5 m over the rising grade: a retaining wall
  top, step or landing on the hillside. It belongs to the site, not the building.
- Tree crowns over E and S of the building (36-50 m), and the neighbours: Disability Resources N of v -576.5,
  way/27591674 W of u 336 (roof 33.4), the Roselawn row E of u 365.

## Lidar check (hero.py verify)

```
iou_lidar_tolerant 0.7159 (gate 0.95: waived, see below)      roof_residual_median_abs 0.05 (target 0.15: ok)
roof_residual_p95_abs 0.44 (target 1.0: ok)                    roof_bias_median -0.04
cells_lidar_only_beyond_1m 281                                 cells_model_only_beyond_1m 0
model_max_z 32.05                                              triangles 292 (shadow 292, collider 292)
```

`verify.json` is ok with the waiver below (run with `--accept-iou`). The roof fits to a few cm: the residual
median is 0.05 m. The worst cells (+0.5..+0.85 DSM over model) all straddle a 0.4 m step or a coping, where the
max-of-cell DSM takes the higher side.

**IoU.** `src/iou_cells.py` copies verify's masks outside Blender (same 0.7159 / 281 / 0) and classes the
lidar-only cells:
- **173 TREE:**
  - 146 rough cells (raw-point spread > 1 m): the crowns over E, S of the S wall, and on the hillside.
  - 27 smooth crown tops at 37-50 m (12-20 m over grade).
- **63 NEIGHBOUR:** cells within 1.5 m of other OSM buildings inside the 6 m check ring.
  - Disability Resources (roof 31.3-31.7, 4 m N).
  - way/27591674 (roof 33.4, W).
  - The Roselawn row (E).
- **37 LOW**, all 2.5-4.7 m over grade and smooth:
  - DSM interpolation across the unlit N alley (v -578.4..-579.4) and E lane (u 358.6-359.8).
  - The shrubs / entry features along the W side.
- **8 OTHER:** smooth 29.3-32.0 cells under the SW and SE crowns, at 338-341 / -613..-616 and 362-364 / -615..-616.
  The raw points there are crown fringe. No building surface is visible.

None of these cells is Margaret Morrison Apartments structure, and the model has no model-only cells.

Waiver used (`--accept-iou`): "lidar-only cells are the tall tree crowns over and S of the S unit and on the
hillside (173 cells, 12-20 m crowns), the neighbouring buildings inside the 6 m check ring (Disability Resources
4 m N, way/27591674 W, Roselawn row E: 63), DSM interpolation across the unlit 4 m alley N and 2 m lane E plus
shrubs along the W side (37), and 8 ambiguous cells under crowns (src/iou_cells.py); 0 model-only cells".

## Helper scripts (`src/`, run from `blender/reference/margaret_morrison_apts/src` with `python`)

- `cache.py`: rebuilds `_pts.npy`, `_dem.npy`, `_dsm.npy` from `ref.json` and prints the OSM edges / neighbours.
- `zgrid.py u0 u1 v0 v1 step [max|p50|min|n|p90|p10]`, `demgrid.py u0 u1 v0 v1 step [dem|dsm]` (TH env, 28.5).
- `edges.py u|v lo hi step zmin zmax a0 a1`: roof-edge extremes per strip.
- `wallhist.py u|v a0 a1 b0 b1 z0 z1 [bin]`: wall-face histograms.
- `bumps.py`: rooftop returns per unit.
- `iou_cells.py [-v]`: the IoU explanation above.
- `_pts.npy`, `_dem.npy`, `_dsm.npy` are regenerable caches (not source).

## Facades (pass 2)

`src/facades.py` (re-runnable: it re-execs `massing.py` without verify / save, rebuilds every other child collection
of `MARGARET_MORRISON_APTS`, adds box UVs, runs the lidar check and saves):
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/margaret_morrison_apts.blend --python blender/reference/margaret_morrison_apts/src/facades.py`

**Evidence.** There is **no Street View** anywhere near this building. The pano API returns "no imagery" in the
W court. The row sits inside a block, between the Margaret Morrison St buildings (W, with the court and a round
fountain), Disability Resources (N, 4 m alley) and the Roselawn row (E, about 5 m lane). The survey is Google 3D
obliques only, done in one render-lock burst and then released:
- Heading 55 from over the SW: the W faces of A-C in shadow, plus all 5 roofs.
- Headings 250 / 235 from over the Roselawn row: the E faces of A-E.
- Headings 61 and 160 were blocked by the W building and the S crowns.
- The CMU Housing page has no exterior photo.

What the obliques show:
- Dark red-brown brick.
- White membrane roofs with a light coping rim.
- A light duct run along the row at mid-depth (the massing's `M_RoofRun_*`), with short cross arms and small dark
  boxes beside it.
- On both long faces: a row of small light window frames just under the coping and a second row about half way
  down.
- At the foot of each unit, on **both** long faces: one light shape (white door / concrete stoop) a little N of the
  unit's centre.

The mesh is too coarse for mullions or exact window sizes. Counts and sizes therefore follow the three-level
townhouse type (CMU Housing 111-130 plans: lower / entry / upper level; window A/C units in the bedrooms).

**Reading: two back-to-back townhouse apartments per unit**, one entered from the W court and one from the E lane.
This is an assumption: no source says how many apartments each unit holds.

**Levels** (relative to each unit's membrane zr, so they step 0.4 m with the roofs):
- Lower FFL zr-8.1, which is grade-1.2 (half-sunk).
- Entry FFL zr-5.6, which is grade+1.1..1.4.
- Upper FFL zr-2.9.

**Long faces (W and E, each unit).** Three window columns at d = 1.45, L/2 and L-1.45 from the unit's N end:
- Upper row: sill zr-2.05, head zr-0.65, three 0.95 m white double-hung windows.
- Entry row: sill zr-4.75, head zr-3.30, two windows (columns 2 and 3).
- Lower row: sill zr-6.55, head zr-5.85, two hopper windows just over grade, kept only where the sill clears grade
  by 0.12 m.
- The door is in column 1: a white panel door with a dark-glass transom at the entry FFL.
- It stands on a concrete stoop, with a 1.2 m landing and steps straight out to grade (6-8 risers, about 3 m
  projection), and black steel rails on both sides.
- About one upper window in three has a white window A/C box.
- Every window has a cast-stone sill and a brick soldier lintel 2 cm proud.
- Each E face has one downspout at its N end with a conductor head, plus a scupper box on the roof (the lidar shows
  light returns just outside the E walls at roof height).

**End faces.** These are assumed, because no imagery shows them:
- A's N face is in the 4 m alley. E's S face is mostly buried by the hill.
- Each gets one window per apartment half, 4 m in from each long face, on the upper and entry rows (only where the
  sill clears grade, so E's S face has the upper row only).

**Stagger returns.** The 0.9-1.05 m of end wall that each projecting unit shows at a step gets a plain brick skin
(`*_W_return`, `*_E_return`). Long-face skins wrap the outer corners by +OFF and stop -OFF short at the inner corners,
so nothing pokes through a neighbour's roof.

**Roofs** (`MARGARET_MORRISON_APTS_ROOFS`):
- `F_Roof_coping`: a light cast-stone cap ring per unit, 0.16 m outside the walls (over the 0.12 m skins), inset
  0.32 m, from zr-0.06 to zr+0.32. It covers the massing's coping ring, which stays as the lidar-checked volume.
  This object collides.
- `F_Roof_detail` (`cm_collide = 0`), on each roof:
  - two MetalGrey cross arms (3.8 x 0.28 x 0.28 m) at the ends of the measured duct run;
  - a dark roof hatch E of the run;
  - two dark vent stacks.

**Collections:**
- `_FACADE_W` / `_FACADE_E` / `_FACADE_N` / `_FACADE_S`: brick skins with reveals, glass, door leaves and stoops.
  These collide.
- `_TRIM_DETAIL` (`cm_collide = 0`): window frames, sills, lintels, A/C boxes, door trim, rails and downspouts.

**Materials** (8, shared names): `MAT_BrickRed`, `MAT_RoofMembrane`, `MAT_CastStone`, `MAT_MetalGrey`,
`MAT_GlassDark`, `MAT_WhiteMetal` (frames, doors, A/C), `MAT_MullionDark` (rails, downspouts, hatches, vents) and
`MAT_Concrete` (stoops). No signs: no lettering or number is visible in any imagery, and "5148" is only a Google map
label.

**Checks:**
- `hero.mjs stats`: ok. 6,902 triangles over 50 objects and 8 materials. Shadow proxy 292 tris (massing), collider
  4,700.
- `hero.mjs verify --accept-iou ...`: ok with the waiver. The fit improved slightly because the skins fill
  edge cells:
  - iou_lidar_tolerant 0.7300 (was 0.7159)
  - roof_residual_median_abs 0.05 / p95 0.41 (was 0.44) / bias -0.03
  - cells_lidar_only_beyond_1m 267 (was 281), cells_model_only_beyond_1m 0
  - iou_osm 0.894 (the stoops and cap lips add a little coverage outside the outline)
  - model_max_z 32.05

**Renders** (workbench, `renders/facades/`, `--hide-ref`, eye 1.6 m over the DEM):
- `w_court_eye` (W court, toward B-D)
- `e_lane_eye` (N end of the E lane, looking S)
- `n_alley_eye` (alley NE corner)
- `oblique_sw` and `oblique_e` (matching the Google 3D headings 55 / 250)

There is no eye-level imagery to compare against, so the renders were checked against the obliques: five
staggered, stepped brick units, two window rows under the coping, a light entrance at the foot of each unit on both
sides, and the duct runs on the roofs.

**Open for review:**
- The door side and count: both faces, one door per unit face, column 1 (N of centre). This is plausible from the
  obliques but not confirmed.
- Whether the E stoops run straight out into the 5 m lane or along the wall.
- Whether the lower level and its hopper windows exist. They are inferred from the wall height and the 111-130 plan
  names.
- Window sizes and the exact column positions.
- Whether the coping is stone or metal.
