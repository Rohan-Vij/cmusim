# Resnik House: massing notes (for the facade pass)

OSM way/27591352, 5125 Margaret Morrison St. Collection `RESNIK_HOUSE`, massing in `RESNIK_HOUSE_MASSING`
(`src/massing.py`, re-runnable: `blender -b blender/resnik_house.blend --python blender/reference/resnik_house/src/massing.py`).

## Facts

- Residence hall, opened 1990 with West Wing as part of the East Campus Project (with Gesling Stadium and the East
  Campus Garage). Five floors of suites, 150 residents. Ground level holds dining: The Edge Cafe & Market (bar,
  north side), De Fer Coffee & Tea (octagon), and Tartan's Pavilion (separate OSM way, see below).
- Architect: Archipedia credits the East Campus (1987-1990) to Michael Dennis (Dennis, Clark and Associates / TAMS).
  No source names Resnik's architect directly, so treat this attribution as **unconfirmed**.
- Sources (published, for the manifest):
  - https://www.cmu.edu/housing/our-communities/residences/resnik.html (floors, capacity)
  - https://www.cmu.edu/cmnews/020107/020107_res.html (Resnik + West Wing opened 1990)
  - https://www.cmu.edu/cdfd/about/greenaway.html (1990 East Campus Project: Resnik, West Wing, Gesling, garage)
  - https://sah-archipedia.org/buildings/PA-01-AL43 (East Campus, Michael Dennis, 1987-1990)
- Google Maps 3D obliques were surveyed from 8 headings plus top-down (Dec 2026) as reference only.

## Frame

Grid G: TH = -15.9 deg. u = x cos + y sin runs along the bar (ESE), v = -x sin + y cos runs across it (NNE, toward the
stadium). x = u cos - v sin, y = u sin + v cos. All numbers below are in G unless marked "world". Ground (DEM) is
16.6-17.2 all round (median 16.97); the stadium side drops to ~15 beyond v -117. The tools in `src/` (zgrid.py,
prof.py, lidar_probe.py with TH=-15.9, iou_dump.py, iou_cells.py) read `src/_pts.npy` (cache of the ref.json points).

## Volumes (object: extent, heights)

| object | plan (G) | heights | notes |
|---|---|---|---|
| `M_Bar` | u 489.9-533.25, v -146.95..-132.6 | flat roof 33.15 | 5 storeys of rooms; flat membrane roof with no ledge on the long faces; S face wall returns p50 v -146.8, N face -132.55 |
| `M_BarWestLedge` | u 489.2-489.95, v -146.95..-139.15 | 30.45 | the bar's west end wall stops at the cornice ledge; top storey set back 0.7 m |
| `M_PavW_Base` | u 486.6-496.0, v -139.2..-126.6 | 30.45 | west pavilion outer walls to the ledge (protrudes north of the bar, 6 m) |
| `M_PavW_Upper` | u 487.6-495.2, v -139.2..-127.5 | eaves 34.45, hip ridge 35.45 at u 491.4, v -135.5..-131.2 | hip roof, grey metal |
| `M_Wing_Base` | u 532.3-541.6, v -136.8..-117.8 | 30.45 | north wing (runs north from the bar toward the stadium) |
| `M_Wing_Upper` | u 533.3-540.4, v -136.8..-119.1 | eaves 33.45, ridge 34.38 at u 536.85 | gable roof, ridge along v; gable end faces north (stadium) |
| `M_Connector` | u 533.25-540.4, v -142.8..-136.8 | flat 33.15 | flat roof between bar, wing and octagon |
| `M_Oct_Base` | octagon, centre (548.5, -139.8), apothem 10.0, flats face +-u/+-v | 30.45 | east pavilion, outer walls to the ledge |
| `M_Oct_Upper` | octagon apothem 8.3 | eaves 33.35; hip roof z = 33.35 + 0.27 (8.3 - r); lantern apothem 2.0, walls to 35.60, cap apex 36.15 | octagonal hip roof (grey metal) with an octagonal skylight lantern (Google 3D: glazed, radial mullions) |
| `M_PavNE_*` (4) | u 542.2-554.8, v -130.5..-117.6, NE notch u > 552.5 north of v -120.1 | cross gable, both ridges 24.9 crossing at (548.5, -124.0), slope 0.38, eaves ~22.4-22.5 | low (about 2 storeys) NE pavilion north of the octagon; its east third is under tree crowns |
| `M_RoundTower` | D plan: u 533.3-540.0 from v -142.8, south half-disc centre (536.65, -147.85) r 3.35 | 27.6 (deck 27.3, parapet 27.9-28.0) | round stair tower on the south face, in the recess between bar and octagon; glazed drum (Google 3D) |
| `M_RT_Beam`, `M_RT_PostW/E` | beam u 534.5-540.0, v -147.6..-146.4 at 30.3-30.8; posts 1 x 1 m at u 535.0-536.0 / 538.0-539.0, v -146.3..-145.3, to 34.95 | | steel frame above the drum (square frame in the top-down view). The posts may be flues: **uncertain** |
| `M_RTU_1` | u 492.5-495.0, v -143.5..-142.0 | 34.45 | the only rooftop unit over 0.4 m on the bar; the other bar-roof bumps are small vents (u 501.5-502, v -141..-140 at 34.05) |

World anchors: bar SW corner (430.9, -275.5), SE (472.6, -287.4), NW (434.8, -261.7), NE (476.5, -273.6); west pavilion
centre (436.1, -262.8); wing north end (484.0, -260.4); octagon centre (489.2, -284.7); round tower centre
(475.6, -289.2); NE pavilion centre (493.5, -269.5).

## Elevations and materials (Google 3D, for the facade pass to confirm with Street View)

- **Brick everywhere**: buff/tan brick (`MAT_BuffBrick`), matching West Wing next door. Lighter cast-stone or
  precast bands and a cornice at the 30.45 ledge on the pavilions, wing and octagon. Check Street View for a
  darker brick base course.
- **Roofs**: light grey standing-seam metal on all hip and gable roofs (`MAT_MetalRoof`), light grey membrane on
  the bar and connector (`MAT_RoofMembrane`). The octagon lantern is glazed (use a `*Glass*` / `*Skylight*`
  material in the facade pass; massing keeps it opaque `MAT_MetalPanel` for the shadow proxy).
- **Floors**: 5 floors of rooms from about 17.0 (grade) to the 33.15 bar roof is 16.2 m, so about 3.2 m per
  floor. On the pavilions, wing and octagon the ledge at 30.45 sits under the top storey, which is set back
  0.7-1.9 m, with eaves at 33.35-34.45. That top storey has its own row of windows above the cornice in Google 3D.
  Ground floor dining may be taller; confirm with Street View.
- **South (v -147, toward Donner House / the walk)**: long punched-window bar facing a tree-lined walkway. Windows
  are evenly spaced single/paired openings on every floor (roughly 16-18 bays over 43 m, so **count them in Street
  View**). The glazed round tower sits at u 533-540. The octagon's south faces have tall narrow vertical glazing strips.
- **North (v -132.6)**: Tartan's Pavilion's lean-to roof covers the ground level from u 495 to 532.5 (not part of
  this model). Five storeys of windows show above it, and the west pavilion and wing gable end carry vertical
  glazed strips (stair windows).
- **East / octagon**: De Fer Coffee entrance faces the plaza with the compass-rose paving to the SE (world about
  (500, -300)). Each octagon face has a vertical glazed bay.
- **West pavilion**: faces West Wing across a 9 m gap with trees (West Wing ends at u 477). It has a hip roof and
  corner-quoin-like massing.

## Lidar check (blender/reference/resnik_house/hero/verify.json)

- roof_residual_median_abs 0.07 m, p95 0.247 m, bias -0.07; cells_model_only_beyond_1m 0; model max 36.1 vs DSM
  36.2.
- iou_lidar_tolerant **0.773**, below the 0.95 gate. All 481 lidar-only cells are outside the building
  (`src/iou_dump.py` then `src/iou_cells.py`):
  - 223 are **Tartan's Pavilion** (OSM way/1000419332, the one-storey dining pavilion against the bar's north wall,
    roof 20-22 m), which lies in the 6 m verify buffer.
  - 169 are rough tree crowns.
  - 76 are the row of small round-crowned trees along the south walk (3-5 m tall, v -148..-153).
  - 2 are Gesling Stadium light masts (z 36-38).
  - 3 are edge smear.
  - 8 are stragglers, all trees at the west pavilion SW corner and east of the NE pavilion, plus one mast.
  - Tolerant IoU without Tartan's Pavilion and the trees is **0.992**; without every class it is 0.995. The export
    pass should run verify with `--accept-iou "<reason>"` citing this split.
- Open decision for export/manifest: Tartan's Pavilion stays a separate procedural building. It is physically
  attached, so a later pass could model it into this hero and pass `--hide way/1000419332`. Its roof is a curved
  lean-to rising from about 20.1 at the north eave to 21.8 against the bar (section `sec_u512.png`).

## Uncertainties

- The steep band between the 30.45 ledge and the 33.35-34.45 eaves is modelled as a vertical set-back storey.
  The lidar sees few returns on it, so it could be a steep mansard. Check in Street View.
- The two 35 m posts on the round tower: flues vs frame posts.
- NE pavilion height and storey count. The east third is under trees, so the east wall (u 554.8) follows OSM.
- Architect attribution (see Facts).

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/resnik_house.blend --python blender/reference/resnik_house/src/facades.py` re-execs
massing.py (no save), rebuilds `RESNIK_HOUSE_FACADE_{S,N,E,W}`, `RESNIK_HOUSE_ROOFS` and `RESNIK_HOUSE_TRIM_DETAIL`
(all `cm_collide = 0` detail), adds box UVs, runs the lidar check and saves. The massing is never edited: every wall gets
a brick skin 0.15 m proud of its massing face with recessed openings (glass 0.04 m proud of the massing, 0.11 m reveals).

### Evidence (viewed only, nothing saved)

- Street View Jun 2013, south walk (u 508.7, v -151.6), looking N. Ground floor: tall white French windows (2 leaves +
  transom) in cast-stone surrounds over a light base course. Above: a cast-stone string course, then punched windows
  with white frames, stone sills and lintels on floors 2-4.
- Street View Nov 2017, SE plaza (octagon SE face) and the cafe pano (u 537, v -156). Octagon: tall white-gridded
  glazed bays above the string course, thin stone floor bands on the brick piers, a white double door + transom on SE
  (De Fer Coffee) and narrow French windows on the other faces. Round tower = cafe entrance: a glazed drum (white
  grid) over a columned porch with recessed doors, under a grey curved fascia with red script **"Café"** and small
  "Carnegie Mellon ..." lettering. The sign is from 2017 imagery and may have been renamed since.
- Google 3D (Dec 2026) obliques at headings 16 / 196 / 280 / 330 / 75.

### Answers to the massing pass's open questions

- **Band between the ledge and the eaves:** a vertical set-back top storey with paired windows (N and W obliques),
  not a mansard. Modelled that way.
- **Bay count:** 9 window bays on both long faces of the bar, axes u = 500.10 + 3.875 k. The middle bay (u 515.6) is
  a triple on floors 2-4. The top floor has wide 3-lite windows on the same axes. The south face's west bay
  (u 490-497.6) carries a full-height stair curtain (u 492.5-496.1) over a door.
- **Storeys:** 5 floors in all, dining at ground level: ground 17.35-21.3, string course 21.3-21.6, floor lines 21.6 /
  24.55 / 27.5, cornice band 30.05-30.45 (the ledge level), top floor 30.45-33.15.
- **NE pavilion:** one tall dining storey of French windows under the cross gable (eaves 22.5). No upper windows were
  seen; the east third is in trees.
- **Round-tower posts:** still uncertain. In the 2017 pano they look like light-grey stacks above the drum. Kept as
  massing boxes.

### What is modelled

- **Bar S:** 9 French windows and 9 x 3 punched windows (the middle bay triple), plus 9 top-floor 3-lite windows.
  Also the west-bay stair curtain (4 x 8 grid), a door, base course, string course, cornice band and a metal coping.
- **Bar N:** the same 9 bays on floors 2-4 and the top floor. The ground floor is plain brick, because Tartan's
  Pavilion (way/1000419332, roof 20.1-21.8) covers u 496.6-532.5 and stays procedural.
- **Bar W above the ledge, ledge wall, bar E end and connector S above the round tower:** punched and top windows.
- **West pavilion:**
  - N face: stair curtain + door.
  - W face (toward West Wing): 2 window columns, a door and a French window.
  - E face: 1 window column over Tartan's Pavilion.
  - Set-back hip-roofed storey: paired windows N and W, one window E, white eave fascia.
- **North wing:**
  - N gable end: stair curtain + door, and 2 windows in the gabled top storey.
  - W and E faces: 3 window columns (v -121.2 / -125.2 / -129.2). On the E face only floors 3-4, which show above
    the NE pavilion roof.
- **Octagon:**
  - NE / E / SE / S / SW faces: 3.3 m glazed bays (4 x 7 grid, white surround) over a French window, and over the
    De Fer door on SE.
  - N face: floor 3-4 windows above the NE pavilion roof.
  - Every pier: floor bands. Every base face: the ledge cornice.
  - Drum: a 3-lite group + 2 narrow lights per face (all but W), white eave.
  - Lantern: glass on its walls and cap, white posts and radial ribs.
- **NE pavilion:** 3 French windows on N, 2 on E. Gable-end brick fills follow the cross-gable roof line under a
  white rake fascia.
- **Round tower:**
  - 12 facets: porch glazing with a transom, 4 cast-stone columns, the grey fascia band with soffit, a glazed drum
    (5 white transoms, mullion per facet), and a cast-stone parapet to 28.0 (lidar 27.9-28.0).
  - `SIGN_1` "Café" on the fascia at the south apex.
- **Roofs:** standing seams at 0.55 m on the west pavilion hip, the wing gable and the octagon hip, with ridge and hip
  caps. On the bar: 18 small exhaust vents in two rows on the bay axes, plus the 34.05 vent (lidar).
- **Materials (7):** MAT_BuffBrick (now the shared pale value 0.80/0.72/0.56), MAT_CastStone, MAT_Glass,
  MAT_WhiteMetal, MAT_MetalPanel, MAT_MetalRoof, MAT_RoofMembrane. These are the campus-shared names and colours.

### Checks

- `hero.mjs stats`: ok. 15,615 triangles, 7 materials, shadow proxy 342, collider 9,895, 1 sign.
- `hero.mjs verify`: no regression.
  - Roof residual: median 0.07, p95 0.247, bias -0.07.
  - cells_model_only_beyond_1m: 0.
  - iou_lidar_tolerant: 0.794, up from 0.773 because the skins and cornices fill the wall-edge cells. It still misses
    the gate for Tartan's Pavilion + trees, as in the massing notes, so export needs `--accept-iou`.
  - iou_osm 0.9006. model_max_z 36.22 (lantern rib) vs DSM max 36.2.
- **Renders** (`renders/fac_*.png`, EEVEE, eye 1.6 m over the DEM at the Street View spots): `fac_swalk` (2013
  south-walk pano), `fac_tower` (2017 cafe pano), `fac_plaza` (2017 SE plaza pano), and an aerial `fac_aerial_s`.
  The bay rhythm, the French-window / punched-window / top-floor rows, the bands, the octagon bays and door, and the
  cafe drum all match the imagery.

### Left for review / export

- The ground-floor brick panels between the bar's French windows (patterned brick in the 2013 pano) are not modelled.
- The porch of the round tower is glazing on the massing face with free-standing columns. The real doors are recessed
  behind the columns, but the massing drum is solid and cannot be cut here.
- Downspouts and wall lamps are not modelled.
