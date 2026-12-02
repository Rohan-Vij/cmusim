# Hunt Library (`hunt_library`, OSM way/27574204): massing notes for the facade pass

## Building

- Hunt Library, Carnegie Mellon's main library. Opened 1961 (completed 1960). Funded by Roy A. Hunt
  (Alcoa president) and his wife, and built as an aluminium showcase. Architect: Laurie & Green
  (per the Philips Color Kinetics project page; confirm against the CMU Architecture Archives).
- Programme: four library floors in the main block. The set-back **fifth floor is the Hunt Institute for
  Botanical Documentation** (CMU Libraries history page).
- Night look: a colour-changing LED facade. Philips Color Kinetics ColorBlast wash luminaires sit **at the
  foot of each vertical aluminium column**, about 1 ft out from the surface, and uplight the fins. 2 ft and 4 ft
  ColorGraze units uplight the north entrance canopy. Unveiled for the library's 50th anniversary (c. 2011).
  The runtime night lighting may want a per-fin uplight.
- Setting: north side of Frew St (south elevation, street parking, Schenley Park woods across the road);
  north side faces the CFA lawn / Mall (main entrance + canopy); west end faces Baker Hall across a path;
  east end faces the College of Fine Arts / Peace Garden side.

## Frame

Grid frame G, TH = -15.5 deg (all OSM edges are at -15.53 / 74.5 deg):
`x = u cos TH - v sin TH, y = u sin TH + v cos TH` and `u = x cos TH + y sin TH, v = -x sin TH + y cos TH`.
u runs ESE along Frew St (long axis), v runs NNE toward the lawn. Z = NAVD88 - 272.

Grade (DEM): 21.65-21.75 at the west end, rising to 22.45-22.55 at the east end; north and south sides
~22.0-22.5. It is close to flat. Massing footings go to 20.58 (lowest grade - 1 m).

## Massing objects (HUNT_LIBRARY_MASSING, src/massing.py), all lidar-fitted

| Object | Plan (u0..u1, v0..v1) | z | Notes |
|---|---|---|---|
| M_Core | 231.0..288.95, -392.9..-361.05 | 20.58 -> 38.0 | glass line = inner face of the fins (dense wall returns) |
| M_CorniceS/N/W/E | outer 230.2..289.85, -394.0..-359.9; inner 232.0..288.0, -392.0..-361.5 | 37.8 -> 40.0 | cornice cap over the fins, 2 m parapet above the deck |
| M_Penthouse | 233.95..286.1, -388.9..-365.0 | 37.8 -> 42.2 | Hunt Institute floor, walls 3.1 m in from the glass line |
| M_PenthouseRoof | same eave rect | eave 42.2, ridge 44.15 | equal-pitch hip (~0.163 = 9.3 deg); ridge along v -376.9, u 245.9..274.15 |
| M_RidgeVent | 258.3..261.3, -377.3..-376.55 | -> 44.85 | small ridge vent / hatch |
| M_Canopy | 248.3..254.55, -361.05..-349.0 | 25.5 -> 26.0 | flat north entrance canopy, 6.25 x 12 m |

World corners of the cornice: SW (116.54, -441.19), SE (174.02, -457.13), NE (183.13, -424.27),
NW (125.65, -408.33). Centre (149.80, -432.77). Canopy front edge mid (148.99, -403.49).
Ridge ends: W (136.23, -428.91), E (163.46, -436.46).

Fin depth: the fin faces are ~0.8-1.0 m outside the glass. North wall returns are densest at v -361.1 (glass) with
a second band at -360.4..-360.2 (fin faces). South: glass -393.0..-392.8, fin faces -393.7. West: 230.3-231.1.
East: 288.8-289.3. The cornice edge is 0.1-0.4 m beyond the fin faces.

## Elevations (for the facade pass)

All four elevations are the same system (Google 3D obliques from 8 headings, Street View from Frew St,
a north-side photosphere):
- **Full-height aluminium fins/columns**: natural (silvery-white) anodised aluminium, V/wedge section,
  continuous from the ground to the underside of the cornice. **Pitch ~1.45 m.** The fin-face returns on the
  north wall autocorrelate at 1.5 / 3.0 / 4.25 / 7.0 / 8.5 m, which gives ~41 bays on the long sides and
  ~23 on the ends. Count them from imagery before fixing the module.
- Between the fins is **glazing** (blue-green/grey tinted) with thin horizontal transoms. A deeper
  spandrel/transom band at each floor line reads as horizontal stripes behind the fins. Approximate floor
  levels: 22.4 (entry), 26.3, 30.2, 34.1, roof deck 38.0 (4 floors x ~3.9 m). They are not measured: confirm
  from Street View by counting transoms. The canopy top (26.0) lines up with the 2nd-floor line.
- **Cornice**: a plain white aluminium band capping the fins, top 40.0. Its depth is unmeasured. The massing
  uses 37.8-40.0, so the visible band is probably ~1.2-2 m.
- **Penthouse (5th floor, Hunt Institute)**: set back ~3 m (5 m at the long-side centre). It has a continuous
  window band with closely spaced vertical fins/mullions (lighter, smaller than the main fins), under a thin
  eave fascia (gutter strip 42.0-42.1 in lidar). The hip roof is **standing-seam metal, bronze/tan**, with
  seams running down the slopes.
- **Roof deck** at 38.0 between the parapet and the penthouse: membrane, grey. The NW corner has a small
  bump at 39.0-39.2 (2 returns, probably a vent).
- **North (lawn) side**: the main entrance at the centre-west (u ~248-254.5). A flat canopy projects 12 m
  from the glass on thin posts (posts not resolved in lidar; Street View shows a low slab). Hedges along
  the base. The ColorGraze lights uplight this canopy.
- **South (Frew St) side**: shrubs and planters along the base. Steps and a raised terrace with large
  planters near the SW corner. A sidewalk runs along it. There is no entrance canopy on this side.
- West/east ends: the same fin system, with trees close to both ends (a large tree at the NE corner).

Materials used so far: `MAT_AluminiumPanel` (fins/cornice/walls), `MAT_RoofMetal` (penthouse roof),
`MAT_RoofMembrane` (deck/canopy top). Glazing must use a `*Glass*` name, e.g. `MAT_Glass` (reused across heroes),
and the night lighting picks it up by name.

## Lidar fit (hero.py verify)

- roof_residual_median_abs 0.082, p95 0.139, bias -0.081, cells_model_only_beyond_1m 0: roof targets met.
- iou_lidar_tolerant 0.886 (gate 0.95, target 0.97). **All 287 lidar-only cells are vegetation outside the
  building**, checked against the raw points (src/iou_cells.py): 207 are caught by the per-cell spread test.
  The other 80 are (a) the big tree crown at the NE corner (u 266-284, v -359..-345, returns spread
  continuously 30-42), (b) the Frew St tree line south of the building (v -394.3..-400, z 29.5-39.8 spread),
  (c) a shrub mound west of the west end (u 222-225.5, v -388..-382, 23.5-25 rounded),
  (d) low shrubs/planters along the south base (u 242-249, v -398..-396, 24-25). With the vegetation
  removed, the tolerant IoU is 0.965. The remaining gap comes from the dilation bookkeeping on dense
  canopy cells, not from structure. The export pass will need
  `--accept-iou "lidar-only cells are tree crowns (NE corner, Frew St line) and shrubs at the base; no structure"`.
- OSM outline is ~0.6 m west / ~0.9 m north of the lidar cornice (iou_osm 0.922).

## Uncertainties

- Exact floor levels and the cornice depth (see above).
- Canopy posts and the entrance doors' bay positions.
- Whether the penthouse walls are fully glazed or have opaque panels between the window band and the eave.
- Fin section shape and depth (0.8-1.0 m from lidar; V/wedge from Street View).

## Sources

- CMU Libraries history: https://www.library.cmu.edu/history (1961 opening, Hunt gift, 5th floor Hunt Institute)
- Philips Color Kinetics showcase: https://www.colorkinetics.com/global/showcase/huntlibrary (facade lighting,
  completed 1960, Laurie & Green)
- CMU digital collections, Hunt Library photo record: https://digitalcollections.library.cmu.edu/node/91282
- Lidar: USGS 3DEP PA_17County_D24 (2024). Google Maps 3D / Street View were viewed as reference only and
  nothing was saved.

Working files: raster_all.png, raster_low.png, sec_v260.png, sec_u377.png (lidar), massing_sw.png and
massing_ne.png (renders), src/lidar_probe.py, src/iou_cells.py.

## Facades (pass 2, src/facades.py)

Re-runnable: `blender -b blender/hunt_library.blend --python blender/reference/hunt_library/src/facades.py`. It rebuilds
`HUNT_LIBRARY_FACADE_{SOUTH,NORTH,WEST,EAST}`, `HUNT_LIBRARY_ROOFS`, `HUNT_LIBRARY_GLAZING_DETAIL` and `HUNT_LIBRARY_ROOF_DETAIL`
(the two DETAIL collections stay out of the collider), and edits the massing once per massing build (custom-property
flags, so re-running massing.py then facades.py is safe):
- `M_Core` and `M_Penthouse` walls pushed 0.15 m in behind the new glass.
- The cornice ring is split into a 0.5 m cap (`M_Cornice*`, 39.5-40.0, same plan as before) and a parapet wall behind
  the fins (`M_Parapet*`, glass line to the inner edge, 37.8-39.52). The fin tops then show under the cap as the
  saw-tooth crown seen from Frew St. The plan and top are unchanged, so the lidar fit is too.
- `M_Canopy` reshaped as a thin blade: top 26.0, silver edge 25.85, inverted-hip dark soffit down to 25.40 (Street View 2017).

Imagery used (reference only, nothing saved): Street View Nov 2024 along Frew St (u 250 / 270 / 290, v -405) and
Nov 2017 at the north entrance (u 241, v -353; under the canopy u 249, v -353); one 2015 photosphere on the lawn.

- **Fins**: lidar fin-band phase fit (src/facades.py header; scratch analysis of the fin-face returns
  w 0..0.9 m outside the glass, z 24-37). Pitch **1.425 m** (|R| 0.88 W, 0.93 E, 0.52 N/S), with **a fin on the centre
  line of every face** (offset within ±0.1 m on all four). That gives **41 fins per long side and 23 per end**, plus
  a solid corner post at each corner. Trapezoid section: 0.34 m face, 0.22 m at the glass, depth S 0.80 / N 0.75 /
  W,E 0.65 (fin-face returns). They run from 0.3 m below grade to the cap underside (39.52). `MAT_AluminiumPanel`.
- **Floors** (Street View transom count; north entry grade 22.45-22.5): 22.5, 26.375, 30.25, 34.125, deck 38.0
  (3.875 m). Per floor between the fins: floor bar (0.16 m), tall vision light to F+2.82, transom, clerestory light to
  F+3.35, transom, opaque teal light (`MAT_SpandrelGlass`) to the next floor. Ground floor: a 0.5 m opaque teal base
  light, and a concrete plinth below 22.5 where the grade falls away (west end ~0.85 m). Glass `MAT_GlassTeal`
  (blue-green tint) at the glass line, as one light per face; bars and transoms in GLAZING_DETAIL.
- **North entrance**: four door bays between fins k = -8..-4 (u 248.6-254.3), centred under the canopy. Each has
  aluminium-framed glass doors (head 2.45 m, mid rail; the real doors carry a diamond-lattice grille, not modelled).
  Canopy pier: rust-red tapered block (`MAT_CortenSteel`, material unconfirmed, may be painted steel or stone),
  1.15 m square at the foot and 1.45 m under the soffit, at u 251.4, v -351.5.
- **South (Frew St) door**: one door bay centred at u 243.56 (k = -12, about 9 fins from the SW corner, matching
  Street View). It has a concrete landing between the fins, 3 steps up from the sidewalk (21.95) to 22.5, and two
  concrete cheek planters.
- **Penthouse**: aluminium sill panel 37.8-38.75, continuous teal window band 38.75-41.65 with 212 close-set
  mullion fins on the half module (0.7125 m), aluminium fascia to the eave, and a 0.25 m projecting eave trim.
  Corner posts at the four corners.
- **Roof**: 246 standing seams 0.6 m apart down every slope of the bronze hip roof, plus ridge and hip cappings
  (ROOF_DETAIL), and a small vent box at the NW deck corner (lidar bump 39.0-39.2).
- **Signs**: none modelled. No building-name lettering was visible on the facades or the canopy in the views used.
  The pier may carry engraved text that could not be read.
- Materials: 8 in all (the pack limit): AluminiumPanel, GlassTeal, SpandrelGlass, Concrete, MetalPanelDark (canopy
  soffit, shared name), CortenSteel, RoofMetal, RoofMembrane.
- Result: 6,898 triangles; shadow 164/3000, collider 4,020/16000 (`hero.mjs stats` ok). Verify after the facades:
  roof median 0.080, p95 0.139, bias -0.078, model-only cells 0, iou_lidar_tolerant 0.8861 (unchanged; the same
  vegetation waiver applies).
- Renders (Workbench, eye 1.6 m above REF_terrain at the Street View spots): fac_s_door.png, fac_s_mid.png, fac_se.png,
  fac_n_west.png, fac_n_door.png, fac_crown_s.png, fac_aerial_sw.png, fac_aerial_ne.png.
- Still uncertain: exact floor levels (transom count, not measured), the pier position (±1 m) and material, the
  door-grille pattern, the penthouse window-band height, and whether the south base has a raised terrace and rail
  (left to landscaping).
