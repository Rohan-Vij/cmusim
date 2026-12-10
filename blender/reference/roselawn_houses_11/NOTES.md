# Roselawn Houses, 11 Roselawn Terrace (OSM way/27591583), slug `roselawn_houses_11`

## Identity

- OSM tags: `building=dormitory`, `operator=Carnegie Mellon University`, `residential=university`. OSM gives no name or
  address. The address comes from the task brief.
- This is one of the three two-storey rows of CMU's **Roselawn Houses** on the private Roselawn Terrace, off Margaret
  Morrison St. The rows are upper-class student housing: four townhouses per row, apartment singles and doubles over
  two floors.
  - The task brief gives 1912, 2 storeys, brick, ~281 m2 (the OSM outline) and ~8 m.
  - Quad3's renovation page says 1930s-40s, with Mission and Arts & Crafts influences. The date is uncertain; the
    design is the same either way.
- This is the **E row**, the mirror twin of 10 Roselawn (`mm_house_27591588`) across the street. Its street front
  faces **W** (-u). 10 Roselawn's faces E.
- The same design, seen in Street View (Jul 2007):
  - two shared one-storey porches, each spanning two houses, with X-lattice rails, square posts and concrete steps;
  - a cream stucco upper floor;
  - dark green trim;
  - a hipped dark-shingle roof skirt with a dark fascia round a flat white deck;
  - red-brick chimneys.
- **Match 10 Roselawn's facade pass** (`blender/reference/mm_house_27591588/src/facades.py`, NOTES.md "Facades"): the
  same materials, window / door / lattice details and porch build-up, mirrored in u.
- **Manifest name:** `Roselawn Houses (11 Roselawn Terrace)`. No sign or lettering was seen.
- Neighbours:
  - Spirit House is 11 m E (behind), u 418-427.
  - Tech House is 13 m S, v < -604.
  - 10 Roselawn is across the street, u 365-376.
- Sources for the manifest:
  - https://www.cmu.edu/housing/our-communities/residences/roselawn.html
  - https://www.cmu.edu/conferences/accommodations/portfolio/roselawn-houses.html
  - https://www.quad3.com/carnegie-mellon-university-roselawn-terrace-student-housing.php

## Frames

- W (world): X east, Y north, Z = NAVD88 - 272.
- G (grid): rotated +28.55 deg, the same grid as 10 Roselawn. u = x cos + y sin, v = -x sin + y cos.
  - **+u = ENE**, away from the street. The street front is the W (-u) side.
  - **+v = NNW**, toward Margaret Morrison St (the N end).
  - `src/massing.py` has `G(u, v)` -> world xy.

## Massing (ROSELAWN_HOUSES_11_MASSING, 12 objects, 152 tris)

| Object | Extent (G) | z | Evidence |
|---|---|---|---|
| `M_Body_Ground` | walls u 397.00..406.20, v -591.45..-566.80 (9.20 x 24.65 m) | 20.56 -> 25.75 | wall-face returns on all four sides (below); brick |
| `M_Body_Upper` | same | 25.75 -> 27.90 | cream stucco upper floor |
| `M_Breast_N` | u 402.50..404.55, v -566.80..-566.40 | 20.56 -> 27.90 | 31 full-height N-wall returns (z 22.6-27.6) stand 0.35-0.45 m proud over u 402.5-404.5; brick chimney breast, no stack above the eave |
| `M_Roof` | eave u 395.85..406.80, v -592.50..-566.10; deck u 397.55..405.45, v -590.80..-567.85 | soffit 27.90, fascia 28.10, deck 29.20 | hip skirt profiles in `src/prof.py`; deck p10/50/90 29.00/29.21/29.31 over 3,723 returns |
| `M_Porch_S` | u 393.20..397.00, v -590.60..-580.10 | top plane z = 0.2073 u - 56.228 (25.25 at the edge, 26.07 at the wall), 0.35 m slab | plane fit over 890 returns, median abs res 0.02. The porch roof returns run under the main eave to the wall |
| `M_Porch_N` | u 393.20..397.00, v -578.45..-568.10 | same plane | gap v -580.1..-578.45 has no porch returns |
| `M_Chimney_N` | u 398.35..399.50, v -567.45..-566.80 | 27.90 -> 30.80 | 9 returns, z 29.96-30.84. Near the front corner, ends at the N wall, no breast under it |
| `M_Chimney_S` | u 399.15..400.05, v -591.45..-590.70 | 27.90 -> 30.45 | 4 returns, z 30.00-30.41. Ends at the S wall |
| `M_Flue_1..3` | ~0.65 m squares at u ~403.7, v -585.1 / -579.3 / -573.05 | -> 30.75-30.80 | on the three party walls, 3.0 m in from the front wall, 2.5 m from the back. Dark vents in the Google top-down |
| `M_Flue_4` | u 398.55..399.20, v -579.15..-578.50 | -> 30.75 | 2 returns at 30.62-30.78, the twin of 10 Roselawn's `M_Flue_4` |

**Eaves are deeper than at 10 Roselawn.** That hero assumed 0.45 m everywhere; here the walls are measured from
wall-face returns:
- **W (front):** the porch-roof returns continue under the main eave to u 396.99-397.08. The porch gap has wall
  returns at u 396.86-396.97, so the wall is at 397.00, a **1.15 m** front eave.
- **E (back):** 20 returns at u 405.81-406.23, so the wall is at 406.20, a 0.6 m eave.
- **S:** 40 returns along the whole wall at v -591.29..-591.61, so the wall is at -591.45, a 1.05 m eave.
- **N:** returns at v -566.75..-566.87, so the wall is at -566.80, a 0.7 m eave.
- The party-wall flues are 6.0-6.2 m apart, which confirms the end walls.

**Lots** (party walls at the flues), S to N:

| House | v |
|---|---|
| 1 | -591.45..-585.1 |
| 2 | -585.1..-579.3 |
| 3 | -579.3..-573.05 |
| 4 | -573.05..-566.8 |

- Porch centres: S -585.35 (party wall 1|2) and N -573.28 (party wall 3|4). As at 10 Roselawn, each porch covers a
  pair of doors either side of a party wall.

**Grade and levels:**
- Base 20.56 = lowest bare-earth cell within 1.5 m of the walls (20.86, at the N end) - 0.3 m.
- Grade:
  - Along the W front, 22.3 (S) falling to 21.4 (N), then 20.4-20.9 just past the N end.
  - Behind (E): 22.6 (S) to 21.1 (N).
  - S end: 22.3-22.6, rising S to 23.6.
  - N of the N wall: 20.9-21.1.
- First floor: about 22.9-23.0, as at 10 Roselawn. Street View shows 3-4 concrete steps to each porch and a
  flight of steps up from the street walk to the N porch.
- Storeys:
  - Ground floor to the belt at 25.75, just under the porch-roof soffit (the porch roof meets the wall at 26.07).
  - Upper floor 25.75 -> 27.90 soffit.
  - The roof skirt rises 1.1 m to the deck at 29.20.

**World corners of the walls:**

| Corner | World (x, y) |
|---|---|
| SW (front S) | 631.39, -329.79 |
| NW (front N) | 619.61, -308.14 |
| NE (back N) | 627.69, -303.74 |
| SE (back S) | 639.48, -325.40 |
| Centre | 629.54, -316.77 |

- Porch front centres: S 625.14, -326.25 and N 619.37, -315.65.
- A street eye point in the porch gap, u 386: 615.92, -324.38. Look at heading ~62 (toward +u).

## Verify (hero/verify.json)

- Roof residual median abs 0.10 m, p95 0.30, bias -0.08, 127 cells.
  - The worst cell is `M_Flue_4` (30.75 against DSM 30.06; its two raw returns reach 30.78).
  - Then the deck over its 0.2 m drainage dip and tree smear at 29.4-29.8.
- `iou_lidar_tolerant` 0.618 (IoU waiver passed). The 259 lidar-only cells are classified by `src/iou_cells.py`,
  which reproduces 0.618 exactly. None is structure of this row:
  - 211: multi-return tree crowns. The big trees over the N end and NW corner (33-38) and along the E back over the
    skirt (31-37).
  - 25: smooth high canopy, crown tops 30-38 outside the eave.
  - 13: crown edges and branches. One is a floating 28.0-28.3 layer at u 400.5-402.5, v -564.5..-561.5, with no
    returns in the 1.6 m gap to the N eave and bare ground under it. Also lawn trees in front of the porch gap
    (u 390.5).
  - 9: low shrub cells in front of the porches and at the N end.
  - 1: the strip S of the S eave (below).
- `cells_model_only_beyond_1m` = 0.
- Re-run `node scripts/hero.mjs verify roselawn_houses_11 --accept-iou "<same reason>"` after changing the massing. The
  reason is in `hero/verify.json` (`iou_waiver`).

**Not modelled:**
- A tree canopy layer at z 29.6-30.5 over the SE roof corner (u 405.9-409, v -589.8..-587.7). It runs past the eave to
  u 409 at the same height, so it is crown, not a chimney.
- A flat 2 m strip at z 24.5-24.96 just S of the S eave (v -593.3..-595.4, u 392-410), 1.5-2.3 m over the rising
  grade. It is separate from the building, with no returns between -592.5 and -593.3: a clipped hedge, a low wall
  with shrubs or a pergola. Leave it to landscape.

## For the facade pass (Street View Jul 2007, pano "6 Roselawn Terrace" at 40.442063, -79.938224, headings 25 / 62 / 110; Google top-down)

**W front (street, -u)**
- Same as 10 Roselawn's E front, mirrored.
- Two porches with shed roofs (dark shingle), square green posts, X-lattice rails between brick piers, and concrete
  steps.
- Ground floor:
  - Brick at the porch ends.
  - **Cream wall round the paired entrances** under each porch.
  - Glazed doors with sidelights or windows.
- Upper floor:
  - Cream stucco.
  - Multi-pane double-hung windows, singles and pairs, with green casings.
  - About 4 window groups per pair of houses.
  - The upper windows sit close under the deep 1.15 m eave.
- The porch gap (v -580.1..-578.45) shows the two-storey wall at u 397.0, cream, with a ground-floor window.
- Street View shows the roof eave with a dark fascia and a slight step near the middle of the front. That is probably
  perspective; the lidar eave is straight (±0.15 m).
- `M_Chimney_N` (brick) shows at the N front corner of the roof.
- Lay out the doors and windows like 10 Roselawn's front, mirrored. Per porch pair centred on the party wall:
  - doors at ±0.75;
  - twin windows at ±3.9;
  - upper singles at ±1.05.
- Use 10 Roselawn's window rows, shifted +0.1 for the higher porch line:
  - upper 26.25-27.6, kept under the 27.90 soffit;
  - ground 23.85-25.20.

**N end**
- Brick ground floor, stucco upper floor and the hipped skirt (heading 25 view).
- `M_Breast_N` is a brick breast at u 402.5-404.55 (the back half). Give it a corbel at the belt and stop it under the
  soffit; 10 Roselawn's N breast is the model.
- Windows: two upper singles and one ground single, ASSUMED.

**S end**
- Not seen closely. It faces a hedge or pergola strip 1.8 m away.
- One small upper window, ASSUMED, as at 10 Roselawn.

**E back (+u)**
- Not seen in Street View: trees and Spirit House behind.
- ASSUMED, as at 10 Roselawn's W back: per pair, back doors at ±1.10 on the party wall, with concrete stoops, plus
  kitchen singles and twins.
- Grade behind is 21.1-22.6, so the back doors need 1-3 steps down from FF 23.0.

**Roof**
- White membrane deck (Google top-down).
- Three party-wall flues, `M_Flue_4` and two chimneys (all modelled). Give them concrete caps and flue pots.
- No TV mast seen.

**Materials** (same names and values as 10 Roselawn, so the runtime shares them): `MAT_BrickRed`, `MAT_Stucco`,
`MAT_RoofShingle`, `MAT_RoofMembrane`, `MAT_Soffit`. The facade pass adds `MAT_WindowFrameGreen` (trim, doors, posts,
rails), `MAT_Glass` and `MAT_Concrete`, for 8 in all.

**Uncertainties**
- The E wall (0.6 m eave) rests on 20 returns. The front eave is much deeper (1.15 m). That asymmetry is measured, but
  ±0.15 m.
- The year: 1912 (task brief) against 1930s-40s (Quad3).
- The N breast's purpose: a chimney breast without a stack, or an enclosed stair. Its height and width are measured.
- The imagery is 2007, before the Quad3 renovation.
- The ground-floor brick/cream split under the porches follows 10 Roselawn and the 2007 imagery.

## Scripts (`src/`)

- `massing.py`: re-runnable. Rebuilds the massing collection, prints verify and saves.
- `an.py`: writes `_pts.npy` / `_uv.npy` and prints the 0.5 m height map.
- `prof.py`: cross and long roof profiles.
- `prof2.py`: high points and the N-wall band.
- `prof3.py`: wall-face returns and chimney clusters.
- `iou_cells.py`: lidar-only cell classifier.

## Facades (`src/facades.py`, 2026-12-09)

- Re-runnable. It re-execs `massing.py` (no verify or save), rebuilds every non-massing child collection, box-projects
  UVs (1 unit = 1 m), runs the lidar check and saves.
- It mirrors 10 Roselawn's post-review `facades.py` in u, with the same builders, materials and details.
- Skins sit `OFF` = 0.10 m proud of the massing walls, and glass sits at w = 0.015, so the massing stays the shadow and
  collider source.

**Evidence** (reference only; nothing saved or traced). All of it is Street View Jul 2007, pano "6 Roselawn Terrace"
(40.442063, -79.938224) = local (617.30, -326.11) = grid (386.38, -581.48):
- **Heading 62 (fov 90):** the whole W front.
  - Two porches, with the same build-up as 10 Roselawn.
  - A small front gable on the eave over the S pair, which is also on this row.
  - The N chimney near the NW corner.
- **Heading 40 (fov 50):** the N porch.
  - Brick at its N end.
  - Two glazed doors near the porch centre, in a cream wall.
  - A window at the S end.
  - Concrete steps with a pipe handrail.
- **Heading 58 (fov 35):** the porch gap. The ground floor between the porches is cream with a window, not brick as
  in 10 Roselawn's gap.
- **Heading 82 (fov 50):** the S porch, the gable over the close pair of upper singles, and brick at the S end.
- The URL `fov` is the viewer's *vertical* fov. `renders/review/views.py` converts it to horizontal (1536 x 640), and
  its `sv*` renders then frame like the panos.
- No house numbers or lettering were legible, so there are no `SIGN_` panels.

**Collections and objects** (24 mesh objects)

| Collection | Objects | Contents |
|---|---|---|
| `_FACADE_W/E/N/S` | `F_<side>_skin` | Brick skin from grade - 0.3 to the belt at 25.75, then stucco to the soffit, with a green belt board. Glass, door leaves, green sills and mullions. On the W front the ground floor is stucco from FF 23.0 to the belt over v -588.25..-570.38: both entrance bays, the inner porch ends and the gap. Brick stays at the outer porch ends and below FF. |
| `_PORCHES` | `F_Porches` | Brick piers (0.45 m) under every post, with recessed `MAT_Soffit` panels between. Concrete deck at FF 23.00, 0.26 m green posts, post-line beam and top rails. Front steps: S porch 5 risers of 0.166, N porch 8 of 0.193, counted from the DEM. Back pads and flights from the DEM: 3 / 5 / 7 / 7 risers. |
| `_ROOFS` | `F_Roof_gable_caps` | The front gable prism over the S pair (centre v -585.35, half-width 1.95, ridge 29.22 from the fascia to the deck edge, boarded face). Concrete caps on both chimneys and all four flues. |
| `_TRIM_DETAIL` (`cm_collide` = 0) | `F_*_detail`, `F_Porch_detail`, `F_Roof_detail` | Sashes (6-over-1 upper sash), board casings with head caps, 9-lite glazed doors, lanterns, X-lattice rails (~0.7 m panels), pipe handrails, porch fascia and gutters, main-eave fascia and gutter, downspouts, gable verge boards and louvre, flue pots. |

**W front layout (grid v)**, porch centres vc = -585.35 (S) and -573.28 (N):
- **Doors:** 0.90 x 2.05 at vc +/- 0.75, with a lantern on the outer side of each.
- **Ground twins:** 1.50 at vc +/- 3.90. There is also a single in the porch gap at v -579.28.
- **Window rows (sill, head):**
  - Upper: 26.25-27.60. The porch roof meets the wall at 26.07, and the casings stop at 27.76, under the 27.90 soffit.
  - Ground: 23.85-25.20.
- **Upper groups, S to N:**
  - S pair: singles at vc - 4.50 and vc - 3.30; the gable pair of singles at vc +/- 0.65 on one ledge; a twin at
    vc + 3.90 with a ledge.
  - N pair: a 2.20 m triple at vc - 3.90 with a ledge; singles at vc +/- 1.05; a twin at vc + 3.90.
- **This differs from 10 Roselawn's hero,** which kept a twin at each S end. The 2007 pano (headings 40 / 58 / 82)
  shows these groups, and they are the ones 10 Roselawn's review (defect 3) saw on that row.
- **Ledges** (green window boxes) sit on the porch roof, at z 25.98-26.18.
- **One downspout,** at the S edge of the porch gap.

**Assumed faces** (no imagery):
- **E back** (as at 10 Roselawn's W back, mirrored). Per pair, centred on the party walls -585.1 and -573.05:
  - doors (0.85) at +/- 1.10, with concrete pads, steps and lanterns toward the party wall;
  - kitchen singles (24.25-25.20) at +/- 2.45;
  - twins at +/- 4.35 on both floors;
  - upper singles at +/- 1.55;
  - downspouts at v -582.2 and -579.3.
- **N end:**
  - Upper singles at u 398.95 and 401.10, and a ground single at u 400.05. These are in the front half, because the
    measured breast `M_Breast_N` takes u 402.50-404.55.
  - The breast is the massing volume, brick and 0.40 m proud. The facade adds a corbel course at the belt and a top
    course under the soffit.
- **S end:** one small upper window (0.70) at the centre, u 401.6.
- No TV mast: none in the lidar or the imagery for this row.

**Materials** (8, the pack's 8-mesh cap): `MAT_BrickRed`, `MAT_Stucco`, `MAT_RoofShingle`, `MAT_RoofMembrane`,
`MAT_Soffit`, `MAT_WindowFrameGreen`, `MAT_Glass`, `MAT_Concrete`. Names and values are the same as 10 Roselawn's.

**Checks**
- `hero.mjs stats`: all ok.
  - 7,255 triangles.
  - 24 objects.
  - 8 materials; glass naming ok.
  - Shadow 150 / 3k.
  - Collider 4,288 / 16k.
- `hero.mjs verify --accept-iou <existing waiver>`: ok. Every figure is unchanged from the massing or better:
  - roof median 0.10, p95 0.30, bias -0.08;
  - `iou_lidar_tolerant` 0.6265 (was 0.618);
  - 254 lidar-only cells (was 259);
  - 0 model-only cells.

**Renders** (`renders/review/`, WORKBENCH; `eevee/sv62.png` lit). All were made under the render lock with
`renders/review/views.py`:
- `sv62`, `sv40`, `sv58`, `sv82`: the pano views, at the pano spot, eye 1.6 m over the DEM. Porch rhythm, steps and
  handrails, the gable, the chimneys, the upper window groups and the brick/cream split match the panos.
- `n_end`, `e_back`, `se`, `nw`, `roof_w`.

**Open points for review**
- The trim colour is from 2007. The Quad3 renovation may have repainted it.
- The exact spacing of the S pair's two S-end singles and the gable pair is not clear in the 2007 pano (low
  resolution, tree shade).
- The ground-floor brick/cream boundary at the outer porch ends (vc -/+ 2.9) follows 10 Roselawn. The pano shows
  brick there, but not exactly where it ends.
- The porch base is brick piers with dark panels, as at 10 Roselawn after review. The S row has lattice skirts
  (2019).
- Site items left to landscape: the hedge or pergola strip S of the S end, the front shrubs and the walks.

## Export-pass changes (after review)

- `PORCH_T` 0.35 → 0.20 and the post-line beam 0.15 deep (review defect 1): beam bottom 24.96, 2.36 m clear over the deck.
- First floor `FF` 23.00 → 22.60 (review defect 2): front steps 3 risers (S porch) / 5 (N porch); `GR` / `KIT` follow FF.
- Sill tops 1 cm above the reveal bottoms (review defect 5). Details in REVIEW.md "Fixes after review".
