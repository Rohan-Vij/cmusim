# Roselawn Houses, 28 Roselawn Terrace (OSM way/27591593), slug `roselawn_houses_28`

## Identity

- OSM tags: `building=dormitory` only. OSM gives no name or address. The address comes from the task brief.
- This is the **S row** of CMU's three two-storey **Roselawn Houses** rows on the private Roselawn Terrace, off
  Margaret Morrison St. The rows are upper-class student housing: four townhouses per row, apartment singles and
  doubles over two floors.
  - The task brief gives 1915, 2 storeys, masonry, ~269 m2 (the OSM outline, porches included) and ~10 m.
  - Quad3's renovation page says 1930s-40s, with Mission and Arts & Crafts influences, and three buildings of four
    apartments each. The date is uncertain; the design is the same either way.
- It stands W of the street, directly S of 10 Roselawn (`mm_house_27591588`), 1.6 m wall to wall (eaves 0.65 m
  apart). Its street front faces **E** (+u), like 10 Roselawn's.
- **Same design as 10 / 11 Roselawn**, seen in the Google 3D obliques (headings 225, 270, 90) and top-down:
  - white membrane deck with a dark hipped shingle skirt and dark fascia all round;
  - cream stucco upper floor (the back, W, shows cream on both floors in the 3D mesh; ground-floor brick at the
    ends is not clear there);
  - two shared one-storey porches on the E front, each spanning two houses, dark shed roofs with a gap between;
  - a small front-facing gable on the front skirt over the S porch (as on the other two rows), and a small gable
    on the back skirt near the middle;
  - brick chimneys at the N and S ends, small dark vents on the deck.
- Differences from 10 / 11 Roselawn, all measured:
  - It sits ~2.5 m higher on the slope (front grade 23.9-24.6 against 22.0-22.4 at 10 Roselawn).
  - The deck is gently crowned (ridge along v, 0.25 m over the deck edges), not flat.
  - The front (E) eave is deeper (1.15 m) and ends 0.2 m lower than the other three.
- **Manifest name:** `Roselawn Houses (28 Roselawn Terrace)`. No sign or lettering was seen.
- Neighbours:
  - 10 Roselawn, 1.6 m N (walls), its S eave at v -592.9.
  - Margaret Morrison Apartments, ~7 m W (E wall at u ~358-359), behind the back.
  - Tech House across the street to the E; big trees over the S end and the bank S of it.
- Sources for the manifest:
  - https://www.cmu.edu/housing/our-communities/residences/roselawn.html
  - https://www.cmu.edu/conferences/accommodations/portfolio/roselawn-houses.html
  - https://www.quad3.com/carnegie-mellon-university-roselawn-terrace-student-housing.php

## Frames

- W (world): X east, Y north, Z = NAVD88 - 272.
- G (grid): rotated +28.55 deg, the same grid as 10 and 11 Roselawn. u = x cos + y sin, v = -x sin + y cos.
  - **+u = ENE, toward the street.** The street front is the E (+u) side, the back is W (-u).
  - **+v = NNW**, toward 10 Roselawn and Margaret Morrison St (the N end).
  - `src/massing.py` has `G(u, v)` -> world xy.

## Massing (ROSELAWN_HOUSES_28_MASSING, 10 objects, 132 tris)

| Object | Extent (G) | z | Evidence |
|---|---|---|---|
| `M_Body_Ground` | walls u 366.45..375.80, v -618.70..-594.12 (9.35 x 24.58 m) | 21.93 -> 28.15 | wall-face returns on W, E, N (below); S by symmetry; brick |
| `M_Body_Upper` | same | 28.15 -> soffit (30.50 at the W eave line, 30.30 at the E, a plane in u) | cream stucco upper floor |
| `M_Breast_N` | u 367.35..369.85, v -594.12..-593.84 | 21.93 -> soffit | 60 full-height N-wall returns (z 25.2-29.9) stand 0.28 m proud over u 367.4-369.8; brick breast, no stack above it |
| `M_Roof` | eave u 365.65..376.95, v -619.35..-593.55; deck u 367.30..374.95, v -618.00..-595.20 | fascia 30.70 (W corners) / 30.50 (E corners), soffit 0.20 lower; deck edge 31.95, ridge 32.20 at u 371.08 | skirt planes W z = 0.8334 u - 274.204, E z = -0.7833 u + 325.588; deck halves W z = 0.0631 u + 8.781, E z = -0.0634 u + 55.722 (1,495 / 1,617 returns, med abs res 0.015) |
| `M_Porch_S` | u 375.80..379.05, v -617.30..-607.15 | top plane z = -0.1839 u + 97.588 (28.48 at the wall, 27.88 at the edge), 0.20 m slab | plane fit over 788 returns, median abs res 0.023 |
| `M_Porch_N` | u 375.80..379.05, v -605.55..-595.35 | same plane | the gap v -607.15..-605.55 has no porch returns |
| `M_Chimney_N` | u 372.85..373.90, v -594.80..-594.12 | soffit -> 33.00 | 13 returns, z 32.36-33.08; stands on the flush part of the N wall |
| `M_Chimney_S` | u 372.95..373.90, v -618.70..-618.05 | soffit -> 32.50 | 4 returns, z 32.34-32.47 (the trees S hide the rest) |
| `M_Flue_1` | u 368.45..369.10, v -606.70..-606.05 | -> 33.05 | 3 returns, z 32.33-33.08, on the middle party wall, back half |
| `M_Flue_2` | u 372.95..373.60, v -606.75..-606.10 | -> 32.65 | 3 returns, z 32.60-32.62, same party wall, front half |

**Walls** (`src/walls.py`, returns at z 25-30.3 under the eaves):
- **W (back):** 98 returns at u 366.3-366.75 along the whole wall (z 25.8-28.1), so the wall is at 366.45, a 0.80 m
  eave.
- **E (front):** the porch gap has returns at u 375.69-375.84 (z 25.9-26.7); the N-end returns stop at
  375.6-375.85. Wall 375.80, a **1.15 m** front eave, as at 11 Roselawn's front.
- **N:** the 1.6 m gap to 10 Roselawn lets the lidar see the wall: outermost returns at v -594.04..-594.25 over u
  370-375.5, so the wall is at -594.12 (0.57 m eave). Over u 367.4-369.8 the wall stands out to -593.80..-593.85:
  `M_Breast_N`.
- **S:** hidden by the bank and the trees. Two returns at v -618.67 / -618.90 (z 28.0, under the eave), and the
  mirror of the N wall about the middle party wall (-606.35) gives -618.58. Wall -618.70 (+/- 0.2), a 0.65 m eave.

**Lots** (party walls), S to N. The middle party wall is fixed by the two flues and the porch gap; the outer two are
the porch centres, as on the other rows (each porch covers a pair of doors either side of a party wall):

| House | v |
|---|---|
| 1 | -618.70..-612.2 |
| 2 | -612.2..-606.35 |
| 3 | -606.35..-600.45 |
| 4 | -600.45..-594.12 |

- Porch centres: S -612.22, N -600.45. Porch gap -607.15..-605.55, centred on the middle party wall.
- Base 21.93 = lowest bare-earth cell within 1.5 m of the walls (22.23, in the N gap) - 0.3 m.
- Grade (DEM):
  - E front, 1.5-4 m out: 24.6 (S) falling to 23.3-23.6 at the N end; mostly 24.0-24.5.
  - W back: 25.4 at the S end, 24.0-24.5, 23.8 at the N end.
  - N gap: 22.4-22.6 (1.5-2 m below the front grade).
  - S end: 26.1-26.8 and rising (the bank).
- First floor: about **25.0**, from the porch roof at the wall (28.48) less 11 Roselawn's porch-roof-to-floor
  height (3.47 m). That puts it 0.5-1.0 m above the front walk: 3-6 risers to each porch. ASSUMED, check in the
  facade pass.
- Storeys: ground floor to the belt at 28.15 (0.33 m under the porch roof at the wall, as at 11 Roselawn); upper
  floor 28.15 -> soffit 30.30-30.50; skirt rises 1.25-1.45 m to the deck edge at 31.95; crown to 32.20.

**World corners of the walls:**

| Corner | World (x, y) |
|---|---|
| SE (front S) | 625.80, -363.86 |
| NE (front N) | 614.05, -342.27 |
| NW (back N) | 605.83, -346.74 |
| SW (back S) | 617.58, -368.33 |
| Centre | 615.82, -355.30 |

- Porch front centres: S 625.54, -356.60 and N 619.93, -346.28.
- A street eye point in front of the porch gap, u 386, v -606.4: 628.88, -348.18. Look at heading ~242 (toward -u).

## Verify (hero/verify.json)

- Roof residual median abs **0.041 m**, p95 **0.145 m**, bias -0.04, 159 cells. Worst cells are DSM max-surface
  smear round the flues and chimney (0.3-0.6 m over the deck).
- `iou_lidar_tolerant` **0.6532** (IoU waiver passed). The 214 lidar-only cells are classified by
  `src/iou_cells.py`, which reproduces 0.6532 exactly. None is structure of this row:
  - 85 (ROW10): 10 Roselawn's roof and porch, N of this row's N eave, inside the 6 m AOI.
  - 108 (TREE): multi-return crowns: the big trees over the S end and SW corner (z 32-47), the front-lawn trees
    E of the porches.
  - 9 (CANOPY): smooth high crown (z 36-47) beyond the S eave.
  - 6 (OTHER): smooth crown edges at z 30-31, behind the SW corner (u 361.7-363.5, v -616) and 1.5-2.5 m in front
    of the S porch (u 380.5-381.6); 1-15 returns each, nothing between them and the walls.
  - 5 (LOW): shrubs and a low landing behind the back (u 363.7, v -610) and in front of the porches.
  - 1 (MMAPTS): Margaret Morrison Apartments' E edge.
- `cells_model_only_beyond_1m` = 0.
- Re-run `node scripts/hero.mjs verify roselawn_houses_28 --accept-iou "<same reason>"` after changing the massing;
  the reason is in `hero/verify.json` (`iou_waiver`).

**Not modelled:**
- Sparse returns at z 32.1-32.6 over the E skirt and the porch roofs (u 375.5-377.6, v -617..-595), about one per
  metre and only along this row. The skirt under them is returned densely at 30.5-31.9, so they are not a parapet:
  wires (service drops) or branches.
- A vent on the SW skirt (2 returns, z 32.27-32.29 at u 367, v -616.6) and a single return at 32.98 on the W skirt
  (u 366.8, v -597.0). Add them as small detail pipes if the facade pass wants them.
- A few returns at z 27.2-28.0 2.9-3.2 m behind the W wall (u 363.1-363.6, v -611/-610, and -594): shrubs or a
  small canopy over a back door. Not structure enough to model.

## For the facade pass

Evidence so far: Google 3D obliques (headings 270, 225, 90) and top-down, reference only. No Street View pano was
opened for this row yet; 10 Roselawn's NOTES cite a 2019 pano "12 Roselawn Terrace" (40.441909, -79.938110),
heading 300, that shows **this row's porches close up (lattice skirts between brick piers)**. Start there.

**E front (street, +u)**
- Mirror nothing: lay it out like **10 Roselawn's E front** (`blender/reference/mm_house_27591588/src/facades.py`),
  which faces the same way, shifted to this row's levels and porch centres (S -612.22, N -600.45):
  - doors at vc +/- 0.75, twin windows at vc +/- 3.90, upper singles at vc +/- 1.05;
  - the small front gable over the S porch (3D oblique heading 225), as on 10 / 11 Roselawn;
  - window rows: add **+2.4 m** to 11 Roselawn's (porch roof at the wall 28.48 against 26.07): upper about
    28.65-30.0 (keep the casings under the 30.30 front soffit), ground about 26.25-27.6.
- Porches: deck at FF ~25.0, posts at the porch edge u 379.05, steps down to the walk at 24.0-24.5. Lattice skirts
  between brick piers (2019 pano per 10 Roselawn's NOTES).
- The porch gap (v -607.15..-605.55) shows the two-storey wall at u 375.80.

**W back (-u)**
- The 3D mesh shows cream walls on both floors with rows of windows and back doors, and a small gable on the back
  skirt near the middle. Margaret Morrison Apartments is 7 m behind, so it is mostly seen at an angle.
- As 10 Roselawn's assumed W back, per pair: back doors at +/- 1.10 of the party walls, kitchen singles, twins.
- Back grade 24.0-24.5 (25.4 at the S end), so back doors need 1-2 steps down from FF 25.0.

**N end**
- Faces 10 Roselawn's S end across a 1.6 m gap (walk-through at 22.4-22.6, 2.5 m below FF: steps or a retaining
  edge at the front corner).
- `M_Breast_N` (u 367.35-369.85, back half) is brick; give it a corbel at the belt and stop it under the soffit, as
  at 10 / 11 Roselawn. `M_Chimney_N` stands over the front half of the wall with no breast under it.
- Windows ASSUMED: one or two upper singles, one ground single.

**S end**
- Faces the bank and big trees. Grade 26.1-26.8, about 1.5 m above FF, so the ground floor is partly sunk at this
  end: keep windows high or leave it blank. One small upper window, ASSUMED.

**Roof**
- White membrane deck, crowned, dark vents (top-down shows a few dark spots on the deck around mid-length).
- Chimneys `M_Chimney_N` and `M_Chimney_S` (brick, concrete caps), flues `M_Flue_1` / `M_Flue_2` (pots).
- Dark shingle skirt, dark fascia and a dark soffit, as on the other rows.

**Materials** (same names and values as 10 / 11 Roselawn so the runtime shares them): `MAT_BrickRed`,
`MAT_Stucco`, `MAT_RoofShingle`, `MAT_RoofMembrane`, `MAT_Soffit`. The facade pass adds `MAT_WindowFrameGreen`,
`MAT_Glass` and `MAT_Concrete`, 8 in all.

**Uncertainties**
- The S wall (-618.70 +/- 0.2): from 2 returns and symmetry.
- The first-floor level (~25.0) is inferred from the porch roof, not measured.
- The ground-floor material: brick at 10 / 11 Roselawn; the 3D mesh of the back reads cream. Check the 2019 pano.
- The outer party walls (-612.2 / -600.45) come from the porch centres; no flues were returned on them.
- The year: 1915 (task brief) against 1930s-40s (Quad3).

## Scripts (`src/`)

- `massing.py`: re-runnable. Rebuilds the massing collection, prints verify and saves.
- `an.py`: writes `_pts.npy` / `_uv.npy` and prints the 0.5 m height map.
- `prof.py`: cross / long roof profiles (`python src/prof.py u|v lo hi band0 band1 [step] [zmin]`).
- `prof2.py`: plane fits for the porches, deck halves and skirts.
- `walls.py`: wall-face returns per side.
- `dem.py`: the bare-earth DEM on grid G.
- `iou_cells.py`: lidar-only cell classifier.

## Facades (`src/facades.py`, 2026-12-09)

- Re-runnable. It re-execs `massing.py` (no verify or save), rebuilds every non-massing child collection, box-projects
  UVs (1 unit = 1 m), runs the lidar check and saves.
- It follows 10 Roselawn's post-review `facades.py` (the same +u street front) with 11 Roselawn's later fixes (sill tops
  1 cm over the reveals, 0.15 m porch beam, DEM-fitted back flights), and the same builders, materials and details.
- Skins sit `OFF` = 0.10 m proud of the massing walls, and glass sits at w = 0.015, so the massing stays the shadow and
  collider source. The N / S skins run up to the higher end of the sloping soffit (into the closed roof volume).

**Evidence** (reference only; nothing saved or traced):
- Street View pano "12 Roselawn Terrace" (40.4419085, -79.93811), 2019 imagery (labelled Jul 2007), = local
  (626.97, -343.26) = grid (386.68, -601.17). It is the only street pano here; the street dead-ends just S of it.
  - **Heading 245 (fov 90), 242 (35) and 236 (25):** the N porch square on.
    - Ground floor, S to N: twin, white panel, glazed door, the centre post, glazed door, white panel, twin. The wall
      round them is cream.
    - Three full posts (both ends and the centre) and short newels where the X rails stop either side of a wide
      4-riser flight. The flight is split by a pair of pipe rails at the centre post.
    - A cream diagonal lattice skirt runs between brick piers under the deck.
    - Upper floor, S to N: a narrow multi-light twin, then two twins close together in a light framed panel, then a
      twin. Over the framed panel the eave line steps up about 0.3 m, with sloped ends.
  - **Headings 245-290:** the porch flight lands on a level walk. A second flight (about 5 risers, pipe handrail on
    its N side) runs down the bank to the street.
  - **Headings 197-222:** the porch gap and the whole S porch are behind a big front tree. Only the N porch's S-end
    brick pier, lattice and posts show.
- Google 3D top-down: a small gable on the E skirt over the S porch, one on the W skirt, the white deck and four dark
  vents.
- **Lidar on the skirts** (residuals of the returns against the fitted skirt planes, `src/_uv.npy`) confirms all
  three roof features:
  - front gable +0.88 m at v -614..-612 (centre -613.0, half-width about 1.75);
  - the raised eave +0.2..+0.38 m over v -603..-599, from the fascia to just short of the deck edge (centre -600.9);
    the deck-edge returns themselves stay at 31.95 +/- 0.03;
  - back gable +1.28 m at v -610..-608 (centre -609.0, half-width about 1.3).
- No house numbers or lettering were legible, so there are no `SIGN_` panels.

**Levels**
- **FF 24.85** (+/- 0.1), replacing the massing's inferred 25.0. In the pano the deck to the porch-roof underside at
  the wall (28.28) is 1.69 door heights (3.46 m). The porch flight has 4 risers above the walk (DEM 24.05-24.1 at the
  N porch); the model gives 4 x 0.182.
- **S porch:** walk at 24.52, 2 risers of 0.165, then a walk sloping down to the street (24.27).
- **N porch:** walk at 24.12, then 6 risers of 0.165 down the bank to the street edge (u 385.2, grade 23.13), with a
  pipe handrail on the N side.
  - The 1 m DEM smears the bank, so the risers are spread evenly from the walk (u 381.55) to the curb. The treads are
    0.73 m and stand at least 0.07 m clear of the DEM.
  - The pano suggests a shorter flight (about 0.3 m treads) at the street edge. The DEM cannot place it.
- Windows: upper 28.65-30.00 (casing caps under the 30.32 front soffit); ground FF + 0.85..2.20; kitchen
  FF + 1.25..2.20.

**Collections and objects** (22 mesh objects)

| Collection | Objects | Contents |
|---|---|---|
| `_FACADE_E/W/N/S` | `F_<side>_skin` | Brick below FF. Ground floor brick or stucco to the belt (28.15), stucco above, green belt board. Glass, door leaves, sills, mullions. |
| `_PORCHES` | `F_Porches` | Concrete deck at FF and brick foundation: 0.45 m piers under the 3 posts and 2 newels per porch, dark recessed panels between. Cream (`MAT_Stucco`) posts, newels, beam and top rails. Porch flights (vc +/- 1.85), walks, the N bank flight, the S sloped walk, back pads and flights (2 / 2 / 4 / 4 risers from the DEM). |
| `_ROOFS` | `F_Roof_gable_caps` | Front gable over the S pair (centre -613.0, half-width 1.75, ridge 31.75, boarded face). Back gable (centre -609.0, half-width 1.30, ridge 31.85). The raised eave segment over the N pair (0.28 m over the skirt, top v -602.7..-599.1, base -603.1..-598.7, hipped ends, raised dark fascia). Concrete caps on both chimneys and both flues. |
| `_TRIM_DETAIL` (`cm_collide` = 0) | `F_*_detail`, `F_Porch_detail`, `F_Roof_detail` | Sashes (6-over-1 upper sash), board casings with head caps, 9-lite glazed doors, back lanterns. The white panels beside the front doors. Cream X-lattice rails and diagonal lattice skirts. Pipe handrails. Porch fascia and gutters. Main fascia following the sloped N / S fascias, gutters, downspouts. Gable verge boards and louvres. Flue pots. Four deck vents and the SW-skirt vent pipe (from the massing NOTES). |

**E front layout (grid v)**, porch centres vS = -612.22, vN = -600.45:
- **Doors:** 0.90 x 2.05 at vc +/- 1.00, either side of the centre post. There are no lanterns, because none was
  seen.
- **White panels:** 0.56 wide at vc +/- 2.25, FF + 0.80..2.15.
- **Ground twins:** 1.40 at vc +/- 3.90.
- **Upper floor, S pair (ASSUMED, hidden by the tree):**
  - twins at vS +/- 3.90;
  - a close pair of singles at -613.0 +/- 0.65 under the measured gable, on a green plant shelf (as at 10 Roselawn).
- **Upper floor, N pair:**
  - a narrow twin (1.25) at vN - 3.90;
  - two twins at vN +/- 0.90 in a cream framed panel (side boards, head board under the soffit, sill board);
  - a twin at vN + 3.90.
- **Ground floor material:** stucco from FF to the belt over v -615.12..-597.55 (both entrance bays, the inner porch
  ends and the gap), as at 11 Roselawn. Brick at the two outer porch ends and below FF.
- **Downspout:** one at the S edge of the porch gap.

**Assumed faces** (no imagery):
- **W back** (as 10 Roselawn's W back). Per pair, centred on the porch-centre party walls -612.2 and -600.45:
  - doors (0.85) at +/- 1.10, each with a concrete pad, steps and a lantern toward the party wall;
  - kitchen singles at +/- 2.45;
  - twins at +/- 4.35 on both floors;
  - upper singles at +/- 1.55.
  - The ground floor is stucco from FF along the whole wall, because the 3D mesh reads cream on both floors.
  - Downspouts at v -608.95 and -606.35.
- **N end:**
  - Upper singles at u 374.55 and 371.55, and a ground single at u 373.05. These are in the front half, because the
    measured breast `M_Breast_N` takes u 367.35-369.85.
  - The facade adds a brick corbel course at the belt and a top course under the soffit.
- **S end:** one small upper window (0.70) at the centre. There are no ground windows: the grade (25.7-26.5) is above
  FF there.

**Materials** (8, the pack's 8-mesh cap): `MAT_BrickRed`, `MAT_Stucco`, `MAT_RoofShingle`, `MAT_RoofMembrane`,
`MAT_Soffit`, `MAT_WindowFrameGreen`, `MAT_Glass`, `MAT_Concrete`. Names and values are the same as 10 / 11 Roselawn's.
- The porch posts, rails and lattice use `MAT_Stucco`, because they read cream in the 2019 pano. A separate white would
  make 9 materials.
- Window and door trim stays `MAT_WindowFrameGreen`: the frames read dark.

**Checks**
- `hero.mjs stats`: all ok.
  - 8,154 triangles.
  - 22 objects.
  - 8 materials; glass naming ok.
  - Shadow 130 / 3k.
  - Collider 4,984 / 16k.
- `hero.mjs verify --accept-iou <massing waiver + a facade note>`: ok. Every figure is unchanged from the massing or
  better:
  - roof median 0.041, p95 0.145, bias -0.041;
  - `iou_lidar_tolerant` 0.6677 (was 0.6532);
  - 205 lidar-only cells (was 214; the walks, bank flight and stoops cover 9);
  - 0 model-only cells;
  - model max z 33.27 (flue pots).

**Renders** (`renders/review/`, WORKBENCH). All were made under the render lock with `renders/review/views.py`:
- `sv245`, `sv242`, `sv236`, `sv272`, `sv212`: the pano views, at the pano spot, eye 1.6 m over the DEM. The N
  porch's posts, newels, rails, split flight, doors, panels, twins, lattice skirt, the framed upper pair and the
  raised eave match the pano.
- `front`, `se`, `w_back`, `ne`, `roof_e`.

**Open points for review**
- The S pair's upper floor and the whole S porch are hidden by the tree in the only pano. They are assumed to match
  the N porch's build-up and 10 Roselawn's S-pair windows.
- The trim colour: the posts, rails and lattice read cream in 2019; the window frames read dark, but backlit. The
  dark green is carried over from the other rows.
- The white panels beside the doors (boards? covered windows?) are modelled as flat cream boards.
- The ground-floor brick / cream boundary at the outer porch ends follows 11 Roselawn; the pano is too dark there.
- The N bank flight's tread length (see Levels).
- Site items left to landscape: the front lawn, shrubs, the big trees and the S bank.
