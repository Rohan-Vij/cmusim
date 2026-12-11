# Information Sciences Building (University of Pittsburgh): massing notes for the facade pass

OSM way/154905396, 135 N Bellefield Ave. Slug `information_sciences_building`, collection `INFORMATION_SCIENCES_BUILDING`.
**Not CMU: the manifest needs `cmu:false`.** Tasso Katselas, brutalist precast and cast concrete in a light buff/beige
colour. Built 1965 for the American Institute for Research; Pitt bought it in 1968. It houses the School of Computing and
Information, a library and the Nesbitt Room. Pitt's occupant safety handbook lists floors 1-8 plus G1/G2. OSM's
`building:levels=6` is an undercount.

Script: `src/massing.py`, which is re-runnable and rebuilds `INFORMATION_SCIENCES_BUILDING_MASSING`. Plan analysis
helpers are `src/_an*.py`, `src/_edges2.py`, `src/_ring.py`, `src/_roof*.py`, `src/_east.py` and `src/_iou.py`. The
last one is an offline replica of verify's lidar-only cells, classified by area.

## Frame

TH = 19.2 deg CCW from east, fitted on the lidar roof edges (the OSM outline is at 18.83 deg). Origin is world
(-610, 264).
`x = -610 + u cos TH - v sin TH`, `y = 264 + u sin TH + v cos TH`. u runs ENE along the long axis, and the Bellefield
Ave front (main entrance) is at +u (east). v runs NNW: +v is north, toward First Baptist Church, and -v is south,
toward Ruskin Hall. Use `W(u, v)` from massing.py.

## Plan lines (lidar)

| line | u west .. east | v south .. north | what |
|---|---|---|---|
| CORE | -17.80 .. 17.20 | -10.45 .. 10.87 | roof edge (39.5) = window-wall plane of the upper floors / top floor |
| OUT | -18.90 .. 18.40 | -11.50 .. 12.05 | face of the precast window boxes (box tops ring at 36.3 on all four sides) |
| fin tips | about -19.3 .. 18.7 | about -11.9 .. 12.45 | the vertical fins stand about 0.4 m proud of OUT |
| base (EST) | -16.80 .. 16.20 | -9.45 .. 9.87 | recessed two-storey base, 1.0 m inside CORE (lidar can't see under the overhang) |

## Levels (z = NAVD88 - 272)

- Street (Bellefield Ave sidewalk) is 12.2-12.5. The ground west and north of the building is about 14.5, sloping to 13.2 in the SW.
- Entrance landing **14.05** (class-1 points 13.6-14.4 at u 18.5-21, v -2.5..3). The landing is about 1.7 m above
  the street, reached by a switchback ramp with concrete walls in front of the east face (see below).
- Base: two storeys, landing to **20.5** (EST). Floor 1 is the entrance level with recessed glazing and doors. Above it
  is a solid concrete wall with a ribbon window.
- Band floor 20.5-23.3 (EST): a solid spandrel set about 0.5 m behind OUT, with a clerestory ribbon of windows on top.
- Heavy projecting slab 23.3-**24.0**. The top (24.0) is the lowest ledge the lidar sees on N and E.
- Window-box floors: box tops at **27.0, 30.0, 33.0, 36.3** (lidar ring peaks). The floor module is 3.0 m. Half-module peaks
  at 25.5 / 28.5 / 31.5 / 34.5 are probably the sloped box hoods or the staggered boxes.
- Top floor 36.3-39.5 sits on the CORE line behind the fins. **Roof membrane 39.50** (quadrant medians 39.46-39.54).
- Fin tops **38.6** stand above the top box row (they read as teeth along the roof edge from the street).
- Floor count: 1 (entrance), 2 (base upper), 3 (band), 4-7 (box floors), and 8 (top). G1/G2 are below the landing and open
  at street level on the east (EXIT door, garage door).

## Facade rhythm (lidar fin positions, tops 38.0-39.0)

- N and S faces (long, 37.3 m on OUT): fins at u = -14.6, -11.8 | -8.1, -5.3 | -1.7, 0.9 | 4.7, 7.45 | 11.2, 14.1.
  They come in **pairs 2.8 m apart**, one pair per **6.45 m structural bay**, and the pairs are centred at -13.2, -6.7, -0.4, 6.1 and 12.65.
- E and W faces (short, 23.55 m): fins at v = -7.55, -4.85 | -1.1, 1.6 | 5.2, 8.0, in pairs 2.7 m apart. The pairs are centred at
  -6.2, 0.25 and 6.6 (module 6.4).
- Between fin pairs, each floor has a precast **window box** that projects to OUT, with a deep head, a sill hood and a punched
  window. The boxes are **staggered**: the box alternates between the 2.8 m slot (between the fins) and the 3.6 m slot on
  successive floors, so the face reads as a checkerboard of projecting boxes and recessed glazing (Street View Nov 2024,
  3D obliques). In the recesses, the window wall sits on the CORE line.
- Corners: the boxes wrap the corners in the obliques, and the corner fins are angled.
- Materials: everything is light buff/beige precast concrete (`MAT_Concrete`, maybe a warmer `MAT_ConcretePrecast`).
  Windows are dark glass in thin bronze/silver frames. Spandrel ribbons are dark.

## Base and entrances

- **East (Bellefield Ave), main entrance**: a recessed glazed lobby with doors at about v 0..3 on the 14.05 landing. Two
  vertical concrete columns run up through the band at about the 1/3 points of the east face. A long ramp runs along the
  sidewalk, then switches back up to the landing, with 1 m concrete walls and planters. Two small trees grow in the planters
  (u 22-26, v 0..9, crowns to 18.5).
- `M_Exit_E` (u 18.6..22.2, v -6.2..-2.6, top 15.6) is a concrete block south of the entrance, with an "EXIT" door at
  sidewalk level. North of the ramp there is a concrete wall with a roll-up garage door (G level, service).
- **North**: the base has raked (leaning) concrete piers that rise from the ground near the base wall to the band and lean
  out under the boxes (Street View from N Bellefield/Bayard, Nov 2024). The base wall is mostly solid with few windows. A
  low retaining wall and steps go up to the church lawn.
- **South** (toward Ruskin Hall): steps with a handrail at the SE corner, and trees.
- **West**: no street access, so it couldn't be surveyed. The DSM (not the class-1 points) shows a continuous strip at
  17.2-18.9 (about 3 m above the 14.5 ground), one cell wide at u about -20, v -3..10. It might be a low wall or canopy along
  the west base. Not modelled.

## Roof (lidar)

| object | u | v | top |
|---|---|---|---|
| M_Pent_Lo | -8.80 .. 7.95 | -2.75 .. 2.75 | 41.80 (mechanical penthouse, lower part) |
| M_Pent_Hi | -5.75 .. 3.75 | -2.65 .. 2.60 | 44.65 (elevator/stair/mech head) |
| M_Pent_Hi_W | -5.75 .. -4.75 | same | 45.15 (raised west strip, louvre/parapet) |
| M_Unit_SW | -12.30 .. -10.00 | -5.90 .. -1.80 | 42.20 |
| M_Unit_E | 10.20 .. 11.50 | 4.00 .. 5.45 | 42.10 |
| M_Unit_N | -0.30 .. 1.60 | 6.70 .. 7.40 | 40.50 |

Small vents (40.0-40.6) stand near (u 11, v -7.5), (u -1, v 3.5) and (u 5.5, v 3.5); they could be added as details. The roof
has a thin parapet / roof-edge fascia on CORE. Its top is about flush with the membrane in the lidar (39.5-39.8), and
the obliques show a light fascia band.

## Massing objects (14 objects, 168 tris; all closed boxes; also the shadow proxy source)

`M_Top` (CORE, 36.25-39.5), `M_Boxes` (OUT, 23.95-36.3, the box layer as one solid), `M_Slab` (OUT, 23.3-24.0), `M_Band`
(OUT-0.5, 20.5-23.35), `M_Base` (CORE-1.0, ground-20.55), `M_Plinth_E` (landing under the overhang, 14.05),
`M_Landing_E` (u 19.35..21, v -2.6..3, 14.05), `M_Exit_E`, and the roof objects above. The facade pass should replace
the solid `M_Boxes` / `M_Band` read with real boxes, recesses, fins and ribbons in the facade collections. The massing
stays the shadow proxy. The ramp to the landing must be walkable from the Bellefield sidewalk; it is not modelled yet.

## Lidar fit (hero.mjs verify)

roof_residual_median_abs **0.03**, p95 **0.15**, bias -0.02, cells_model_only_beyond_1m **0**, and iou_lidar_tolerant
**0.849**, which misses the gate. The 181 lidar-only cells break down as follows (classified with `src/_iou.py`, checked
against the raw class-1 points):

- 54: the big sycamore north-east of the building, between it and First Baptist Church (v > 13.5). Raw points 19-31 m with std
  4.2, so this is a tree.
- 63: the trees in the SW corner toward Ruskin Hall (u < -12.5, v < -9.5). Points 19-36, std 4.1, so these are trees.
- 28: the east front, made up of two small planter trees (crowns 16.5-18.5) and the ramp/planter walls (15-16, about 3 m above the 12.3
  street, as the DEM sees it).
- 18: the SE corner, a tree plus the south steps/walls (points 14-17, std 1.0).
- 6: DSM smear of the fins on the north face, which stand 0.4 m proud of OUT.
- 5: the unknown 17-19 strip on the west (see above).

Excluding the trees, the fit is about 0.97. Export needs `--accept-iou "trees: NE sycamore, SW trees, E planter trees and
SE tree are within 6 m of the footprint; remaining cells are ramp walls and fin smear"` unless the facade pass models the
ramp walls.

## Uncertainties (EST)

- Base soffit 20.5, band spandrel depth 0.5 m and base recess 1.0 m inside CORE come from Street View proportions; the lidar can't see under
  the overhang. Check the east face: the band face should sit just behind the box faces, and the entrance glazing is
  about 2-3 m behind the box line.
- The raked north piers (count and lean) and the west base element have not been surveyed in detail.
- The roof parapet height is probably 0.3-0.5 m above the membrane.

## Sources

- Pitt campus tour, Information Sciences Building: https://www.tour.pitt.edu/tour/information-sciences-building (architect Tasso Katselas, brutalist,
  bought 1968)
- Wikipedia, List of University of Pittsburgh buildings: completed 1965 as the American Institute for Research building
- Pitt EH&S occupant handbook, InfoSciBuilding.pdf (floors 1-8, G1, G2)
- Google Street View Nov 2024 (135 N Bellefield Ave) and Google Maps 3D obliques were used as reference only.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/information_sciences_building.blend --python blender/reference/information_sciences_building/src/facades.py`.
It re-execs `massing.py` (without saving), edits the massing, rebuilds every facade collection and saves. Imagery used as
reference only (nothing saved or traced): Street View Nov 2024 from the 135 N Bellefield pano (u 32, v 4, looking
head-on at the east front), from 130 N Bellefield (u 32, v -16, looking N at the south and east faces) and from the
church corner (u 33, v 24, looking SW at the east and north faces). Matching renders are in `renders/f_*.png`.

**Massing edits.** `M_Boxes` now sits on the CORE line (window wall, 23.95-36.3), and the boxes, fins and ledges are
facade geometry. `M_Band` (OUT-0.5) now runs 20.5-22.47 and the new `M_BandRibbon` (OUT-0.8, 22.45-23.35) is the recessed
clerestory under the heavy slab. The massing is still the shadow proxy (180 tris).

**Window-box floors** (`*_FACADE_<E|N|W|S>`, frames in `*_MULLION_DETAIL`):
- Fins at the lidar positions (pairs 2.8 / 2.7 m apart), 0.30 m thick, from the slab soffit 23.3 to 38.6, from the window wall to
  0.4 m beyond the box faces. They read as the teeth along the roof edge.
- Each slot between fins is either a precast box (0.95 m sill and 0.40 m head projecting to OUT, dark glass 0.3 m back in
  the box, bronze frame and mullion) or a recessed window on the CORE line (0.9 m spandrel panel, slab edge, mullions
  every ~1.3 m). They are staggered in a checkerboard: pair slots are boxed on floors 4 and 6, and the wide slots and corner slots on floors
  5 and 7. Corner boxes wrap the corner with a glass return. 72 boxes in all.
- Continuous top ledge 36.0-36.3 on OUT (the lidar ring). The top floor has a glass ribbon 36.9-38.9 on the CORE line behind the
  fins. The roof coping (CORE edge, 39.2-39.72) is 0.25 m thick.

**Band and base:**
- Chamfered band soffit from the spandrel face at 20.5 back to the base wall at 19.7.
- Clerestory ribbon 22.45-23.3 with mullions every ~1.6 m.
- Raked piers on every face at the bay lines between fin pairs: E/W at v -2.975 and 3.4, N/S at u -9.95, -3.5, 2.8 and 9.3. Each
  lean from the base wall at grade (on the 14.05 plinth on E) out to the band soffit, then continue as a pilaster in front of the
  band and ribbon up to the slab (Street View: the ribbon is cut by them).
- Base ribbons: entrance level and second floor between the piers on N/S/W. Grade is assumed at 14.5 on N/W and 13.6 on S.

**Roof** (`*_ROOF_DETAIL`, no collide): bronze louvre panels on the lower and upper penthouse, plus three capped vents at the
lidar spots (40.3-40.45). There is no roof hatch (the lidar shows none there).

**Totals:** 13,708 visual tris, 6 materials (MAT_Concrete, MAT_RoofMembrane, MAT_Paving, MAT_GlassDark, MAT_DarkBronze,
MAT_SignPanel), shadow 180 tris, collider 11,786 tris.

**Verify after facades:**
- roof residual median 0.03, p95 0.15, bias -0.02
- cells_model_only_beyond_1m 0
- iou_lidar_tolerant **0.864**, up from 0.849. Lidar-only cells dropped from 181 to 163, since the fins and ramp walls now cover some of the smear.
- The gate is still missed because of trees. Export needs the waiver:
  `--accept-iou "trees: NE sycamore (54 cells), SW trees toward Ruskin Hall (63), E planter trees and SE tree are within 6 m of the footprint; the rest is SE site steps and the unsurveyed west strip"`

## Entrances

| entrance | where | faces | sill | model |
|---|---|---|---|---|
| Main (Bellefield Ave) | base face u 16.2, v -0.1..2.7 | east, the landing / ramp | **14.05** (landing, lidar 13.6-14.4) | `F_E_MainDoors` (glass, collides) + `F_E_MainDoorFrames`: 4 glass leaves (two pairs), transom bar 16.3-16.4, transom glass to 17.0, bronze surround, push bars, 2 soffit downlights; storefront glazing to the south (v -7.2..-0.45), high ribbon to the north, small strip over the doors at 18.3-18.9 |
| Exit | exit block east face u 22.2, v -5.0..-4.0 | east, Bellefield sidewalk | 11.98 (DEM) | bronze door + frame (`F_E_ExitDoor`), `SIGN_1` "EXIT" over it (seen in Street View) |
| Garage / service (G level) | service block east face u 19.4 (door recessed 0.2), v 10.4..12.9 | east, a driveway north of the ramp | 12.79 (DEM) | roll-up door (`F_E_GarageDoor`, slats; `F_E_GarageDoorPanel` collides), `SIGN_2` "ENTER" over it (seen from the church corner) |
| SE steps | about u 20-24, v -12..-14 | south-east, Bellefield sidewalk up to the south side | ~11.8 to ~13.5 | not modelled (more than 3 m from the base): landscape hand-off |

**Ramp** (`F_E_Ramp`, collides; `F_E_RampRails` no collide). Walkable from the Bellefield sidewalk to the doors. The plan is EST, worked
out from the head-on Street View: the front wall's top rises to the north and the rear wall's top is level.
- Run 1, u 23.1-24.7: from the sidewalk at the south end (v -2.6, 11.99) north to a turn platform (v 8.3-9.9, 13.0), slope 1:10.8.
- Run 2, u 21.25-22.85: from the turn back south up to the top platform (v -2.6..-1.0, 14.05) beside the landing, slope 1:8.9.
- Precast guard walls 0.25 m thick, 1.0 m over the walking surface:
  - front wall top 13.0-14.0
  - middle wall
  - rear wall, level top 15.1
  - north end wall
  - south guard of the top platform
- North terrace extension at 14.05: u 19.35-21.25, v 3.0-9.9.
- Bronze handrails at 0.9 m on both sides of both runs.
- No risers anywhere, and every surface starts at the DEM grade.

## Landscape hand-off

- Planting bed with the two small trees between the Bellefield sidewalk and the ramp's front wall: u 24.95-27.5, v -2.6..10.2.
- The paved approach from the sidewalk to the ramp foot and the EXIT door: u 22.2-28, v -6.5..-2.6, grade 11.9-12.1.
- The driveway in front of the garage door: u 19.4-28, v 10.2-13.3, grade 12.8 down to 12.3.
- The SE corner site steps with cheek walls and handrails, from the Bellefield sidewalk (~11.8) up to the south side (~13.5):
  about u 19-24, v -12..-14 (lidar 14-17 with the rails).
- North side: a low retaining wall and steps up to the First Baptist Church lawn, about u 15-25, v 13-15. The ground north of the
  building is 14.5.
- West side: the unexplained DSM strip at 17.2-18.9, about u -20, v -3..10. It's still unsurveyed and not modelled; it could be a wall or canopy
  of the west areaway.

## Open points for review

- The window-box checkerboard phase (which slot is boxed on which floor) and the corner wraps are read from obliques, not measured.
- The pier positions on N/S/W are assumed to repeat the E rhythm (bay lines between fin pairs). The Street View obliques show about
  4-6 raked piers on the north face.
- The ramp plan (run widths, turn position) is EST. The garage block's extent (u 16.15-19.4, v 9.87-13.3, top 15.75) is EST.

## Export pass (fixes after review)

See REVIEW.md "Fixes after review". In short:
- The window-wall massing is inset behind the glazing, and the facade builds the wall planes, so no glass has an
  opaque face within 0.2 m behind it.
- The boxes are stacked in fixed columns (wide and corner slots) with solid fronts and cheek slits, and the pair
  slots carry full-height framed glazing. The top floor repeats that rhythm. The fins are wedges.
- East front:
  - a central stair (12 x 0.1625 m risers) on the door axis, with the ramp re-planned north of it (about 1:6.7);
  - vertical piers beside the doors and a raked SE corner pier;
  - the glazed door pair with sidelights recentred on v 0.3;
  - the EXIT opening is now a roll-up garage door;
  - the garage sill is at 13.05.
- Entrance table update: the main door is at u 16.08 (glass), v -1.1..1.7, sill 14.05. It is reached by the stair
  (foot u 24.3, v -1.0..1.6, sidewalk 12.10) or the ramp (foot v 1.85, 12.20). The EXIT roll-up door is at
  u 21.95, v -5.9..-2.9, sill 11.98.
- Landscape hand-off change: the planting bed east of the ramp is now cut by the stair apron (u 24.3-26.0,
  v -1.25..3.4).
