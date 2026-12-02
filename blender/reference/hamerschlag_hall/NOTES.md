# Hamerschlag Hall (`hamerschlag_hall`, OSM way/27551077): massing notes for the facade pass

Built as **Machinery Hall** (boiler house and machine shops of the Carnegie Technical Schools), Palmer &
Hornbostel (Henry Hornbostel), 1906-1914 per the Pennsylvania historical marker. The other sources date it 1912.
It was renamed for Arthur Hamerschlag, the first director and president. Today it houses Electrical and Computer
Engineering. It is a Beaux-Arts block of buff brick with cream terra-cotta trim at the head of the Mall, sitting on
the lip of Junction Hollow. Its signature is the tower on the hollow side: a square stage, an octagonal attic and a
round colonnaded drum (a "tempietto") that hides the old boiler-plant chimney. The tower can be seen from the whole
Mall and from Schenley Park. There is **no true dome**: the lidar shows a flat crown at 46.5 and the chimney ring
at 48.9. The domed look comes from the stepped round drum and its cornice. Do not invent a hemispherical dome.

Sources: Pennsylvania historical marker text (hmdb.org/m.asp?m=238750), SAH Archipedia PA-01-AL43 (CMU campus),
CMU campus map page (cmu.edu/enrollment/admission/map/hamerschlag.html) and CMU digital collections construction
photos (Sept 1912). Google Maps 3D obliques at 8 headings plus a top-down view were used as reference only (2026-12).

## Frame

Plan numbers are in the campus grid G (as in `src/massing.py`). u runs along TH = -15.5 deg (ESE, parallel to the
east wing and the Mall) and v runs 90 deg further (NNE).
`x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`. Z is NAVD88 - 272 m. All massing is at the identity transform.

| point | G (u, v) | world (x, y) |
|---|---|---|
| north wing NW / NE | (-49.0 / -31.7, -272.5) | (-120.04, -249.49) / (-103.37, -254.12) |
| south wing SW / SE | (-49.0 / -31.7, -348.4) | (-140.32, -322.63) / (-123.65, -327.26) |
| tower base NW / SE | (-50.6, -299.95) / (-29.85, -320.4) | (-128.92, -275.52) / (-114.39, -300.77) |
| tower / drum centre | (-40.2, -310.2) | (-121.64, -288.18) |
| east wing NE / SE (Mall gable) | (13.3, -299.4 / -320.9) | (-67.19, -292.07) / (-72.94, -312.78) |
| south band SW / SE | (-31.7 / 13.3, -329.8) | (-118.68, -309.33) / (-75.32, -321.36) |

**The OSM outline is wrong here.** It puts the hollow-side wings about 6 m too far east (u -43..-32 instead of
-49..-31.7). It also draws the east wing 38 m deep (v -290.5..-328) where the building is 21.5 m (v -299.4..-320.9)
plus the 9 m arcade band. The extra OSM area north of the wing is the Mall-level roof/plaza at grade, which the
lidar's bare earth treats as ground. The massing follows the lidar. Expect `iou_osm` around 0.68. This is not a
modelling error.

## Objects (collection `HAMERSCHLAG_HALL_MASSING`, 17 objects, 592 tris)

| object | what | z |
|---|---|---|
| `M_WingN` | north hollow-side pavilion, hipped (ridge v -281.15..-291.3 at u -40.35) | grade (~-0.25) -> eave 22.6, ridge 26.4 |
| `M_WingS` | south hollow-side pavilion, hipped (ridge v -330.3..-339.75; north hip is shallower, 0.38) | grade -> 22.6 / 26.4 |
| `M_WingNFlat`, `M_WingSFlat` | flat gutter decks between the hips and the tower, u -46..-35 | 24.5 |
| `M_PlinthN` | 1.3 m deep base storey projecting from the north face (toward Scott Hall's service court) | grade -> 8.6 |
| `M_PorchS` | entrance porch / canopy on the south face at the lower (Porter Hall) level, u -43.5..-37.5 | grade -> 10.0 |
| `M_TowerBase` | square tower stage, 20.75 x 20.45 m, 2.8 m 45-degree corner chamfers | grade -> roof 30.9 |
| `M_TowerParapet` | 0.55 m parapet ring on the base | 30.85 -> 31.85 |
| `M_TowerTier` | octagonal attic, apothem 7.8, flats facing the grid axes | 30.85 -> 34.4 |
| `M_DrumPlinth` | round stylobate of the colonnade, r 5.3 | 34.4 -> 36.3 |
| `M_Drum` | colonnade drum, r 4.6 (outer face of the columns) | 36.3 -> 45.0 |
| `M_DrumCornice` | entablature / crown, r 5.25 | 45.0 -> 46.5 |
| `M_Stack` | chimney crown, r 2.9, open flue at the top | 46.5 -> 48.9 |
| `M_EastWing` | long wing toward the Mall: gable end on the Mall, hipped into the tower (hip apex u -21.46) | ~8.2 -> eave 27.05, ridge 31.6 (v -310.15) |
| `M_SouthBand` | one-storey arcade band along the south side of the east wing; its roof is a terrace | ~6.5 -> 15.72 |
| `M_EntryN` | 1.6 m deep bay on the Mall side of the north wing next to the tower, u -31.7..-30.1, v -299.95..-290.8 | 13.5 -> 20.2 |
| `M_Skylight` | skylight / stair head on the Mall-level roof north of the east wing | 14.0 -> 17.1 |

Grade: the hollow-side ground is about 0.5-3.5 (DEM). The Mall north of the east wing is 15.3, the lower court
south of the band is 8-10, and grade rises to 14-15 at the east end of the band (u > 10). The wings therefore show
six storeys to the hollow and about three above the Mall.

## Elevations and materials (from the 3D imagery; refine with Street View in the facade pass)

- **Materials.** Buff / tan brick (`MAT_BuffBrick`) with cream terra-cotta or cast-stone trim (`MAT_TerraCotta`):
  cornices, window surrounds, the tower stages and the drum. The pitched roofs are light grey standing-seam metal
  (`MAT_MetalRoof`). The chimney crown is soot-dark (`MAT_StackDark`). Windows are dark multi-pane steel/wood sash
  (use `*Glass*` material names).
- **Hollow-side wings (west faces at u -49.0, and the north and south ends).** Tall regular bays. The top storey has
  **round-arched windows** under a projecting cornice at the eave (22.6). The lower storeys have tall rectangular
  windows. The pavilions read as two hipped blocks either side of the tower. The north face has a projecting base
  storey (`M_PlinthN`, top 8.6), so treat it as a rusticated base with a ledge. Roberts Engineering Hall
  (1990s) wraps the foot of the hollow side at grade to ~13. Between Roberts and the wings is a glazed light well
  (no lidar returns at u -54..-50), so the wings' lower west walls are partly hidden.
- **Tower base.** About 9 m of it shows above the wing roofs. Each face has one **large round-arched window**
  (the zoomed oblique shows it on the east face above the east wing roof). There are corner pilasters on the
  chamfers, a roundel/cartouche over the arch, and a cornice at 30.9 with the parapet to 31.85. The lidar sees
  small corner features to 32.7-33.0 (urns or pedestals on the chamfers).
- **Octagonal attic (30.9-34.4).** Stepped, with buttress-like scrolls on the diagonals (imagery). Its roof is a
  flat ring at 34.0-34.5.
- **Drum.** A round colonnade of slender engaged columns around a dark core. In imagery the columns read light on a
  darker drum. Build the columns as `HAMERSCHLAG_HALL_DRUM_DETAIL` with about 16-20 columns on r 4.6 and a core at
  about r 3.8. The entablature/cornice at 45-46.5 projects to r 5.25. The chimney ring on top (r 2.9, top 48.9)
  has an open dark flue: the top-down imagery shows a black hole, and the lidar has a few returns at 48.5 inside
  r 1.5, probably a grate.
- **East wing.** The north face fronts the Mall-level plaza at grade 15.3 and has about 12 m of wall to the 27.05
  eave: two tall storeys of **round-arched windows** (seven or more bays, clearly visible in the heading-180 and
  heading-225 obliques) over a short base. The south face rises from the band roof terrace (15.72) to the eave.
  The **Mall end (u 13.3)** is a gable/pediment over a **large round-arched entrance**, the building's front door
  on the Mall axis. Give it a pedimented gable with a cornice return. The lidar shows a few returns to u 15 at
  z 28-31, so the pediment cornice or entrance surround may project up to about 1.5 m.
- **South band (arcade).** One storey (lower-court grade 8-10 to the terrace at 15.72) with **round-arched
  openings** facing the lower court and ANSYS Hall. The roof is a terrace with planters and rooftop equipment up to
  ~18 (lidar u 0..8, v -325..-328): add a low equipment box there in the facade pass.
- **Rooftop features.** There are vents or chimneys on the wing ridges about 1.5-2 m above the roof: north wing
  at (u -45..-43, v -280..-282) and (u -45..-43, v -287..-289), south wing at (u -45..-43, v -329..-331) and
  (u -43..-40, v -333..-338). Model them as small brick chimney stacks.

## Lidar fit (`hero/verify.json`)

roof median |r| 0.11 m, p95 0.66 m, bias -0.06, `cells_model_only_beyond_1m` 0, `iou_lidar_tolerant` 0.941.
The IoU misses the 0.95 gate only because of neighbours inside the 6 m verify buffer. `src/iou_cells.py`
attributes the 181 lidar-only cells as follows:

- **Scott Hall**: 60 cells for the Bertucci entry pavilion at u -29..-19, v -277..-288, plus ~10 cells for Scott's
  walkway bridge deck at 13.85 (u -33..-31, v -266..-271). Both are modelled in the Scott Hall hero.
- **ANSYS Hall**: 52 cells for its Mall-level deck at 15.0 south of the arcade band (v < -329.8). Its OSM ring
  starts at v -327.9.
- **Roberts Engineering Hall**: 26 cells for the semicircular link around the tower foot at u -54..-48, top ~14.
- About 25 cells are site stairs and landings between the arcade band and ANSYS Hall (z 10-15 on grade 8), which
  is landscape work.
- About 5 cells are DSM smear at the Mall gable and porch edges.

Excluding the neighbour cells, the fit is better than 0.99. The export pass should use `--accept-iou "neighbours in
the 6 m buffer: Scott Hall pavilion + bridge, ANSYS Hall deck, Roberts Hall link (src/iou_cells.py)"`.
The step from the band terrace (15.7) to the ANSYS deck (15.0) at v -329.8 is the boundary between the two
buildings.

## Uncertainties

- `M_EntryN` (20.2) could be a vestibule, a stair bay or a low cornice. Street View on the Mall plaza will say.
- `M_PlinthN` (8.6 ledge on the north face) could be a balcony, a canopy over the service court, or the top of an
  areaway wall. Check Street View from Hamerschlag Dr under Scott's bridge.
- `M_PorchS`: the south-face porch slopes in the lidar from 10.6 at the wall to 8.8 at the outer edge, so it is
  probably a sloped canopy or an exterior stair.
- The drum's column count and spacing are not resolved by the lidar. Use photos.
- Wall bottoms are set 1 m below the lowest DEM cell near each piece, so they reach below grade everywhere.

## Scripts

- `src/massing.py`: builds the massing and saves (re-runnable).
- `src/lidar_probe.py`: raster, section, edges, grid and box probes (`TH=-15.5` for G).
- `src/tower_probe.py`: drum circle fit and radial z profile.
- `src/dem_grid.py`: DEM (or `DSM=1`) sampled on G.
- `src/iou_cells.py`: mirrors verify's IoU masks for the plan rectangles and attributes lidar-only cells to
  neighbours.
- Images: `raster_g.png`, `raster_roof.png`, `sec_u-41.png` (N-S section through the tower), `sec_v-310.png`
  (E-W section through the tower and east wing), `sec_v-284.png`, `massing_se.png`, `massing_w.png`.

## Facades (pass 2)

Script: `src/facades.py` (re-runnable). It re-runs `massing.py` in-process (no save), pushes the skinned massing faces
in by D = 0.35 m (the Mall gable by 4.0 m for the entrance exedra), builds the skins with real reveals on the
lidar-true outer plane, and saves. Collections: `HAMERSCHLAG_HALL_FACADE_{WEST,NORTH,EAST,SOUTH,MALL}`, `_TOWER`,
`_ROOFS`, and `_TOWER_DETAIL`, `_DRUM_DETAIL`, `_TERRACE_DETAIL` (no collision). Window units are linked meshes with
array modifiers and `cm_collide = 0`. `M_PorchS` is hidden (`hide_render`): the sloped canopy replaces it.

References (Dec 2026, reference only, nothing saved): Street View on the Mall axis (Nov 2017, two panos), on the
Mall-level plaza north of the east wing (Nov 2017), in the lower court south of the band (Jul 2017, before ANSYS
Hall), and a Google 3D oblique from over Junction Hollow. Comparison renders from the same spots, eye 1.6 m above
the DEM: `fac_mall.png`, `fac_mallnear.png`, `fac_plaza.png`, `fac_court.png`, `fac_west_aerial.png`.

What the imagery showed, and how it is modelled:

- **Mall front (east gable, u 13.3).** A pedimented pavilion in cream glazed brick (`MAT_CreamBrick`), not buff. The
  great round arch (opening 6.9 m, spring 22.75, crown 26.2) opens into a deep **semicircular exedra with a half
  dome** lined in red-orange herringbone tile (`MAT_TileRed`): the door (dark wood, lattice transom) sits in a carved
  terra-cotta surround at the back, with an arched lunette above it. Steps rise about 1.4 m from the Mall walk to the
  exedra floor between granite cheek walls. Two broad flat pilasters at each corner. The horizontal cornice is
  broken by the archivolt and survives only over the corner piers. Raking cornices have a green copper roll
  (`MAT_CopperPatina`). There are vertical panels in the tympanum and a small bronze plaque on the north pier
  (`SIGN_1`, wording illegible, so it is a "(...)" note). No building-name lettering is visible on the front.
- **East wing, north face (Mall plaza).** Not arched windows. There are 8 bays of two-storey windows (dark green sash,
  green spandrel panel between storeys) between flat pilasters, over a row of 8 short basement windows, a stone
  base and a sill course at 18.9. The eave cornice has a green copper gutter. Bays run at a 4.6 m pitch, 5.9 m from
  the Mall corner.
- **East wing, south face (over the band terrace).** The same 8 bays, with taller windows from 17.3 to 25.2.
- **Arcade band (south).** One storey of 10 round-arched windows (3.0 m wide, sill 9.6, crown 13.5) with fanlights,
  archivolts and a cornice at the terrace edge (15.72). The westernmost bay is a blind green panel. There is a
  metal rail on the terrace and the AHU box the lidar sees (to 17.9).
- **Hollow-side wings (west faces).** 6 bays: a round-arched top storey (sill 17.7, crown 21.0) under an architrave
  band and the eave cornice, and rectangular windows on the storeys below at 14.0, 10.4, 6.8 and 3.2 (rows below
  grade are dropped). North and south ends have 3 bays. The east faces have 4 bays (north wing, Mall side) and
  6 bays (south wing, lower court; no rectangular rows behind the band). The brick is buff (`MAT_BuffBrick`, set to
  Smith Hall's 0.78/0.68/0.52, same architect).
- **North base ledge** (`M_PlinthN`): a basement storey with two rows of small windows and a terra-cotta coping.
- **Mall-side bay** (`M_EntryN`): one big arched window (3.2 m) under its own cornice (Street View from the plaza).
- **Tower base.** On the hollow face: a big arched window (3.6 m, sill 16.8, crown 24.6) with a terra-cotta
  archivolt, flanked by two narrow windows at two levels each side, a roundel above it, and window rows below. The
  north and south faces have two rows of three paired small windows above the wing roofs, matching the plaza Street
  View. All round: a frieze band (28.2-29.9), a two-step cornice to 30.9, pilasters on the chamfers, and urns on the
  parapet over the chamfers (the lidar's 32.7-33.0 corner features).
- **Octagonal attic.** Base moulding, cornice, scroll buttresses on the four diagonal flats, raised panels on the
  axis flats.
- **Drum (the "domed" tower).** Street View shows an arcaded colonnade: **12 round arches on engaged columns**
  around a dark core, a tall entablature, and a metal railing on top of the cornice around the chimney crown.
  Modelled as a cylindrical arcade skin (outer r 4.6, 0.6 m reveals), with column shafts, bases and capitals in
  `_DRUM_DETAIL`. The massing drum is shrunk to r 3.7 as the dark core (`MAT_StackDark`). There is an architrave
  ring, a cornice lip at r 5.4, plinth mouldings, the railing at r 5.05, and an open black flue disc (`MAT_Void`,
  r 2.35) on the chimney crown. **No hemispherical dome**, as the lidar shows.
- **Roofs.** Four brick chimney stacks with terra-cotta caps on the wing hips (lidar vents), terrace paving.

Lidar check after facades (`hero.mjs verify`): `iou_lidar_tolerant` 0.9484 (was 0.9413), `iou_lidar` 0.9122
(was 0.8814), roof median |r| 0.116 m, p95 0.645 m (was 0.66), bias -0.06, `cells_model_only_beyond_1m` 0,
lidar-only 160 (was 181; still the neighbours listed above). The IoU still misses the 0.95 gate only because of
the neighbours, so export needs the `--accept-iou` waiver given above.

Stats (`hero.mjs stats`): 26,732 triangles, 16 materials (regrouped to 8 meshes at pack), 149 objects; shadow
proxy 580 tris (massing), collider 7,752 / 8,000 (close to the budget: anything collidable added later should
go in a `_DETAIL` collection or carry `cm_collide = 0`).

Open points for review:

- The tympanum ornament and the exedra's ribs/coffering are simplified. The two narrow windows flanking the
  door inside the exedra are left out.
- The tower's east face shows only its frieze and cornice above the east-wing hip. Imagery did not resolve more.
- The hollow-side lower storeys are mostly hidden by Roberts Hall and trees in every view, so their row heights
  are inferred from the 3D oblique.
- There is a large arched opening at the east end of the band in the 2017 pano (ANSYS construction fencing). It is
  not modelled; check current imagery now that ANSYS Hall is built.
