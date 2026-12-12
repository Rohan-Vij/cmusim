# Pittsburgh Golf Club: massing notes (pass 1)

5280 Northumberland St, Squirrel Hill North, on the edge of Schenley Park (the Schenley Park golf course lies south of
the drive court). Club organised August 1896. Today it is a social, racquet-sports and swimming club with no course of
its own ([WPGA founding-club series](https://www.wpga.org/wpga-founding-club-series-pittsburgh-golf-club);
[Pitt archive record](https://digital.library.pitt.edu/islandora/object/pitt:00a376990m)). I found no architect or
construction date for either building. **Not CMU: `cmu:false`.**

## Scope: two OSM ways, one model

| OSM | tag | what it is |
|---|---|---|
| way/544173624 (primary, `--osm`) | building=commercial, name=Pittsburgh Golf Club | WEST BUILDING: racquet/sports hall plus the brick wing labelled "Cortile" in Google Maps |
| way/544173665 | building=yes, name=Pittsburgh Golf Club | EAST BUILDING: the clubhouse (portico, "Management Office" pin) |

The two buildings stand apart. A service drive and ramp run down between them, so they are not physically joined. They
are still one club complex, so both are modelled here. **The manifest carries the model on way/544173624 and hides the clubhouse way:**
`node scripts/hero.mjs manifest pittsburgh_golf_club --osm way/544173624 --hide way/544173665 --name "Pittsburgh Golf Club"` (plus `"cmu": false`)

`ref.json` is the **merged** reference written by `src/export_ref.py`, because the stock exporter takes only one id.
Its footprint has 2 rings (3529 m²) and the east way is removed from the neighbours. Re-run it from `pipeline/` if
`ref.json` is ever regenerated: `uv run python ../blender/reference/pittsburgh_golf_club/src/export_ref.py --pad 25`.
A plain `hero.mjs ref` would silently drop the clubhouse from verify.

## Frames

All numbers come from the 2024 USGS 3DEP lidar. They were read with `src/fit.py` (robust roof-plane fits),
`src/grid.py` (ASCII max-surface maps) and `src/sec.py` (sections).

- West building: TH_W = -13.3°. u = x cos TH + y sin TH (≈ east), v = -x sin TH + y cos TH (≈ north).
- Clubhouse: TH_E = -14.9°, same formulas.
- `massing.py` builds every part as a convex prism. Its top is the lower envelope of one or more planes, so a gable is two
  planes. It also writes `src/_plan.json` (world-xy rings), which `src/lidar_only.py` uses.

## WEST BUILDING (way/544173624)

Ground: 46.7 at the south gable (golf-course side), 44 on the north side (tennis courts / parking). Hall floor is about 46.5.

| object | plan (u, v) | roof |
|---|---|---|
| `M_HallWest`, `M_HallValley`, `M_HallEast` | u 592.2..630.0, v -423.4..-385.6 (37.8 × 37.8 m) | Light-grey standing-seam **double gable**, ridges N-S. Slope 0.483 (25.8°). West ridge u 601.37, east ridge u 617.69, both z 57.74. Flat valley gutter u 608.6..610.4 at 54.3. West eave 53.3 at u 592.2. The long east slope reaches 51.8 at u 630. Gable walls face S (golf course, big brick gable with small high windows) and N. |
| `M_SWAnnex` | u 585.3..592.4, v -422.3..-407.7 | Low shed, 48.85 → 49.9 rising toward the hall. A raised pool terrace continues west at 48.6 (site, not modelled). |
| `M_NorthBlockA` | u 613.2..626.5, v -385.8..-371.5 | Flat 52.72, 2 storeys, red brick, **teal skylight boxes** on the roof (lidar bumps to 54.2 near u 620 v -376.5). |
| `M_NorthBlockB` | u 626.5..642.6, v -386.2..-371.5, NE corner cut on the diagonal | Flat 49.75, one tall storey over the lower north grade. Rooftop units. |
| `M_NorthBlockC` | u 605.0..613.3, v -385.7..-372.0 | Flat 55.5. **Uncertain:** it sits half under the big tree north of the hall and OSM omits it. Google 3D shows a dark flat roof with one rooftop unit. The lower lidar returns through the canopy are 54.5-56. The west end is unknown, so I stopped at the tree. |
| `M_WingWest` | u 629.8..653.0, v -399.3..-386.0 | **Dark grey shingle** gable, ridge along u at v -391.2, z 53.2. South eave 49.1, north eave 50.6. Red brick walls. Red fabric awning at the hall/wing corner on the drive court. |
| `M_WingEast` | u 653.0..668.8, v -399.3..-388.4 | Same roof, lower. Ridge v -393.55, z 51.96. Eaves 49.1 (S) and 49.4 (N). Its east end faces the clubhouse across the ramp. |
| `M_WingPorch` | u 629.8..668.6, v -401.6..-399.2 | Flat porch roof 49.3 along the wing's south (drive-court) front. |
| `M_WingNotch` | u 629.8..634.8, v -404.9..-401.5 | Flat 49.6, the entrance bay in the hall/wing corner (OSM notch). |
| `M_LowNE` | u 642.5..656, v -386.6..-380.4, stepped NE | Low shed, 50.5 falling to ~47 to the NE. |
| `M_WingChimney` | u 632.7..634.1, v -393.6..-391.6 | Brick chimney, top 58.4. |

Floor heights are estimates. The hall is one double-height volume (eaves ~6.5-7 m above floor). The wing is 1-2
storeys with the south side about 3 m eave-high above the drive court. The north blocks have 2 storeys over the falling
north grade.

## CLUBHOUSE (way/544173665)

Ground falls steeply south to north: 53.0 in front of the portico (drive court / parking), ~49 under the middle, 44.5
along the north face on Northumberland St. So the south front reads as 2 storeys under the eaves and the north block as
3 storeys plus a lower level.

| object | plan (u, v) | roof |
|---|---|---|
| `M_CH_Main` | u 682.5..708.2, v -407.2..-396.6 | **Dark grey slate/shingle** gable, ridge along u at v -401.13, z 63.09. Slopes 0.538 (S) and 0.547 (N). South eave ~59.9 at v -407, north side ~60.6 where it meets the north block. Gable ends at u 682.5 / 708.2, each carrying a chimney. Google 3D reads it as a hip on the ends; the lidar ridge stays flat at 62.65-63.0 right to the chimneys. |
| `M_CH_MainW`, `M_CH_MainE` | u 675.9..682.6 and 708.1..711.9 | Low flat roofs at 59.6 / 59.5 at the gable ends. |
| `M_CH_Portico` | u 689.4..700.6, v -414.2..-403.0 | **Pedimented portico** on the south front, a cross gable with ridge along v at u 695.48, z 62.2, eaves ~59.5-59.9. It has four big white columns (the club's "large, white pillars"), a white pediment and a white entablature. **Main entrance** at the drive court, grade ~53.0. |
| `M_CH_NorthA`, `M_CH_NorthB` | u 671.0..707.5, v -396.6..-386.2 (+ u 671..676 to v -400.6) | Flat 56.38. **3-storey north block in dark green painted siding with white trim**: white window bands, a green band course and a white roof balustrade/railing. It faces Northumberland St. Rooftop units scattered on the west half (lidar to 58). |
| `M_CH_Step` | u 707.4..714.2, v -396.7..-391.0 | Flat 56.33, the step in the NE corner. |
| `M_CH_Pent1`, `M_CH_Pent2` | u 693..697.2 / 699.2..707.6, v ~-395.5..-391.2 | Rooftop penthouses at 58.48 / 59.42 on the north block. |
| `M_CH_PorchW` | u 677.8..689.5, v -411.5..-406.2 | One-storey flat porch west of the portico, 55.5-56.8, **white-framed glazing** (enclosed sun porch). |
| `M_CH_LowE_S`, `M_CH_LowE_N` | u 700.5..723.8, v -411.6..-407.1, and u 711.8..723.8, v -407.2..-396.0 | Flat 56.58, the east glazed porch / dining wing (white-trimmed glass). Rooftop unit at u 717-721 v -403..-399.5 (to 58.2, not modelled). Big trees east of it. |
| `M_CH_SouthPorch` | u 705.2..710.8, v -419.5..-411.5 | Flat 56.0, a canopy running south from the SE corner toward the parking. |
| `M_CH_WStep` | u 671.3..675.6, v -403.1..-400.5 | Flat 51.8, a low bay at the west end. |
| `M_CH_Chimney1..3`, `M_CH_EastStack` | ends of the main ridge, plus a wide stack on the north slope at u 693..697 v -398.1..-396.4 | Tops 64.28 / 64.27 / 64.43, east stack 61.9. |

## Materials (massing placeholders; the facade pass should refine them)

- West building walls: red-brown brick (`MAT_Brick`). Hall roof: light grey standing-seam metal (`MAT_RoofMetal`). Wing roof: dark grey
  shingle (`MAT_RoofShingleGrey`). Flat roofs: dark membrane.
- Clubhouse: dark green painted siding (`MAT_SidingGreen`) with white trim (`MAT_TrimWhite` for the facade pass). The portico columns,
  pediment, cornices, window frames and balustrades are white. Roofs are dark grey slate/shingle. The porches have white-framed glazing.
- Chimneys: brick.

## Lidar check (`node scripts/hero.mjs verify pittsburgh_golf_club --accept-iou "..."`)

- `iou_lidar_tolerant` 0.9019 (gate waived), `roof_residual_median_abs` 0.12, `roof_residual_p95_abs` 0.747,
  `cells_model_only_beyond_1m` 0, roof bias -0.10.
- Waiver: 363 of the 445 lidar-only cells are rough tree canopy (p90-p10 > 0.6 m). The trees are the big ones over the hall's
  north side, SW of the hall, E and SW of the clubhouse. The other 82 are site elements within 6 m of the outlines: the raised pool
  terrace W of the hall (48.6), a drive deck / ramp N of the clubhouse rising 48.7 → 51 toward Northumberland St, a small
  porch roof N of the clubhouse (48.2), steps S of the clubhouse (53.8-54) and the neighbouring shed way/544173711. With the tree
  cells excluded, the tolerant IoU is about 0.98. `src/lidar_only.py` reproduces and classifies the cells.
- Remaining roof residuals are rooftop clutter: skylights on block A, units on the clubhouse north block and east wing.

## Uncertainties / for the facade pass

- Block C (north of the hall) height and west extent: see above.
- Whether the main clubhouse roof is hipped at the ends. The lidar says gable with end chimneys. Check Street View from
  Northumberland St.
- The north side of the clubhouse has lower-level entrances and a drive deck. Those belong to landscaping, not this model.
- The "Cortile" label sits on the wing. The hall is probably the indoor racquet courts (the club today hosts racquet sports).
  No published drawings were found.

## Sources

- USGS 3DEP 2024 lidar via `ref.json` (merged footprint); OSM way/544173624 and way/544173665.
- WPGA founding-club series: https://www.wpga.org/wpga-founding-club-series-pittsburgh-golf-club
- University of Pittsburgh digital library record: https://digital.library.pitt.edu/islandora/object/pitt:00a376990m
- Google Maps 3D obliques (8 headings + top-down), 2026-12-12: reference only, nothing saved or traced.

# Facades (pass 2)

Script: `src/facades.py` (re-runnable; it re-executes `massing.py` first, then edits the massing and rebuilds every
facade collection). Run headless:
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/pittsburgh_golf_club.blend --python blender/reference/pittsburgh_golf_club/src/facades.py`

Imagery used (reference only, nothing saved or traced): Google Street View, Jul 2017, from the drive court in front of
the portico (headings 15 / 70 / 320) and from the service drive between the two buildings (headings 190 / 250 / 320);
Google Maps 3D obliques (2026) from the S, N, E, W and SW.

## Massing edits made by the facade pass

- `M_CH_Portico` is now split into two parts. `M_CH_PorticoRoof` is the pediment and entablature block: the same roof
  planes, with its underside at 58.50 (column tops). `M_CH_PorticoPorch` is the glazed porch front behind the columns,
  v -411.6..-407.2, flat roof at 56.58 like the porches on either side. The lidar roof is unchanged.
- `M_WingNotch` is removed. Street View and Google 3D show it is the red fabric awning over the corner entrance, so
  it is rebuilt as an open awning on two posts (`F_Awning`, roof 49.05 → 49.6).
- `M_Bridge` is new: a green-sided enclosed bridge over the service drive. It runs from the wing's SE corner
  (W frame u 668.3) to the clubhouse north block's north wall (W frame v -405.6, E frame u ~683). The roof is flat at
  49.20 and the underside at 46.60, with a brick pier under the wing end. Street View (Jul 2017, heading 250) shows it
  clearly, and lidar 2024 has its roof as a strip at 49.0-49.4. The massing pass had counted those cells as "site". The
  bridge raises `iou_lidar_tolerant` from 0.902 to 0.914.

## What is modelled

- **Skins.** Every exposed massing wall gets a slab T = 0.18 m proud of the massing face. It is tiled around the
  openings and around whatever other volume covers that wall, found by BVH ray casts, so every opening has a real
  0.18 m reveal. The skins follow the roof line (gables, sloped porch roofs) and close their convex corners.
- **Clubhouse colours** (Street View): green painted siding with white trim. The north block's top storey is white
  above 53.30. The porch fascias are white above the window heads. The main block has a white frieze under its
  cornice. The entablature is white and the pediment tympanum green. The vestibule has a dark awning band.
- **Windows.** 198 in all: white 6-over-6 double-hung sashes with muntins, a meeting rail, white sills and white
  casings on the siding. Porch glazing is tall lights with transoms. The east dining-wing bays and the vestibule are
  multi-pane (4 x 3). The hall clerestories are three-light strips under the eaves. The 6/6 windows in the red brick
  have concrete sills and no lintels (Street View shows none on the wing gable).
- **North block on Northumberland St** (Street View heading 190). From the bottom: a lower level with small windows
  and a door, a floor of 6/6 windows, a screened sleeping porch (8 bays with dark screens, a green rail and green
  awnings), and a white top storey of paired 6/6 windows. A white railing runs round the roof.
- **Portico.** Four columns at u 690.0 / 693.33 / 696.67 / 700.0, v -413.40 (16-sided shafts on square plinths,
  with base, capital and abacus). There is a horizontal cornice at 59.14-59.40, white raking cornices, and a
  half-round fanlight with radial bars in the green tympanum. The stone porch floor is one low step (53.05) above the
  drive court.
- **Balustrades.** Turned-baluster balustrades (posts every 2.4 m, balusters every 0.3 m) run along the porch roofs
  across the whole south front and along the east porch's east edge. The north block roof has a white railing.
- **Eaves, rakes and copings.** These are generated along every exposed roof edge: grey metal fascia on the hall,
  white boards on the wing and the clubhouse, a big white cornice (0.42 x 0.45 m) on the clubhouse main roof, and
  concrete copings on the north blocks and the annex. The WingPorch, WStep and NorthBlockB edges are flush, because
  their walls sit on the lidar edge.
- **Roofs.** Ridge caps; standing-seam ribs every 2 m on the hall; chimney caps with flue pots; three teal skylights on
  north block A; rooftop units where the lidar shows bumps (blocks B and C, the clubhouse north block west half, the
  east dining wing); white louvers in the hall gable peaks.
- **Wing east gable on the service drive** (Street View heading 250). Three white sectional garage doors with a row of
  lites, and two 6/6 windows above them.

## Entrances

Coordinates are world x, y (local frame); sill and grade are in local z (NAVD88 - 272).

| name | face | world x, y | sill | grade 2 m out | what |
|---|---|---|---|---|---|
| clubhouse_main_portico | PorticoPorch S | 565.75, -576.64 | 53.07 | 53.03 | **Main entrance** on the drive court: white French double doors with a transom, under the portico. The stone porch floor (53.05) is one low step up. |
| clubhouse_SE_vestibule | SouthPorch S | 576.28, -587.62 | 52.95 | 52.87 | Glazed vestibule facing the parking (dark rounded awning). French double door, concrete pad. |
| clubhouse_west_porch | PorchW S | 550.07, -572.37 | 53.05 | 51.03 | Side door of the west sun porch. A landing at 53.05, then a straight stair of 10 risers x 0.179 m runs west along the porch front to grade 51.26 at 545.35, -571.96. It has a white balustrade (cm_collide 0). EST: Street View shows a white balustraded stair or ramp here. |
| clubhouse_north_lower_level | NorthB N | 555.17, -547.17 | 44.71 | 44.39 | Lower-level door on the Northumberland St side, near the bridge (EST position). |
| clubhouse_west_service | WStep W | 545.24, -560.86 | 48.96 | 48.73 | Service door on the drive side of the low west bay (EST). |
| west_bldg_main_awning | HallEast E | 520.51, -537.41 | 47.11 | 46.82 | **West building entrance** in the hall/wing corner under the red awning. Glazed double door and a concrete pad under the awning. |
| garage_1..3 | WingEast E | 559.67, -540.40 / 560.43, -537.19 / 561.19, -533.98 | 43.75-43.78 | 43.71-43.77 | Three garage doors at drive grade on the service drive (Street View). No pad. |
| annex_pool_1..3 | SWAnnex W | 472.90, -542.95 / 473.96, -538.48 / 475.01, -534.00 | 45.89-45.93 | 45.86-45.89 | Glazed doors onto the pool deck (EST: Google 3D shows the pool-house front; no Street View). |
| annex_N | SWAnnex N | 479.26, -532.04 | 45.92 | 45.89 | Pool-house side door (EST). |
| hall_W_pool_deck | HallWest W | 484.35, -524.49 | 45.93 | 45.91 | Double door from the hall onto the pool deck (EST). |
| north_block_B_service | NorthBlockB NE | 535.59, -512.07 | 43.63 | 43.50 | Service door by the tennis-court parking (EST). |

Every door except the garages sits on a concrete pad flush with the sill. The step from the pad edge to grade is
0.04-0.32 m (≤ 0.35 m). Recesses are walkable up to the closed leaf.

## Landscape hand-off

- The drive court in front of the portico (asphalt, ~52.9-53.1). Clipped hedges flank the portico. Two green cast-iron
  lamp posts with lanterns stand at about E frame u 683 and 707, v -416 (Street View).
- The flagpole east of the clubhouse on the lawn edge, at about E frame u 735, v -430 (Street View heading 70).
- The parking south-east of the vestibule, and the fairway lawn and hedge line to the south.
- The service drive and ramp between the two buildings, falling from the drive court to Northumberland St (43.7 at
  the garages). The stone steps under the bridge (W frame u ~668-672, v ~-398..-404). A white picket gate and the
  small parking bay on the north side of the clubhouse (Street View heading 190).
- The pool, pool deck and white tent canopy west of the hall (Google 3D; the tent is the "raised pool terrace" at 48.6
  in the massing notes). The tennis courts and parking north of the north blocks.
- The white lattice stair porch beside the wing's NE corner (`M_LowNE` is the volume; its stair is site work).

- **South front grade (export pass, from the review).** The bare-earth DEM drops to 50.7-51.3 along the whole clubhouse
  south front (E frame v -409..-413, u 676-724), about 2 m under the 52.9 drive court; the DSM shows the real beds at
  ~52.5. It is an artefact of how the ground is filled in next to the walls. Grade those beds to about 52.8 to meet the
  drive court. The model now shows a concrete foundation band below 52.95 and a solid portico plinth, so either grade reads.
  The west-porch stair (12 risers from 51.06) is built for the DEM grade; if the beds are raised, it will be partly buried,
  which is harmless.

## Uncertain (EST)

- The main roof ends: kept as gables with end chimneys, as the lidar says. Google 3D reads hipped at the ends, but
  Street View from the drive court shows the chimneys on the ends and a flat ridge, which agrees with the lidar.
- Block C (north of the hall, under the big tree): the 3-row windows are EST.
- The hall's west wall, the pool-house doors and the north-block-B service door are EST (no Street View; Google 3D only).
- The wing's south front (`M_WingPorch`) is modelled as an enclosed brick wall with 6/6 windows and basement windows
  where the drive falls east. It may be an open covered walk.
- The portico's column height and entablature depth were scaled from the Street View proportions (plinth top 53.37,
  shaft 53.55 → 58.08, capital to 58.36, abacus to 58.50).

## Lidar check after the facade pass

`node scripts/hero.mjs verify pittsburgh_golf_club --accept-iou "..."` (same waiver reason as pass 1):
`iou_lidar_tolerant` 0.9143 (was 0.9019), `iou_lidar` 0.8478, `iou_osm` 0.8631, `roof_residual_median_abs` 0.139,
`roof_residual_p95_abs` 0.75, bias -0.096, `cells_lidar_only_beyond_1m` 390 (was 445), `cells_model_only_beyond_1m` 5
(was 0), ok. The 5 model-only cells:

- (548, -573) and (548, -572): the west-porch landing and stair with its balustrade, more than 2 m above the DEM.
  The lidar keeps only returns more than 1.5 m above ground, so a stair does not show.
- (535, -511), (548, -563) and (555, -544): the 0.18 m skin plus fascia on walls whose massing already sat on the lidar
  edge (north block B's NE corner, the WStep south wall, the wing porch's south wall). Each cell centre lies 0.1-0.3 m
  beyond the massing.

## Budget

`node scripts/hero.mjs stats pittsburgh_golf_club`: ok. 28,107 triangles, 66 objects, 11 materials (MAT_AwningRed,
MAT_Brick, MAT_Concrete, MAT_Glass, MAT_MetalPanel, MAT_RoofMembraneDark, MAT_RoofMetal, MAT_RoofShingleGrey,
MAT_SidingGreen, MAT_SkylightGlassTeal, MAT_TrimWhite). The shadow proxy is 420 triangles and the collider 12,219.

Renders (EEVEE, eye 1.6 m above REF_terrain, matched to the Street View panos): `renders/facades/portico.png`,
`north.png`, `gable.png`, `westporch.png`, `vestibule.png`, `drivecourt.png`, plus `aerial.png` and `aerialN.png`.
