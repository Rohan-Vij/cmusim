# Bramer House (`bramer_house`, OSM way/27643509): massing notes for the facade pass

CMU building code **BR**, 1045 Morewood Ave (CMU master building list 2019; campus maps list it under
academic / administrative). It is a private-looking **1.5-storey fieldstone cottage** on a terrace above the
Morewood Pl drive, NE of the Greek Quad. It stands under a **closed tree canopy**, with crowns up to z 51 over a
33.65 ridge. Google 3D shows almost nothing through the trees. Two Street View panos show the house: Morewood Pl
at local (344, 104), Nov 2017 and Nov 2020, looking E at heading 75-95. All levels come from raw lidar points that
lie on roof planes, never from the DSM. The DSM over the roof is tree canopy.

The task note gave "~463 m2, ~19 m". Neither number fits a footprint. The plan measures about 205 m2 (main
block 126 + sunroom 52 + cross wing 26), and the ridge is 9.1 m above the W grade. 463 m2 is probably the gross
floor area (two floors plus a basement or attic).

**way/544174395** is the 98 m2 OSM outline E of the house, on the slope up to Devon Rd. It is **not** part of
Bramer House, and there is **no structure there**. Its 1141 points have a per-cell z spread median of 5.9 m, the
lowest returns sit 2-16 m above the DEM, and no cell is planar. The top-down and 270/300-heading obliques show
only tree crowns. Do not hide it on Bramer's behalf. Whether the procedural building there should go is a
question for the integrate step (`data/overrides.json`), outside this lane.

## Frame

`G` = world rotated -23.0 deg: u = x cos + y sin, v = -x sin + y cos. In world terms, x = u cos - v sin and
y = u sin + v cos. **u runs ESE** (across the house, toward the parking court). **v runs NNE** (along the main
ridge). The OSM outline and the lidar ridge (u 304.5 +- 0.3 over v 243-256) both sit on -23 deg.
Helpers are in `src/`:
- `frame.py`: sections, levels.
- `planes.py`: RANSAC roof planes.
- `lowmap.py`: lowest return per cell.
- `resid.py`: residual of pure-roof points against the main gable.
- `audit.py`: raw-point roof check and lidar-only cell classes. It writes `renders/review/audit.json`.

## Massing objects (`BRAMER_HOUSE_MASSING`, 10 objects, 116 tris)

| Object | Grid G | z | Evidence |
|---|---|---|---|
| `M_Main_Walls` | u 300.30..309.20, v 242.20..256.30 | base 23.80 -> 29.53 | Stone walls. The eaves overhang 0.3 m. OSM W wall u 300.3. |
| `M_Main_Roof` | eaves u 300.00 / 309.50, rakes v 242.05..256.50, ridge u 304.77 | eave 29.25, ridge 33.65 | W plane 43.9 deg (372 inliers), E plane 43.7 deg (298). The ridge points reach p95 33.64. N of v 256.5 there is only canopy. |
| `M_Sunroom` | u 300.05..309.30, v 236.65..242.25 | 27.21 / 27.40 / 27.22 at the S edge -> 28.06 / 28.25 / 28.07 at the gable | Very low two-plane roof with a crease at u 304.6, 2.7 deg to the sides, rising 8.7 deg to the N (143 + 165 inliers). |
| `M_Wing_Walls` | u 309.15..314.00, v 250.75..256.20 | base -> 29.85 | Cross wing on the ESE side. Its N wall is flush with the main N gable. |
| `M_Wing_Roof` | u 306.15..314.20, eaves v 250.45 / 256.50, ridge v 253.45 | eave 29.60, ridge 32.35 | S slope 44 deg (69 inliers). The N slope (42 deg) uses pure-roof points 31.51 -> 30.82 over v 254.4-255.1. |
| `M_DormerA_*` | u 306.80..309.35 (face at the E wall line), v 244.30..246.80, ridge v 245.55 | eave 30.60, ridge 31.75 | Gabled **wall dormer** on the E slope. Points sit 0.7-1.6 m over the slope. |
| `M_DormerB` | u 305.90..307.85, v 247.05..250.45 | 32.65 at the slope -> 32.08 at the face | Near-flat **shed dormer** between dormer A and the wing valley. Its face is about 1.3 m tall over the slope. |
| `M_Chimney_S` | u 303.75..305.45, v 242.20..243.35 | -> 34.95 | On the apex of the SSW gable, flush with the gable wall (Street View). 18 cap points, p50 34.89. |
| `M_Chimney_E` | u 310.80..312.10, v 252.75..254.45 | -> 34.85 | On the cross-wing ridge. 15 cap points, p50 34.81. |

World anchors (x, y):
- Main walls: SW (371.06, 105.61), SE (379.26, 102.13), NE (384.76, 115.11), NW (376.57, 118.59).
- Ridge: S end (375.12, 103.73), N end (380.76, 117.03).
- Sunroom S edge: (368.66, 100.60) to (377.18, 96.98).
- Wing E gable: (387.01, 108.13) to (389.14, 113.14).
- Chimney S (375.26, 104.48). Chimney E (385.78, 111.75).
- Dormer A face (380.56, 105.22). Dormer B face (380.57, 108.69).

Ground (DEM): 24.3-24.6 along the W wall, which faces the falling slope down to Morewood Pl (about 21-23).
24.8-25.0 in the parking court E of the house. The walls start at 23.80, below the lowest DEM point.

## Elevations, materials, openings (for the facade pass)

- **Walls:** dark brown / grey **random rubble fieldstone** with light mortar (Street View 2017/2020).
  `MAT_FieldstoneBrown` is (0.34, 0.29, 0.24), a new name. `MAT_Fieldstone` (alumni_house) is a lighter grey.
  The chimneys use the same stone. The S chimney has a small clay pot.
- **Roofs:** grey **slate** (`MAT_Slate`, shared name). The S gable rake has **green-painted bargeboards**, with a
  plain verge, no deep overhang. A vent pipe rises from the W slope at about v 250.
- **Sunroom:** stone, a flat-looking roof with a **green fascia** (`MAT_RoofMembraneDark` for the membrane). It
  has glazed openings: a window with a white frame shows on its W side.
- **W elevation** (seen from Morewood Pl): stone wall about 4.8 m to the eave. Ground-floor windows with light
  frames show between shrubs. The steep W slope has no dormers (pure-roof residual 0-0.3 m over v 242-256).
- **SSW gable:** stone gable wall rising to the chimney. Its lower part is hidden behind the sunroom.
- **E elevation** (parking court side, never seen at eye level): wall dormer A, shed dormer B, then the cross
  gable with its own gable end facing ESE. The **entrance is most likely on the court side**: the drive and parking
  are E/SE, and the W side drops to the street. Its position is unconfirmed, so put it in the E wall of the main
  block or the wing gable and say so.
- **N gable:** main gable end plus the wing's eave side, flush, at v 256.3. Never seen.
- **Floor levels (estimate):** ground floor at about 24.9 (court grade), upper floor at about 28.0 inside the
  roof (eave 29.25-29.6, knee wall), attic above. The dormers light the upper floor.

## Uncertainties

- **E court patch:** u 314.9-320, v 249.4-252.3, world about (390, 107). It is a small planar surface at
  z 28.3-29.3 (21 deg, falling NNE, 42 inliers), 4-5 m above the court, with no wall returns. Possible causes: a
  carport / pergola roof, an entry canopy off the wing gable, overhead service wires, or a low branch layer. It is
  not modelled and is counted in the IoU waiver. If the facade pass finds evidence for an entry canopy here, add
  it as detail.
- **Sunroom edges:** the outermost points at the E and W edges sit 0.5-0.6 m under the model. Possible causes:
  gutters, or a roof edge 0.2-0.3 m inside the modelled edge.
- **Wing / main junction:** around u 309.4-310, v 250.4-251.3 the points are 0.5-0.9 m over the model. Possibly
  a valley cricket or the S end of dormer B wrapping round.
- **N end:** the roof stops at v 256.5, and everything N of it is canopy. A low N porch cannot be excluded.
- **Not modelled:**
  - cars in the court (z 26.3-27.4)
  - clipped shrubs on the W slope (2.9-5 m)
  - the stone retaining walls along Morewood Pl
  - the trees

## Lidar check

`node scripts/hero.mjs verify bramer_house --accept-iou "<reason>"`:
- ok, gate passed.
- `iou_lidar_tolerant` 0.5017, waived. 293 lidar-only cells: 244 multi-return canopy, 21 single-return crown
  tops, 9 shrubs, 7 cars and branches, 9 the E court patch, 3 DSM-only / low.
- `cells_model_only_beyond_1m` 0.
- The DSM roof residual compares 1 cell (27.82 vs 27.96, on the sunroom).

`src/audit.py` checks the roof on raw points instead:
- 290 pure-roof cells (0.5 m, z spread < 0.3 m).
- Median |r| 0.083 m, p95 0.37 m, bias -0.027 m.
- 0 cells with the model over the points. 23 cells are crown tops floating over the roof.

## Sources

- CMU master building list 2019 (code BR, 1045 Morewood): https://www.cmu.edu/assets/pdfs/cmu-master-building-list-2019.pdf
- CMU campus map 2020: https://www.cmu.edu/assets/pdfs/2020-campus-map.pdf
- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024)
- Google Street View, Morewood Pl, Nov 2017 / Nov 2020 (viewed only)
- Google 3D obliques (viewed only)

## Facades (pass 2, `src/facades.py`)

Re-runnable: `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/bramer_house.blend --python
blender/reference/bramer_house/src/facades.py`. It re-execs `massing.py` (no verify / save), rebuilds every other child
collection of `BRAMER_HOUSE`, adds box UVs (1 unit = 1 m), runs the lidar check and saves. Comparison renders
(WORKBENCH, `--hide-ref`, one render-lock burst each): `sh blender/reference/bramer_house/src/render_facades.sh` ->
`renders/facades/`. `sv_h80_fov60`, `sv_h78_fov22`, `sv_h76_chimney` and `sv_h62_wwall` stand at the Morewood Pl pano
(local 344.4, 103.7, DEM 18.2, eye 19.8) with the pano's headings; `court_e`, `se`, `north` and `sw` are off-street
views of the assumed elevations.

**Evidence** (one Chrome session inside the render lock; viewed only, nothing saved or traced):
- Morewood Pl pano, Nov 2017 (`q5BIIgiuISc1Wa6UV7T58A`) and Nov 2020 (`IcHggbGP3iJJIofgB_QXdg`), headings 60-85,
  fov 22-60. The Nov 2017 one is the clearest.
  - SSW gable: dark brown / grey squared rubble with light mortar, plain (no window in its E half; the W half is
    behind a tree).
  - S chimney: the stack rises flush with the gable face, with a slight corbel and cap and one small clay pot.
  - Roof edges: wide dark green bargeboards on the rakes, grey slate, a hooded vent pipe on the W slope.
  - Sunroom: a low roof with a clear overhang, green fascia, a gutter and a downspout at the SW corner. Stone walls
    with a pale blue-grey framed multi-light window on the W face.
  - W wall: ground-floor windows with the same pale frames, glimpsed between shrubs (their positions are not readable).
- Other views:
  - 1065 Morewood Pl pano (Nov 2020) shows only conifers.
  - There is no Street View in the parking court.
  - Google top-down 3D confirms the slate roof, the two chimneys, the flat sunroom roof and the paved court E of the
    house.
- **Assumed** (never seen at eye level): every opening on the E, N and wing elevations, the window rhythm on the W wall,
  the sunroom S ribbon and E window, and the entrance. The entrance is a green door in the main E wall at v 248.95,
  between dormer A and the cross wing, facing the court, which is the only level approach. No sign was seen, so there
  is no `SIGN_*`.

**Massing changes made in this pass** (`massing.py`; lidar fit unchanged or better, see below):
- The gable prisms stop at the gable **wall** planes:
  - main roof: v 242.20 / 256.30 (was 242.05 / 256.50);
  - wing: u 314.00 (was 314.20);
  - dormer A: u 309.20 (was 309.35).

  The stone gables now run flush up to the verge, as Street View shows; before, the prism's gable triangle stood 0.15 m
  in front of the gable wall and of the S chimney. The overhangs out to the lidar rakes are now slate verge slabs in
  `BRAMER_HOUSE_ROOFS`.
- `M_Sunroom` is split in two:
  - `M_Sunroom_Roof`: a 0.22 m membrane slab out to the lidar roof edges;
  - `M_Sunroom_Walls`: set back 0.40 m on the W and E sides and 0.55 m on the S side (`SUN_WALL`: u 300.45..308.90,
    v 237.20..). That leaves about 0.28 m / 0.43 m of eave in front of the skin. The OSM S wall is at v 237.3.
- The wing's N eave is built at v 256.40 (`WING_V1`), just behind the N gable skin. At 256.50 the eave edge poked
  0.08 m through the main N gable as a slate sliver. The wing wall top is now eave + 0.15 (was + 0.25), so that it stays
  under the slope.
- Dormer B's structural face is now at u 307.75. The 0.12 m skin lands on the lidar face (307.87) and the eave stops at
  307.92. `audit.py` had flagged 2 cells with the model 1.5 m over the points: the main slope resumes at u 307.95, so a
  0.25 m eave was wrong. The wing's ESE bargeboard now ends at the lidar gable line (u 314.20), which fixed a third
  flagged cell.

**What was built** (all walls are a 0.12 m `MAT_FieldstoneBrown` skin with recessed openings; glass sits 0.015 m in
front of the massing face):

- **Levels:**
  - ground floor 24.95;
  - ground-floor casements 25.75-27.05;
  - sunroom casements 25.55-26.75;
  - dormer and gable windows 29.75-31.0;
  - flat eave soffit 29.25 (the roof prism underside).
- **Windows:** pale blue-grey casements (`MAT_WindowFramePaleBlue`, a new name) with a frame, leaf mullions and a
  transom at 70%, divided upper lights, and stone sills (`MAT_CastStone`).
- **W (`FACADE_W`):** 4 casements at v 244.40 (1.0 m), 247.90 (1.7 m), 251.60 (1.7 m) and 254.90 (1.0 m). The
  sunroom W face has a 3-leaf 2.4 m window at v 239.40 (Street View).
- **S (`FACADE_S`):**
  - The gable is plain stone from the sunroom slab up to the verge. In the chimney width (u 303.71-305.49) the gable
    skin stops at 31.40 and the stack skin carries on flush.
  - Sunroom S face: three 2-leaf 1.8 m casements at u 302.20, 304.70 and 307.20.
- **E (`FACADE_E`):**
  - main wall: casements at v 243.30 (0.9 m) and 245.55 (1.2 m), and the entrance (1.0 x 2.1 m, three small lights,
    pale frame, stone step) at v 248.95;
  - wall dormer A: a stone gable face to its ridge with a 0.9 m casement and skin returns on its cheeks;
  - shed dormer B: a stone face with a 3-leaf ribbon (v 247.55-249.95, 31.0-31.8);
  - cross wing: a casement on its S wall (u 311.70), two below and one in the gable on its ESE end;
  - sunroom E face: a 1.4 m casement.
- **N (`FACADE_N`):** one plane over the main gable and the wing's eave side. It has ground-floor casements at
  u 302.40, 306.90 and 311.70 and a 1.4 m pair under the apex (29.8-31.0).
- **Roofs (`ROOFS`):**
  - slate verge slabs (0.10 m thick) on both main gables, the wing gable and dormer A;
  - dormer B's slate eave;
  - the chimney stack skins: the S stack is flush with the gable, the E stack is 0.04 m proud of the massing.
- **Detail (`TRIM_DETAIL`, `cm_collide = 0`):**
  - green (`MAT_CorniceGreen`) 0.30 x 0.05 bargeboards on every verge;
  - green eave fascias with box gutters on the main W / E eaves (the E one ends at the wing) and the wing S / N eaves;
  - green fascias on the sunroom slab's W, S and E edges, and a gutter on its low S edge;
  - 7 downspouts: main W N / S ends, main E S end, wing S / N at the ESE end, and sunroom SW (seen) / SE;
  - chimney corbel courses with cast-stone caps, and a clay pot (`MAT_TerraCotta`) on the S stack, top at 35.15;
  - a hooded vent pipe on the W slope (u 302.2, v 250).
- **Budget:** 3614 triangles (massing 136, facades 410, roofs 126, detail 2942) and 8 materials. Shadow proxy 132,
  collider 2075 (`hero.mjs stats` ok).

**Lidar check after the facades:**
- `hero.mjs verify --accept-iou`: ok.
  - `iou_lidar_tolerant` 0.5119 (was 0.5017), waived.
  - `cells_lidar_only_beyond_1m` 287 (was 293); `cells_model_only_beyond_1m` 0.
  - DSM roof residual 0.139 on 1 cell (unchanged).
  - `iou_osm` 0.8546 (was 0.8733): the stone skins, gutters and verges reach past the OSM outline.
- `audit.py` (raw points): 294 pure-roof cells, median |r| 0.084, p95 0.377, bias -0.031, **0 cells with the model over
  the points**. Lidar-only: 240 canopy, 45 single-return crown tops / shrubs / cars / court patch, 2 DSM-only.

**Open points for the review:**
- The entrance position and every E / N / wing opening are assumed.
- The S gable's W half is unseen; it is modelled plain.
- The pale frame colour comes from two small glimpses.
- The dormer B face may really be shingle or board rather than stone.
- The flat soffit under the main eaves takes the prism's slate material.
- The court patch is still not modelled; it could be a carport or canopy.
