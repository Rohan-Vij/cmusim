# Cohon University Center (`cohon_uc`, OSM way/27574394): massing notes

Pass 1 (massing), 2026-12-02. Script: `src/massing.py` (re-runnable, rebuilds `COHON_UC_MASSING`, saves the .blend).
Lidar helpers (plain Python, cached points in `src/_pts.npy`; `_pts.npy` is a derived cache, regenerate from ref.json):
`src/runs.py` (run-length edge profiles), `src/planefit.py` (robust roof planes), `src/circfit.py` (drum circles),
`src/grid.py` (coarse p90 height grid), `src/lidar_probe.py` / `src/dsm_map.py` (images), `src/verify_cells.py`
(headless Blender: dump verify's mismatch cells) + `src/classify_cells.py` (tree vs flat test on raw points).

## Building

- Jared L. Cohon University Center (named 2013; opened 1996 as the University Center). Design architect Michael Dennis
  (Dennis, Clark & Associates / TAMS, Boston; East Campus master plan competition), with UDA Architects. A 2016
  addition by Machado Silvetti on the Forbes Ave side (the north block here) adjoins the Dennis gym volume across the
  service court. Houses Wiegand Gymnasium, McConomy Auditorium, Rangos Ballroom, Schatz Dining Room, Kirr Commons,
  the University Store and the chapel.
- Sources (published, for the manifest `sources`): SAH Archipedia https://sah-archipedia.org/buildings/PA-01-AL43 ,
  CMU https://www.cmu.edu/cohon-university-center/about/ , Machado Silvetti https://machado-silvetti.com/posts/carnegie-mellon ,
  Architect Magazine https://www.architectmagazine.com/?p=28450 . Google Maps 3D obliques (8 headings + top-down)
  were used as reference only.
- Neighbours: The Cut (lawn) to the west, Forbes Ave to the north, East Campus Garage and Gesling Stadium/track to
  the east, tennis courts and Margaret Morrison to the south, Purnell across the Cut.

## Frame

Grid frame G: u along TH = -16.2 deg (ESE), v = 90 deg further (NNE, toward Forbes).
`x = u cos TH - v sin TH`, `y = u sin TH + v cos TH` (Blender world; z = NAVD88 - 272).
Ground (DEM) is essentially flat: 17.3-17.5 on all sides, 18.0 at the Forbes front, 16.9 at the east rotunda.

## Massing blocks (all in `COHON_UC_MASSING`; rect = u0, u1, v0, v1; z = lidar roof)

| Object | Plan (G) | Roof | Notes |
|---|---|---|---|
| M_WestBar | u 289.2-304.0, v -138.0..-21.8 | flat 31.56 (+0.04) | long bar facing the Cut, ~14 m tall (2 tall storeys + lower level); small skylight monitors on the roof not modelled |
| M_NorthPavilion | u 284.6-307.0, v -21.8..-12.5 | gable, ridge along u at v -17.68, z 33.04; eaves 31.6 / 31.5 (pitch 0.35 / 0.32) | pediment gable faces the Cut (west); north face on the Forbes side lawn |
| M_SouthPavilion | u 284.6-304.2, v -146.9..-138.0 | gable, ridge v -142.22, z 32.81; eaves 31.6 (N) / 30.9 (S) (pitch 0.29 / 0.38) | pediment gable faces the Cut; Schatz Dining Room end |
| M_MiddleBlock (+_N) | u 303.8-329.1, v -92.6..-59.7; u 309.0-329.1, v -59.9..-48.0 | flat 31.49 | rooftop units 32.3-32.5 not modelled |
| M_Auditorium | u 309.5-329.1, v -48.2..-23.5 | flat 32.58 | McConomy Auditorium |
| M_StairBox | u 303.8-309.6, v -43.1..-40.1 | 31.2 | stair / lift on the low west strip |
| M_AudEast (+_S, _N, _W, _Vent) | u 331.2-340.8, v -53.6..-28.9 | 31.05 base, 31.85 end blocks, vent 32.55 | auditorium east annex standing on the spine |
| M_Podium_* | see script | 27.80-28.23 | two-storey connective podium: lobby ring around the rotunda, spine east of the auditorium, west/north strips, both courtyard wings |
| M_Podium_NorthBand | u 306.8-328.0, v -15.3..-12.5 | 29.2 | raised band along the north face of the north strip |
| M_Rotunda | centre (319.42, -108.76), r 10.1 (40-gon) | rim 34.6 flat | drum over Merson Courtyard entrance; real roof is a radial louvre/fin dish inside a parapet ring (interior 33.2-34.4) |
| M_Podium_BayW / Portal / BayE | courtyard (north) face: u 308-311.8 to v -123.2; u 317.5-321.2 to -122.2; u 327.2-330.8 to -123.0 | 27.9-28.2 | between them two concave bays (u 311.8-317.5, 321.2-327.2) open up to the drum face (v ~-118.5) |
| M_NorthAdd (+_Front, _FrontBand, _WestParapet) | u 327.8-360.7, v -20.6..0.9; u 330.3-360.7, v 0.7..5.9 | flat 27.79; Forbes band v 3.9-5.9 at 29.25; west parapet 29.4 | 2016 addition; row of 7 square skylights at v ~-7, u ~332-358 (pitch ~3.7 m), not modelled |
| M_Gym | u 343.5-378.5, v -92.0..-49.3 | hip: N z = 12.623 + 0.0008u - 0.3642v, S z = 64.944 - 0.0011u + 0.3680v, W z = -83.228 + 0.3318u - 0.001v, E z = 156.039 - 0.3309u - 0.0008v; flat top 34.9 (u 356.2-365.9, v -80.5..-60.5) | eaves 30.8; Wiegand Gymnasium, grey standing-seam metal |
| M_Gym_Monitor | u 357-365, v -75.2..-62.2 | 35.7 | raised flat monitor on the hip top; RTUs on it reach 36.75 (not modelled) |
| M_Gym_EastBay | u 378.0-380.1, v -74.0..-67.0 | 31.5 | projecting entrance bay, centre of the east (track) wall |
| M_MidEast, _S, M_MechPenthouse(_S), M_MechStack | u 344-375.5, v -114..-92 | 30.1 / 31.9 / 31.8 / 30.25 | service and mechanical blocks between gym and SE block |
| M_SouthEast | u 334.7-388.9, v -146.4..-114.8 | flat z = 29.186 - 0.0064v (29.9-30.1); parapet 30.5 on the north edge not modelled | Rangos / dining block |
| M_SouthEast_Clerestory | same u, v -146.4..-138.0 | north slope z = -29.049 - 0.428v, south z = 75.990 + 0.3101v; ridge 31.87 at v -142.33, south eave 30.64 | long sloped glazed clerestory along the south side (lidar returns drop out on the glass at v ~-142.5) |
| M_EastRotunda (+_Cupola) | centre (385.15, -94.9), r 6.3; cupola r 2.75 | 27.86; cupola 29.7 (lantern 30.07 not modelled) | track-side entrance / stair drum with conical-capped cupola |
| M_ServiceCanopy | u 343.9-348.2, v -47.8..-21.2 | slab 21.85 to z = 60.553 - 0.11u (22.6 west, 22.2 east) | glazed (green-tinted) canopy along the spine's east wall over the service court; floats 4.5 m above the court; outside the OSM outline |
| M_NorthTower (+_Link) | u 304.1-310.6, v -10.5..-5.7; link u 306.2-308.3, v -12.7..-10.4 | 29.3; link 22.8 | flat-topped block north of the north pavilion, outside the OSM outline. Raw points: tight flat cluster at 29.25-29.34 (346 pts). UNCONFIRMED what it is (stair/lift tower or entrance pavilion): facade pass, check Street View from Forbes |

Materials (massing placeholders, facade pass refines): `MAT_BuffBrick` walls, `MAT_RoofMembrane` flat roofs,
`MAT_MetalRoof` gym hip, pavilion gables, rotunda and clerestory, `MAT_MetalPanel` canopy (should become a
`*Glass*` canopy material).

## For the facade pass

- Walls: buff (yellow-tan) brick with cast-stone trim, matching the Hornbostel palette. The west (Cut) elevation of
  the west bar is a classical colonnade/arcade: tall two-storey window bays between pilasters, roughly 19-20 bays
  at ~6 m over v -138..-22 (count them in Street View), with the pedimented pavilions at both ends. Trees stand
  2-5 m in front of it (u 280-288).
- Floors: ground ~17.5. Podium roof 27.8 = two storeys (~5 m). West bar 31.56 = ~14 m. Gym eave 30.8, top 34.9.
  Rotunda rim 34.6 (~17 m). SE block 30.1 (~12.6 m). North addition 27.8, Forbes band 29.25.
- Gym (Wiegand): buff walls with a continuous clerestory window band under the eaves (N, S, E); grey
  standing-seam hip; central projecting east bay with a dark door.
- Rotunda: buff drum ringed by window bays, radial metal fins/louvres in the roof dish; Merson Courtyard entrance
  portal below it on the south side, with the two concave bays.
- SE block: flat roof, the long sloped glazed clerestory runs the full south side (u 334.7-388.9).
- North addition (Forbes Ave): dark glass curtain wall at street level, buff masonry above; 7 skylights in the roof.
- Service court (u 344-378, v -48.5..-20.6, between the gym, spine and north addition): open-air, loading dock and
  parking; the canopy runs along its west side.
- East rotunda: track-side drum with a smaller cupola and conical cap.
- Entrances: Cut side (both pavilions and arcade), Merson Courtyard (south, under the rotunda), Forbes (north
  addition), east rotunda / gym east bay (track side), service court (canopy).

## Lidar verify (src/massing.py as saved)

`node scripts/hero.mjs verify cohon_uc`:
- roof_residual_median_abs 0.05 m, roof_residual_p95_abs 0.362 m, bias -0.01 m (7504 cells): targets met.
- cells_model_only_beyond_1m 0: target met.
- iou_lidar_tolerant 0.9184: below the 0.95 gate. All 1079 lidar-only cells lie OUTSIDE the OSM outline and are
  tree crowns (checked on raw points, `src/classify_cells.py`, plus the Google 3D obliques): west tree row along the
  Cut 456, south belt along the tennis courts 315, east belt by the track 122, Forbes street trees and low shrubs
  (Phi Kappa Theta seating area) 110, Merson Courtyard trees 59. The other 17 are vehicles in the service court and
  low (< 5 m) items. IoU excluding the tree cells: 0.9987.
  Suggested waiver for export: `--accept-iou "all 1079 lidar-only cells are tree crowns outside the OSM outline
  (Cut tree row, south/east belts, Forbes trees, Merson Courtyard); IoU excluding trees 0.999"`.
- Worst roof cells are rooftop units on the gym monitor (36.7 vs 34.94), the rotunda's louvre dish (DSM 33.0 below
  the 34.6 rim) and single edge cells by the mechanical penthouse.

## Uncertainties

- M_NorthTower purpose (see above). It is in the lidar but not in OSM.
- Pavilion roofs: lidar gives gables with level ridges along u and an abrupt west end (pediment). Confirm the
  pediment and the east ends against Street View.
- Rotunda roof: modelled flat at the rim; the real roof is a slightly lower radial fin dish.
- The 27.8 podium is one massing level. Real roof edges have parapets (~0.3-0.6 m) and many rooftop units, which
  are not modelled.
- Architect credits differ slightly between sources (Michael Dennis & Associates with UDA Architects vs Dennis, Clark
  & Associates/TAMS). Cite both as published.

## Facades (pass 2, 2026-12-02)

Script: `src/facades.py` (re-runnable after `massing.py`; reads the block table from massing.py, rebuilds
`COHON_UC_FACADE_{WEST,NORTH,EAST,SOUTH}`, `COHON_UC_ROOFS`, `COHON_UC_DETAIL` and the massing edits, saves the .blend).

Evidence (viewed only, nothing saved): Street View Jun 2013 from the Cut (mid, axis of the central walk) and from the
Merson Courtyard mouth, the track side (gym east wall) and the tennis-court walk (south face); Nov 2017 from the Cut's
north end (north pavilion gable) and two from Forbes Ave (entrance portal, 2016 addition). Renders from the same seven
spots (`render_view.py`, eye 1.6 m above the DEM) compared side by side.

What the views showed and how it is modelled:
- **West (Cut) elevation**: giant-order loggia. 19 two-storey openings at 6.12 m pitch between 1.7 m square piers with
  cast-stone plinths and caps; head 25.2 (F 17.58 + 7.6). Behind them, on the massing wall: shop windows, three glazed
  door sets (bays 5, 10, 15 from the north) and a second-floor window in each bay. Above: a flush upper wall with a
  cast-stone lintel band, pilaster strips, one 3-light attic group per bay (sill 28.1) and a deep dark eave. Piers and
  upper wall stand 0.8 m proud of the lidar line, eave 1.25 m (the Cut tree row covers those cells; verify improved).
- **Pavilion west gables** (both): two broad piers to the eave framing a recessed slot. The slot has an entrance with
  two slim columns at grade, a projecting 4 x 4-light glazed bay (F+5.2..F+10.6) and a small window. Above is a
  closed pediment with a small window and a dark raking eave with a cornice at its base.
- **Merson Courtyard**: two-storey buff wings with green-framed shop windows below and punched windows above, a
  cast-stone belt and coping, and a projecting green-framed bay window on each wing near the courtyard mouth. The
  portal block has a full-height glazed entrance strip, and the drum has its own glazed strip on the axis, a ring of
  small square windows, stone bands and a dark metal cornice.
- **Forbes**: `M_NorthTower` is the dark-grey ENTRANCE PORTAL (resolves the massing uncertainty). It is a 1.3 m canopy
  slab (soffit 28.04, top 29.34) on one square pier at its west end and open below. The massing object was rebuilt so;
  lidar top is unchanged. `M_NorthTower_Link` is the glazed vestibule (doors) with `SIGN_1` "Jared L. Cohon University
  Center" above the doors (z 21.19-21.84). The glass box between the pavilion and the addition (`M_Podium_North` N
  face) is a two-storey curtain wall under the dark `M_Podium_NorthBand` fascia.
- **2016 addition** (Machado Silvetti): black-steel glass box on Forbes, E and W. It has full-height column fins at
  3.8 m, a heavy floor band, a deep roof fascia and a stone plinth. The service-court side has dark panels with tall
  glazed strips. Walls are `MAT_MetalPanelDark`, not buff brick as the massing notes guessed. The seven roof
  skylights were placed from the DSM clusters (u 332.4-359.2, v -7.3, 0.8 m high).
- **Wiegand Gymnasium**: pale blank brick with two tiers of blind recessed panels per 7 m bay, a cast-stone sill belt,
  a clerestory band of 3-light windows at 4.2 m pitch under a 0.7 m dark eave, and the green-framed glazed east entrance
  bay. The gym S and W walls are mostly hidden by lower blocks (exposure < 1 m), so they have no windows.
- **East rotunda**: curved green-framed glazing over a ring of concrete columns, a concrete floor band, a dark eave
  ring, and a conical cap on the cupola.
- **SE block, south face**: grey stone base, nine tall 3 x 5-light green-framed windows at 5.4 m pitch, a stone belt
  at F+8.2, narrow slit windows above and a dark eave. The clerestory's south slope is `MAT_AtriumGlass` with glazing
  bars; its north slope is standing seam.
- Generic buff faces (middle block, SE E/N/W, pavilion N/S, spine, podium): shop and punched rows on a 4.0 m grid,
  only where the wall is exposed, plus a row of punched windows wherever a wall rises above a lower roof (podium 27.8,
  SE 30.1). Belts are at F+5.0 / F+9.5, with coping on flat parapets and a cast-stone plinth at grade.
  McConomy Auditorium is a blank brick box.
- Roofs: standing-seam ribs (0.6 m) on the pavilion gables, gym hips and clerestory; 24 radial fins and a centre cap
  in the rotunda dish; 262 rooftop-unit boxes from DSM cells 0.6-4.5 m above flat roofs (a 4-neighbour is required, so
  isolated tree cells drop out; the skylight row is excluded); 5 steel posts under the service canopy (glass top,
  dark steel edge).

Materials: MAT_BuffBrick, MAT_CastStone, MAT_Concrete, MAT_Glass, MAT_GlassLight, MAT_GlassDark, MAT_AtriumGlass,
MAT_SkylightGlass, MAT_WindowFrameGreen, MAT_MullionDark, MAT_MetalPanelDark, MAT_MetalPanel, MAT_MetalRoof,
MAT_RoofMembrane, MAT_Louvre, MAT_SignPanel (shared names and colours with Doherty / Roberts).

Verify after facades: iou_lidar_tolerant 0.9304 (up from 0.9184, because the loggia and eaves now cover Cut tree-row
cells), roof median 0.05, p95 0.32, bias -0.006, model-only cells beyond 1 m 0, iou_osm 0.9398 (from 0.9533, because
of eaves and the loggia beyond the OSM line). The IoU gate still needs `--accept-iou`, and the remaining lidar-only
cells are the tree belts listed above. Stats: 24,510 triangles, 252 objects, SHADOW 856/3000, COLLIDER 7734/8000
(close to its budget; the kit decimates the upper part).

Open points for review:
- The loggia depth (0.8 m proud) is a compromise: the real loggia is deeper and the real wall may sit inside the
  lidar line under the eave.
- Bay counts were counted roughly from Street View. Loggia 19 is consistent with the massing note (19-20), but not
  counted end to end in one view.
- Window rows on the elevated walls above the podium (middle block, west bar E, SE N) are generic. They were not seen
  at street level.
- Merson portal vs gate piers: Street View shows two brick gate piers with lanterns at the courtyard entry. They are not
  modelled; they are landscape.

## After review (export pass, 2026-12-02)

See REVIEW.md "Fixes after review". The facade notes above are superseded where they conflict:
- The loggia is a 3.1 m deep walk-through arcade. Piers and the upper wall are on u 289.4 and the back wall is at
  u 292.5 (`M_WestBar` is a notched prism).
- The pavilions' long faces have 2.0 m deep arcades.
- The gym S and W walls carry the clerestory: they stand about 3 m above the podium roofs, not less than 1 m.
- The rotunda roof is a parapet ring (r 8.3–10.1) around a louvre well (deck 33.0, seven sawtooth strips).
- The Forbes portal, the podium-north band and the addition's west face are grey stone panels (`MAT_StonePanelGrey`).
- The NW Forbes corner is a black box on columns over a recessed ground floor (`M_NorthAdd_FrontBox`).
- The SE south face has nine tall windows. The clerestory's south slope is metal, with a glazed strip under the ridge
  only.
