# Scott Hall (`scott_hall`, OSM relation/13441031): massing notes for the facade pass

Sherman and Joyce Bowie Scott Hall, opened 2016. Design architect OFFICE 52 Architecture, architect of record
Stantec. It holds the Wilton E. Scott Institute for Energy Innovation, Biomedical Engineering and the Claire &
John Bertucci Nanotechnology Laboratory. The nanofab is the below-grade "Bertucci Nanotechnology Wing" under the
Mall-level green roof south of the box, and its only expression above grade is the glazed entry pavilion.
The building is a four-storey glass box (the "North Wing") cantilevered over the Junction Hollow slope. On the
east it is tied to grade by a dark brick stair/mechanical tower and an east block against Wean Hall.

## Frame

Plan numbers are in the building grid G (as in `src/massing.py`): u runs along TH = -15.5 deg (ESE, parallel to
the long north wall), and v runs 90 deg further (NNE).
`x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`. Z is NAVD88 - 272 m. All massing sits at the identity transform.

| corner | G (u, v) | world (x, y) |
|---|---|---|
| box NW | (-68.05, -227.85) | (-126.47, -201.38) |
| box SW | (-68.05, -256.08) | (-134.01, -228.58) |
| south-wall kink | (-32.83, -261.26) | (-101.46, -242.99) |
| tower NW / NE | (-29.6 / -22.0, -227.35) | (-89.28, -211.17) / (-81.96, -213.20) |
| tower SE | (-22.0, -260.6) | (-90.84, -245.24) |
| bump-out NE / SE | (-16.3, -232.7 / -254.0) | (-77.89, -219.88) / (-83.59, -240.41) |
| east block SE | (-18.8, -267.73) | (-89.66, -252.97) |
| base NW / SW | (-52.6, -228.27 / -258.35) | (-111.69, -205.91) / (-119.73, -234.90) |
| bridge south end | (-31.95, -274.5) | (-104.14, -255.98) |
| pavilion SW / NE | (-28.65, -288.3) / (-18.4, -278.25) | (-104.65, -270.16) / (-92.09, -263.21) |

The south wall is two straight runs that meet at u -32.83. The function `v_south(u)` in massing.py gives v on it.

## Objects (collection `SCOTT_HALL_MASSING`, 23 objects, 300 tris)

| object | what | z |
|---|---|---|
| `M_Box`, `M_BoxWest` | glass box; west bay (u < -61.1) roof is lower | soffit 4.0, roof 23.0 / 22.25 |
| `M_Tower` | dark brick tower, full box depth, u -29.6..-22.0 | grade -> 28.55 |
| `M_East` | brick east block incl. 5.7 m bump-out toward Wean | grade -> 23.0 |
| `M_Base` | enclosed brick base under the box, u -52.6..-29.6 | grade -> 4.0 (soffit) |
| `M_YardEnclosureW` / `E` | grey metal-panel equipment enclosures, north service yard | grade -> -7.7 / -8.1 |
| `M_PadN` | solid equipment pad / landing against the base north wall, u -38.5..-30.7, out 3.3 m (was a canopy; changed after review) | grade -> -5.3 |
| `M_Screen*` | rooftop mechanical screens | 25.45-25.6 |
| `M_Equip*` | rooftop equipment blocks | 26.2-27.8 |
| `M_Penthouse`, `M_Stacks*` | tower-top penthouse and exhaust stacks | 30.65, stacks to 33.2-33.4 |
| `M_Bridge` | open walkway deck from the Mall level to Hamerschlag Hall (nothing above it) | deck 12.9-13.85 |
| `M_Pavilion` | Bertucci Nanotechnology Wing entry pavilion, folded roof | 18.4 (NW/SE) .. 19.4 (NE/SW) |

## Elevations and materials

- **North (Hamerschlag Dr, faces the FMS building and the service yard).** Blue-green curtain wall
  (`MAT_CurtainGlass`) from the 4.0 soffit to the 23.0 parapet. Under the glass between u -52.6 and the tower is
  the base: dark grey brick with randomly placed thin white accent bars (the same brick as the tower),
  recessed 0.42 m behind the glass line, running from the road/yard (about -11) up to the soffit. The lidar
  wall returns cover z -11..3.9. West of u -52.6 the box is open underneath and carried on **sloped white steel
  columns** (V pairs) over a fenced equipment yard with a metal canopy. In front of the base are chain-link
  fences, yellow bollards, a rip-rap strip and a concrete curb wall at the road edge (all landscape or detail).
- **Tower and east block.** Dark grey brick, few small punched windows, white accent bars as above. The tower
  rises 5.5 m above the box roof to 28.55. It carries a metal-clad penthouse (30.65) and exhaust stacks (33.2-33.4).
- **South (toward Hamerschlag Hall and the Mall-level green roof).** Curtain wall with horizontal sunshade or
  spandrel bands. Lidar returns cluster at z **8.25, 12.6, 17.0, 21.0**, plus the parapet at 22.0-23.0.
  Under the soffit along the south the ground is about 0. Returns at z ~0.5 deep under the box (u -51..-42,
  v -257..-250) look like a ground-floor slab seen through the glazing, so the base is enclosed there (assumed).
- **West (Junction Hollow).** Curtain wall. A continuous ledge or sunshade at z 17.0 projects about 0.9 m
  (returns out to u -69.0). This explains the OSM west edge at u -69.4 against the lidar wall at -68.05.
  Model the ledge as facade detail, not massing.
- **Roof.** White membrane (`MAT_RoofMembrane`), with the mechanical screens and equipment listed above.

## Floors and modules

- Box floors: soffit 4.0, then about 4.4 m floor-to-floor: levels about 4.0 / 8.4 / 12.8 / 17.2, and the
  roof at 23.0 with a parapet. This gives four storeys above the undercroft, matching the south-wall bands.
  The base adds one or two lower levels on the north side (its floor is probably near -8.1, the yard
  platform level, since interior returns at -8.1 show through the north glazing at u -46..-44).
- Window module: not measured from lidar. Take the mullion spacing from imagery in the facade pass
  (the curtain wall reads as about 1.5 m vertical modules in Street View).

## Entrances

- Mall-level entry from the south plaza, between the bridge (u -33.1..-30.8) and the pavilion. The covered
  walkway `M_Bridge` lands on the south wall at deck 13.85.
- Bertucci pavilion entry (glass box on the green roof, south of the east block).
- Service doors into the base and the enclosures from the north yard, which is reached from Hamerschlag Dr.
- Connection to Wean Hall on the east (bump-out face u -16.3).

## Lidar fit (`hero.mjs verify`, 2024 USGS QL1)

`iou_lidar_tolerant` 0.8811, `roof_residual_median_abs` 0.03 m, `roof_residual_p95_abs` 0.20 m,
`cells_model_only_beyond_1m` 0, `cells_lidar_only_beyond_1m` 284, model max z 33.4 (DSM max in footprint 33.82).
The roof, height and model-only targets all hold. **The IoU gate (0.95) cannot be met by modeling Scott Hall.**
Classification of the 284 lidar-only cells (`src/iou_cells.py` with the model rings):
- 145 lie inside neighbor buildings within the 6 m verify buffer: Wean Hall (way/27551364, 59), Hamerschlag Hall
  (53), Facilities Management Services Building (33). These alone cap the tolerant IoU at about 0.94.
- About 120 are vegetation. Every remaining cluster is scattered in z with no planar top (11-21% of points in
  the densest 0.3 m bin): a tree north of the tower (24 cells), trees at the SW corner and south of the west bay
  (32), and trees between the bump-out and Wean (28). A tall pole or tree at u -17, v -268 reaches 34.8.
- 19 cells at u -32..-29.5, v -290..-276 belong to Hamerschlag Hall's east wall, which lies 2.5 m east of its OSM line.
- 6 cells on the west edge (u -69.4..-69.8) are DSM smear of the 22.25 roof plus the z-17 ledge.
The export pass should run verify with
`--accept-iou "neighbor buildings (Wean, Hamerschlag, FMS) and trees inside the 6 m buffer; all Scott Hall structure is modeled"`.
This pass took the tolerant IoU from 0.829 to 0.881 by adding the base, yard enclosures and canopy.

## Manifest

`hideProcedural` must contain **way/1444791398** and **relation/19755654** as well as the hero's own
relation/13441031. Both are separate procedural "Scott Hall" buildings over the same footprint in
`public/data/buildings.json`, with parts at 23.08 / 26.29 / 29.58.

## Sources

- 2024 USGS 3DEP lidar (PA_17County_D24), via `ref.json`, `src/lidar_probe.py`, `src/facade_returns.py`,
  `src/roof_clusters.py`, `src/iou_cells.py`, and the section/raster PNGs in this folder.
- Google Street View, Hamerschlag Dr, Sep 2023 (reference only): brick base, sloped white columns, north yard.
- Google Maps satellite top-down (reference only): roof equipment layout and the north yard enclosures.
- CMU news / OFFICE 52 project page for the architect, year and programme. Add the URLs to the manifest `sources`.

## Uncertainties

- The south extent of `M_Base` (taken to the south wall) and whether the south side under the soffit is
  enclosed or an open arcade. The lidar cannot see under the 23 m roof except through glass.
- The floor levels inside the base and the exact soffit height (4.0 ±0.3).
- The yard enclosures were measured in Apr-May 2024 and may be movable equipment. Their tops slope 0.4-0.9 m.
- The V-column positions under the open undercroft (u -68..-52.6) are not resolved by lidar. Take them from imagery.

## Facades (pass 2, `src/facades.py`)

`facades.py` re-execs `massing.py` (which now saves only when run on its own), insets the massing faces that get a
curtain wall or a brick skin by D = 0.25 m (box north / west / south, base north and south, tower north, east-block
south), rebuilds the child collections below, adds box-projected UVs (1 unit = 1 m, world space), runs the lidar
check and saves. Re-runnable.

| collection | contents |
|---|---|
| `SCOTT_HALL_FACADE_NORTH` | box curtain wall (u -68.05..-29.6, 4.0 -> 23.0), white soffit fascia, coping, west-bay parapet back; tower north brick skin with 8 recessed punched windows; base north brick skin with two recessed service doors |
| `SCOTT_HALL_FACADE_WEST` | west curtain wall incl. top-storey vision strip on the south half |
| `SCOTT_HALL_FACADE_SOUTH` | south curtain wall in two runs (west run from the soffit, glazed base below it from u -52.6; east run 0 -> 23 incl. the Mall-level lobby), indigo slab bands, entrance door pair at u -20.9..-19.1 on the 13.76 plaza with a white jamb panel, `SIGN_1` |
| `SCOTT_HALL_FACADE_UNDERCROFT` | 9 sloped round white columns (3 feet at u -60.6, each with two struts to the west edge and one to the east) with footing collars |
| `SCOTT_HALL_MULLION_DETAIL` (`cm_collide = 0`) | mullions and transoms, tinted glass fins, white accent bars on every brick face, z 17.0 west ledge (0.9 m), walkway picket rails, enclosure-roof rail, pavilion mullions / fascia / door frame, rooftop screen ribs, equipment louvres and copings |

- **Curtain-wall grid.** 1.5 m mullions on north and west, 3.0 m panes on the south (large clear panes in imagery).
  Slab lines at 4.0 / 8.4 / 12.8 / 17.2 / 21.6 (heavier transoms), each storey split into two rows; the box glass
  plane is at w = -0.10, the mullion caps at +0.04.
- **Pixel pattern (north, west).** Each cell is vision glass (`MAT_GlassLight`) or light fritted opaque glass
  (`MAT_SpandrelGlassFrit`) from a seeded pattern that favours runs of 1-2 vision panels (42 % vision on the north,
  36 % on the west). The real panel map was not resolvable from street level; the pattern is representative.
- **South.** Clear vision glass, a dark indigo band (`MAT_SpandrelGlassIndigo`) 0.45 below to 0.1 above each slab
  (centres 8.2 / 12.6 / 17.0 / 21.4, matching the lidar band returns 8.25 / 12.6 / 17.0 / 21.0), tinted glass
  fins 0.55 m deep (blue / amber / green, 70 % of the 3 m slots, staggered per storey) on the west 62 % of the west
  run, two green fins on the lobby. Fins use `*SpandrelGlass*` names so they never light up at night.
- **Sign.** `SIGN_1` text "SHERMAN AND JOYCE BOWIE\nSCOTT HALL" on the dark band left of the entrance (z 16.62-17.32).
- **Soffit.** The box underside material is now `MAT_WhiteMetal` (white in Street View); a white fascia runs round
  the box bottom edge wherever the soffit is exposed.
- **Brick.** `MAT_MasonryDark` with thin white `MAT_AccentWhite` bars of random length (0.7-2.6 m) every 0.55-1.3 m
  of height, seeded per wall; skins only where there are openings, elsewhere the bars sit 18 mm proud of the massing.

### Imagery used (reference only)

- Street View Hamerschlag Dr (Sep 2023), headings 170-250: north base, enclosure, door + rail, columns, soffit.
- Street View S Neville St (Mar 2025), heading 120: west elevation pixel pattern, fanned columns.
- Street View Mall plaza next to Hamerschlag Hall (Nov 2017), headings 20 / 80 / 330: south wall, fins, bands,
  entrance and sign, walkway rail.

### Open questions (facades)

- The exact panel map of fritted vs vision glass, and the fin colours/positions, are representative, not surveyed.
- Floor levels are the lidar band rhythm; the Mall entrance floor (13.76 plaza) does not sit on a 4.4 m slab line,
  so the lobby may have its own levels.
- East faces toward Wean (bump-out, E2) were not seen in imagery; they carry accent bars only.
- The column layout under the open undercroft (3 feet x 3 struts) matches the count and splay seen from the north
  and west but not surveyed positions.

### Checks after the facade pass

- `hero.mjs stats`: 7,936 triangles (budget 60k), 95 objects, 19 materials, glass naming and `SIGN_1` ok,
  shadow proxy 300 tris, collider 1,048 tris.
- `hero.mjs verify`: `iou_lidar_tolerant` 0.8861 (was 0.8811; the z 17.0 west ledge and the south fins fill a few edge
  cells), `roof_residual_median_abs` 0.03, `roof_residual_p95_abs` 0.20, `cells_model_only_beyond_1m` 0,
  `cells_lidar_only_beyond_1m` 272 (was 284). No regression; the IoU gate still needs the `--accept-iou` waiver above.
- EEVEE comparison renders (`render_view.py`, eye 1.6 m above the DEM, lens 18) from the three Street View spots:
  Hamerschlag Dr (-100.9, -193.1) h200 p35; S Neville St (-176.0, -190.1) h120 p12; Mall plaza (-100.9, -250.9)
  h20 and h80. They agree on massing, column fan, base / box relation, band rhythm, entrance and sign position.
  Glass reads darker than in daylight photos because the headless render has no sky reflections.

## Export pass (after review)

Fixes are listed in REVIEW.md ("Fixes after review"). In short: west-bay parapet down to 22.40 with a clad step face,
fins along the whole south wall (turned 30 deg), pavilion door at the east end on grade with a glass canopy and
`SIGN_2` ("CLAIRE AND JOHN BERTUCCI / NANOTECHNOLOGY / LABORATORY", confirmed in Street View), `M_PadN` instead of the
canopy, SIGN_1 over the entrance, west walkway rail only (collidable glass infill). Exported to
`public/models/scott_hall.glb` (219.4 kB, 19 primitives, 8,274 tris); manifest `data/heroes/scott_hall.json`.
