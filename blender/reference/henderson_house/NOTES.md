# Henderson House: massing notes (for the facade pass)

OSM way/27591488 (OSM address tag 5118 Skibo Drive; CMU lists 5000 Forbes Ave, the campus address). Collection
`HENDERSON_HOUSE`, massing in `HENDERSON_HOUSE_MASSING` (`src/massing.py`, re-runnable:
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/henderson_house.blend --python blender/reference/henderson_house/src/massing.py`).
The script rebuilds the collection, runs the lidar check and saves.

## Facts

- One of the original Carnegie Technical Schools dormitories, designed by **Henry Hornbostel** and commissioned by
  Andrew Carnegie. Neither CMU page gives a construction year.
- **2003-04 renovation** by **RSH Architects** (Pittsburgh; principal David Noss), with Mosites Construction. It cost
  $3.9 M and reopened in August 2004.
  - Only the **two-storey fieldstone walls** were kept. They were braced while the rest was demolished, and the new
    building was built inside them and tied to them.
  - New storeys were added on top. CDFD says two floors were added; the 2007 CMU News piece says one.
  - The renovation added an elevator and a new sidewalk.
  - 15,770 sq ft. LEED Silver, called the first renovated US residence hall to be LEED certified.
  - Capacity went from 40 to 60 residents.
- CMU Housing:
  - Floor plans for a **ground, first, second and third floor**. 60 first-years in semi-suite singles and doubles.
  - Part of the WHeSco community with Welch and Scobell. Wellness house.
  - Kitchen, fitness, recreation and TV lounges are on the first floor.
- Sources (published, for the manifest):
  - https://www.cmu.edu/cdfd/buildings/henderson/index.html (architects, kept walls, added floors, area, LEED)
  - https://www.cmu.edu/cmnews/extra/050107_henderson.html (Hornbostel, renovation story, elevator, capacity)
  - https://cmu.edu/housing/our-communities/residences/henderson.html (floors, capacity, amenities)
- **Google Maps 3D survey.** One short burst inside the render lock. The 3D tiles loaded slowly and two headings
  hung the tab.
  - Seen: top-down; heading 150 (north face, close); heading 330 (south face, mostly hidden by trees); heading 60
    (looking along the bar from the west).
  - The facade pass should still do the full 8-heading survey and Street View, especially of the west annex, the
    north canopy and the south face.
  - **North face:**
    - Lower two storeys of grey rubble fieldstone, two window rows.
    - Above that, a red-brick storey with one window row.
    - Two red-brick **gabled wall dormers**, one near each end, each with a window.
    - A broad grey hipped roof.
  - **Roof:**
    - Grey shingle or slate.
    - Two small white stacks on the south slope.
    - A small white rectangle (skylight or hatch) on the west hip, near the eave.
    - A brick box with a white cap at the SE corner (the SE box below).
  - **South face:** dark stone below and red brick above where visible, with trees close in front.
  - **West end:** a dark, low flat-roofed annex.
  - **Between Henderson and Welch House** (north, about mid-length): a brown timber pergola or shelter in the trees.
    It is not separable in the lidar (rough tree cells) and is not modelled.

## Frame

Grid G: TH = +29.2 deg (CCW from east).
- u = x cos + y sin runs along the bar (ENE).
- v = -x sin + y cos runs across it. Larger v is north (NNW).
- Inverse: x = u cos - v sin, y = u sin + v cos.

At 29.2 deg both long eave scanlines are flat to < 0.15 m over 40 m (at 29.5 they drifted 0.2 m).

## Massing (all heights Z = NAVD88 - 272)

| Object | Plan (G) | Z | Evidence |
|---|---|---|---|
| `M_Stone` | u 226.2..265.45, v -652.1..-642.1 | ground-1 → 34.5 | Wall-face points at z 30.5-34.5 sit at v -642.25..-642.0 (N) and -652.25..-652.0 (S), u 265.3-265.5 (E). A horizontal ledge at 34.4-34.8 shows under both eaves. The W face is hidden by the annex, so it is assumed 0.4 m outside the upper wall like the other sides. |
| `M_Upper` | u 226.6..265.1, v -651.65..-642.55 | 34.4 → 39.6 | Wall-face points at z 34.5-38.5: v -642.75..-642.4 (N), -651.75..-651.5 (S), u 226.25-226.75 (W), 265.0-265.25 (E). The brick storey stands **0.45 m back** from the stone face. |
| `M_Roof` (hipped, closed) | eave u 225.45..266.0, v -652.75..-641.25; ridge v -647.0, u 231.35..260.3 | soffit 39.55, eave 39.80, ridge 42.18 | Least-squares slope planes over u 236-255 give 0.419 / 0.415 (22.6 deg), rms 0.03 / 0.07 m, meeting at v -647.00, z 42.22. Raw ridge p50 42.12 and p95 42.18. Eave points p50 39.81. Hip-end fits: 21.3 deg (W), 20.0 deg (E). **Overhang:** about 1.3 m past the brick wall on the long sides, about 1.1 m (W) and 0.9 m (E) at the ends. Ground returns under the eave prove it is open. |
| `M_Dormer_NW`, `M_Dormer_NE` | u 229.5..232.7 / 259.25..262.45, v -642.2..-645.3 | cheek eaves 40.65, ridge 41.30 | Gable ridge runs N-S, peaks at u 231.1 / 260.8. The main eave is **missing** in front of both (ground returns at v -641.7), so these are wall dormers rising off the brick wall. The massing keeps the main eave across the notch; the facade pass should cut it there. |
| `M_SE_Box` | u 261.6..265.1, v -651.65..-648.95 | 34.4 → 42.0 | Flat top: rim 42.0, inside 41.6-41.7. It is flush with the brick wall on the S and E faces, and the eave is cut in front of it (only the 34.4 ledge returns there). Brick with a white cap in Google 3D. Most likely the elevator added in 2004 (overrun or stair head). |
| `M_Stack_W`, `M_Stack_E` | u 234.95..235.6 / 249.5..250.15, v about -650.2..-649.35 | 40.4 → 42.02 | Raw points sit 0.6-1.0 m above the slope plane, tops 41.8-42.05. White in Google 3D (vent stacks or flues). |
| `M_Annex_W` | u 222.2..226.3, v -651.9..-648.0 | ground-1 → 32.2 | Flat roof: p50 32.18 (p5-p95 32.08-32.23) over 95 points. The DEM under it is 30.0-30.1, so it is only 2.1-2.2 m above bare earth. This is why its two west-edge cells count as "model-only" (the lidar mask needs > 2.5). It is a low west entrance or vestibule, dark in Google 3D. |
| `M_Canopy_N` | u 258.4..263.9, v -642.2..-635.8 | slab 31.05 → 31.45 | Flat: p50 31.41 (p25-p75 31.31-31.53), 401 points (17.8/m², as dense as the roofs), about 3.3 m above grade (28.1). It sits under the NE dormer, so it is probably the north entrance canopy. Modelled as a slab; **posts are left to the facade pass**. North of v -635.8 a rougher 29.9-32.2 surface continues to v -627 (u 260.5-265): possibly a covered walk, but more likely shrubs or trees. Not modelled. |

Grade, from the DEM:
- North side: 28.1-28.6, the low side (ground-floor entrances).
- South side: 29.9-30.1.
- West end: 29.5-30.0, rising steeply further west to 33+.
- East end: 29.3-30.0.

The stone base therefore shows about 6 m on the north and about 4.5 m on the south.

**Floor heights (estimate; the facade pass should check against window rows):**
- The ground floor sits about 28.6 and is partly below grade on the south.
- The first floor is about 31.4. The stone tops out at the 34.5 ledge.
- The second floor is about 34.6, in brick.
- The eave is at 39.8. The third floor must fit under the hipped roof and the wall dormers. Google 3D shows only one
  window row in the brick. Whether "ground" is a basement level, or the brick holds two storeys, is open.

Key world points (x, y):

| Point | x, y |
|---|---|
| Roof SW | 515.25, -459.81 |
| Roof NE | 545.04, -429.99 |
| Ridge ends | 517.60, -451.91 and 542.87, -437.79 |
| NW dormer face centre | 515.04, -447.85 |
| NE dormer face centre | 541.01, -433.33 |
| SE box centre | 547.14, -439.18 |
| Stacks | 522.39, -452.39 and 535.09, -445.40 |
| Annex centre | 512.84, -457.95 |
| Canopy centre | 539.66, -430.31 |
| Building centre | 530.12, -444.91 |

Materials used in the massing:
- `MAT_Fieldstone`: grey rubble stone.
- `MAT_BrickRed`: upper storey, dormers, SE box.
- `MAT_RoofShingle`: grey roof. A new name; rename to `MAT_Slate` if Street View shows slate.
- `MAT_Soffit`.
- `MAT_RoofMembrane`: flat roofs.
- `MAT_WhiteMetal`: stacks.

The annex walls are a placeholder (`MAT_Fieldstone`).

## Lidar check (hero.py verify)

```
iou_lidar_tolerant 0.7198 (gate 0.95: MISSED, waiver needed)    roof_residual_median_abs 0.195 (target 0.15: missed)
roof_residual_p95_abs 0.324                                       roof_bias_median -0.195
cells_lidar_only_beyond_1m 237                                    cells_model_only_beyond_1m 2
model_max_z 42.18 vs dsm_max_in_footprint 42.2                    triangles 132 (shadow 132, collider 132)
```

**IoU.** `src/iou_cells.py` (approximation, 231 of the 237 cells) classes the lidar-only cells as follows:
- **66: Hamerschlag House.** Its flat 38.6-38.8 roof starts 0.9 m east of Henderson's east eave (u 266.9+), inside
  the 6 m buffer. Part of it is inside its own OSM outline way/27591466.
- **127: tree crowns.** Raw-point spread p90-p10 > 1 m: north side (v -634..-640, crowns 33-39), the big
  SE crown (u 266-272, v -650..-657, up to 48), and the west end.
- **38: few-point / flat cells.** Mostly 0-9 raw points under the north tree line, where the DSM is interpolated
  (32-35), plus:
  - Hamerschlag edge cells.
  - Two low hedges at u 254-256, v -639 (z 32.3-32.5).
  - The rough strip north of the canopy (u 261.8, v -634.3).

None is Henderson structure. Leaving out the non-Henderson cells, the tolerant IoU would be about 0.997.

**Model-only cells.** The 2 cells are the annex's west edge (cells at x 511, y -458 and x 512, y -460). The annex
roof is real (raw points at 32.1-32.2 reach u 222.3), but it is only 2.1-2.2 m above the DEM, below the 2.5 m
lidar-mask threshold.

Suggested `--accept-iou` reason: "lidar-only cells are Hamerschlag House's flat roof 0.9 m east of the east eave
(66 cells) and tree crowns along the north side and the SE corner (127 rough cells) plus 38 sparse
under-canopy/hedge cells (src/iou_cells.py); the 2 model-only cells are the west annex roof (32.2, raw points)
standing only 2.1 m over the DEM".

**Roof median 0.195 is the DSM's max-of-cell bias on the 22.6 deg slopes, not a geometry error.**
`src/dsmcheck.py` shows, on 175 slope cells:
- The DSM equals the maximum of the raw points in the centred 1 m cell (median difference -0.01).
- That maximum sits +0.205 above the fitted planes.
- The DSM sits +0.19 above the model.

The planes fit the raw points to rms 0.03 m. As on Newell-Simon and Tepper, the roof stays on the points and is
not lifted. A ROOF_LIFT of about 0.1 (Baker, CFA) would pass 0.15 but move the roof off the points.

The worst cells (0.3-0.8 m) are:
- The stacks' DSM footprint (the max-surface cell catches the stack top).
- The SE box's north edge.
- The NE hip near the dormer.

## Uncertain or not modelled

- **West annex:** what it is (vestibule, elevator lobby, or a covered landing), its wall material, and whether its
  floor is below the DEM. Sparse 31.1-31.9 returns north of it (u 220.3-225.3, v -648..-646; 4.6 pts/m²) look like an
  open trellis, railing or shrubs. Not modelled.
- **North canopy:** posts and edges, and whether it continues north as a covered walk (rough returns to v -627).
- **Eave notches:** the main eave should be cut in front of both dormers and the SE box. The massing keeps it whole.
- **Window module, floor lines and storeys** inside the roof: see Floor heights above.
- **Ground-floor entrances** on the north (the low side, grade 28.1-28.6). The NW dormer bay has low 30.1-30.8
  returns in front of it (steps or a landing at u 225-231, v -640).
- **The skylight or hatch** on the west hip seen in Google 3D: too small for the lidar.
- **The timber pergola** between Henderson and Welch: no separable lidar.
- **Integration (from the run notes):** after integrating, run
  `cd pipeline && uv run python tree_hero_clash.py --hero henderson_house --fix`, rebuild and commit. The SE crown
  (u 266-272, v -650..-657) and the north tree line lie close to the eaves.

## Scripts (src/)

- `massing.py`: builds the massing and runs the lidar check.
- `fit.py`: edge and level fits on raw points (`TH` env var, default 29.5).
- `zgrid.py`: max, p50, min or count grids in G.
- `demgrid.py`: DEM or DSM grid in G.
- `dsmcheck.py`: DSM vs raw max vs model on the slopes.
- `iou_cells.py`: classifies the lidar-only cells.
- `_pts.npy`: the raw points (N×3), made from ref.json.

## Resume check (massing pass, second session)

- Re-ran `hero.mjs verify` on the saved .blend: the metrics are unchanged (table above), and `hero.mjs stats` gives
  132 triangles. The massing is final for the facade pass.
- West annex grade, re-gridded with `src/demgrid.py` and `src/zgrid.py`:
  - The DEM under the annex runs from 28.4-29.0 (north half) to 29.7-30.0 (south edge). The 32.2 roof therefore
    stands 3.2-3.8 m over grade on the north and 2.2 m on the south.
  - The two model-only cells are on the south-west corner, where the DEM is highest. This is a mask artefact,
    not missing structure.
  - The sparse 31.9 returns run along u 220-225 at v -646 and down u 220 to v -649, an L just north and west of
    the annex. That fits a trellis or pergola edge, and it stays unmodelled.
- A second Google 3D attempt (heading 60, low altitude) loaded only tree canopy and did not frame the building. The
  full 8-heading survey and Street View are still left to the facade pass.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/henderson_house.blend --python blender/reference/henderson_house/src/facades.py`. It
re-execs massing.py (no save), rebuilds `HENDERSON_HOUSE_FACADE_{N,S,E,W}`, `HENDERSON_HOUSE_ROOFS` and
`HENDERSON_HOUSE_TRIM_DETAIL` (every detail object has `cm_collide = 0`), adds box UVs, runs the lidar check and saves.
Every wall gets a skin proud of its massing face with recessed openings: fieldstone 0.15 m, brick 0.12 m, glass 0.03 m
(so 0.12 / 0.09 m reveals). The annex skin is only 0.05 m, with its coping flush, so its edge cells don't grow.

**Massing change (massing.py, `cut_roof`):** the main eave is now notched in front of both wall dormers and in front
of the SE box (S and E sides), as the lidar showed. Boolean cuts are applied to `M_Roof`, and their back faces sit just
inside the dormer / box volumes. The massing goes from 132 to 174 triangles.

### Evidence (viewed only, nothing saved)

- **Google 3D obliques, Dec 2026** (one Chrome session inside the render lock): top-down; heading 150 / 151 from over
  Welch House (N face, twice, the second at 40 m altitude, the clearest view); 165 (N face and the NE canopy corner);
  331 (S face: mostly trees); 75 (W end and annex); 255 (E end: hidden by a tree and by Hamerschlag House).
- **Street View:** no coverage. Pano requests on the walk between Welch, Henderson and Hamerschlag House return
  nothing, so the 3 street-level comparisons were made against the low obliques.

### Answers to the massing pass's open questions

- **Storeys:** 4, as CMU Housing lists. The N face shows 2 window rows in the fieldstone and 2 in the brick. The top
  brick row sits right under the soffit. Floor lines are taken as about 28.6 / 31.4 / 34.5 / 37.1. Window rows
  (sill-head): 29.45-30.85, 32.15-33.75, 35.30-36.75, 38.05-39.30. The dormer windows are 38.45-40.25.
- **Window module (N face, from the obliques; symmetric about u 245.85):**
  - End singles at u 227.8 / 264.0.
  - The dormer axes at u 231.1 / 260.85, one window per floor in the bay plus one in the gable.
  - Singles at u 234.4 / 257.3.
  - Pairs at u 238.2+240.4, 244.9+246.7 and 251.2+253.4.
  - The stone rows use the same columns.
  - The S face is assumed to use the same columns. It is hidden by trees in every view, and only rows 1-3 are
    modelled there because the S grade (29.9-30.1) is above the ground-floor sills. No brick windows in the SE box.
- **Wall dormers:** the dormer gables stand 0.35 m proud of the brick wall (v -642.2 vs -642.55). They are modelled
  as shallow brick bays that rise from the stone ledge through the notched eave into the gable. Each has a white rake
  and an eave return.
- **SE box:** brick with a white metal cap, no windows (obliques at headings 151 / 165).
- **West annex:** a mechanical enclosure. Heading 75 shows a white coping and two condenser fans in its top, and the
  lidar top is flat (max = min = 32.2). Modelled with fieldstone walls, a white coping, two dark fan grilles on top and
  a louvred service door on its W face. The sparse 31.9 L north and west of it stays unmodelled (fence or shrubs).
- **North canopy (u 258.4-263.9):** kept as the massing slab, with two dark round posts at its outer corners, a white
  fascia, the glazed double entrance door (with transom) at grade under it and a short flight of steps down to the
  walk. Google 3D shows a flight of steps at the wall foot there.
  - The lidar shows a low hump to 32.0 north of the slab (v -633..-636). Trees or a roof over the steps can't be told
    apart there, so it is not modelled.
- **NW entrance:** the 30.6-30.8 returns in front of the NW dormer bay (u 230.5-232.5, out to v -640) fit a small
  door hood 2.3 m over the 28.3 grade. Modelled as a white hood on two brackets over a single glazed door.
- **Roof:**
  - Grey shingle (`MAT_RoofShingle` kept; no sign of slate in the obliques).
  - White gutters on every eave run, broken at the notches.
  - Downspouts at u 236.4 / 255.5 on both long faces.
  - A ridge cap.
  - The white hatch / skylight on the W hip (u 227.1-227.95, v -647.9..-647.05).
- **Trim:** a cast-stone coping on the 34.5 stone ledge. Cast-stone sills on every window, plus cast-stone lintels in
  the fieldstone.

### Not modelled / uncertain

- No sign or lettering was readable in any view, so there is no `SIGN_*`. The review should check Street View or a
  photo if one turns up.
- S face window columns and doors (not seen), E end details (hidden by Hamerschlag House), the timber pergola between
  Henderson and Welch, and the fence round the annex.

### Check

- Renders (EEVEE, in the render lock), in `renders/`:
  - `f_n_walk.png`: the N walk at eye level.
  - `f_ne_canopy.png`: the canopy at eye level.
  - `f_s_walk.png`: the S walk at eye level.
  - `f_w_end.png`: the W end and the annex.
  - `f_oblique.png`: matches Google 3D heading 151. The dormers, the eave notches, the window rows, the SE box and
    the canopy all line up with the oblique.
- **`hero.mjs verify`** (no regression):
  - `iou_lidar_tolerant` 0.728, up from 0.7198. The gate is still missed for the reasons above, so a waiver is still
    needed.
  - `iou_lidar` 0.5979; `iou_osm` 0.7645.
  - `roof_residual_median_abs` 0.195; `p95` 0.324; `roof_bias_median` -0.194.
  - `cells_lidar_only_beyond_1m` 230, down from 237. The eave notches removed cells that the lidar sees as ground.
  - `cells_model_only_beyond_1m` 2. These are the same annex cells.
  - `model_max_z` 42.21 vs DSM 42.2.
- **`hero.mjs stats`:** 5406 triangles (shadow 174, collider 3420). OK.
- Still to do at integration (see Uncertain or not modelled): `tree_hero_clash.py --hero henderson_house --fix`, then
  `build_landscape.py` and a commit.

## Export pass (after review)

- The NE "canopy" is now a raised first-floor entrance landing (`M_Landing_N`) with a stair on its E side
  (`M_Stair_N_*`), and the NE door is on the first floor. The evidence is in REVIEW.md, "Fixes after review".
- The waiver reason was updated to the review's 230-cell classification: 120 tree crowns, 69 Hamerschlag House
  (63 + 6), 3 gazebo, 38 other crown/shrub/sparse cells, and the 2 annex model-only cells.
