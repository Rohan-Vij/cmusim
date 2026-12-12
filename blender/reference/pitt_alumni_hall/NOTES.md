# Alumni Hall (University of Pittsburgh): massing notes (pass 1)

OSM way/154203128, slug `pitt_alumni_hall`, collection `PITT_ALUMNI_HALL`. 4227 Fifth Ave. Built 1914-1915 as the
Pittsburgh Masonic Temple, designed by Benno Janssen (Janssen & Abbott). Pitt bought it in December 1993 and renovated
it from 1998 to 2000. This is **not** a CMU building (`cmu:false`), and it is **not** the CMU hero `alumni_hall`, which is
a different building with its own slug, .blend and manifest.

Published facts (Wikipedia "Alumni Hall (University of Pittsburgh)"):
- Greek Revival temple: base, midsection (giant order), ornamental terra cotta pediment, clay tile roof.
- Steel frame, clad mainly in limestone with terra cotta details. **The rear (NW) elevation is brick.**
- 200 ft along Fifth Ave by 120 ft deep. The lidar gives 61.9 x 37.6 m to the cornice.
- Nine storeys, with two-storey spaces throughout. OSM says `building:levels=4`, which is wrong for the floors and
  gives no usable height. Rooms: Connolly Ballroom on the 1st floor, with a balcony; a 270-seat lecture hall; a
  7th-floor auditorium.
- Three main entrances: Fifth Ave, Lytton Ave and Tennyson Ave.

## Frame and scripts

- Grid G is rotated +43.5 deg CCW from world: `x = u cos - v sin`, `y = u sin + v cos`. u runs along Fifth Ave toward
  the NE (Tennyson Ave). v runs across the block toward the NW (the rear parking lot). At 43.5 deg all four eave lines
  are flat to < 0.2 deg. This is the same grid as the neighbouring PAA (43.45 deg).
- `src/massing.py` is re-runnable. It rebuilds `PITT_ALUMNI_HALL_MASSING`, runs the lidar check and saves. Every number
  in it comes with its measurement in a comment.
- Probes, run from `src/` with plain `python`. They need `src/_pts.npy`, which is the ref.json points saved as an
  (N,3) array.
  - `grid.py TH cell u0 u1 v0 v1 [pct] [dec]` prints a percentile-z grid in G.
  - `fit_edges.py [TH]` gives the eave lines and their slopes per 4 m slice.
  - `lidar_only.py` sorts verify's lidar-only cells by side and by point spread.

## Site

- The SE long side (61.9 m) is the front on Fifth Ave. The SW gable end (37.6 m) faces Lytton Ave and the PAA beyond
  it. The NE gable end faces Tennyson Ave and Clapp Hall. The NW back faces a surface parking lot, with the Courtyard
  Marriott (University Center) beyond, at v >= 572.7.
- The ground is nearly flat. DEM: 8.1-9.1 along Fifth, 7.2-8.4 along Lytton (lowest at the Fifth/Lytton corner),
  8.9-9.7 along Tennyson, 8.6-9.7 at the back.
- Fifth Ave front: a planted terrace runs along the base, with hedges and a row of street trees (crowns 8-9 m high,
  most of the verify lidar-only cells). A central stair climbs to the Fifth Ave door (Google 3D, heading 315).
  Lytton end: stairs and a low walled areaway next to the base near the Fifth corner (Google 3D, heading 45).
  Neither is in the massing; they belong to the facade pass or landscaping.

## Measured lines (grid G)

| element | value | evidence |
|---|---|---|
| eave (cornice / raking cornice outer edge) SW / NE / SE / NW | u -503.04 / u -441.13 / v 518.10 / v 555.70 | roof points z 38-60, p1/p99 per 4 m slice |
| rusticated base face SW / NE / SE / NW | u -502.25 / u -441.85 / v 518.85 / v 554.85 | wall returns z 11-19, p50 per 1 m of z (spread +-0.1) |
| base top (water table / base cornice) | z 20.6; the band at z 20-21 projects ~0.8 m to near the eave line | points z 20-21 spread out to u -503.1 / -441.15, v 518.1 |
| giant order zone face SW / NE / SE / NW | u -501.05 / u -442.90 / v 519.95 / v 553.75 | wall returns z 21-35, p50. These are mostly the wall between the columns. No returns reach the base line, so the column fronts sit within ~0.5 m of this line, or the lidar misses them |
| entablature + cornice | projecting crown z 40.6-42.65. No wall returns between z 35 and 41 | points at z 41-42 sit 0.2-0.4 m inside the eave (NE -441.38, SE 518.48) |
| cornice top / gutter | 42.65, flat for 0.65 m inside the eave | p50 42.62-42.67 at v 518.0-518.75 and 555.0-555.7 |
| gable roof (clay tile, ridge along u) | SE plane z = 0.3885 v - 158.786 (rms 0.03), NW plane z = -0.3937 v + 261.211; ridge v 536.94, z 49.81; 21.5 deg pitch; slopes start at v 518.75 / 555.05 | least squares, u -497..-447 |
| corner acroteria (4) | ~1.5 x 1.1 m, top 44.9-45.0, inset 0.5-1.5 m from the eave corners | points > 0.35 m above the roof planes |
| apex acroteria (2) | SW u -502.65..-501.10, NE u -443.00..-441.40, v 535.3-538.45, top 52.0-52.1 (shaped: p50 50.3) | same |
| raking cornice | does **not** stand above the roof plane between the corners and the apex (no high points at u -503 for v 520-534) | same |
| copper ventilator (NE apex) | u -445.85..-443.55, v 535.70..538.40, top 51.5 | green in Google 3D |
| copper roof boxes, rear slope | W u -499.20..-496.25, E u -447.90..-445.05, v 545.65..548.95, tops 47.80 / 47.85 | green in Google 3D |
| white ridge vents (5) | u -488.3, -481.0, -477.2, -473.4, -463.1 (centres), v 538.9-540.8, tops 49.7-50.2 | white boxes in Google 3D |
| rear annex, W block | u -495.80..-485.20, back v 560.40, flat roof 21.0 | DSM p50 20.99, back p99 |
| rear annex, middle | u -485.20..-460.30, back v 559.80, flat roof 18.45, with curbs / skylights to ~19.4 | p50 18.45 |
| rear annex, E block | u -460.30..-448.60, back v 560.30, flat roof 21.0 | p50 21.00 |

World xy of the eave corners: S (SW x SE) (-721.53, 29.55), E (NE x SE) (-676.62, 72.16), N (NE x NW) (-702.50, 99.44),
W (SW x NW) (-747.41, 56.82). Mid-front of the base on Fifth: (-699.59, 51.40). Ridge ends: SW (-734.50, 43.21),
NE (-689.59, 85.83).

## Massing objects (`PITT_ALUMNI_HALL_MASSING`, 20 objects, 252 tris)

| object | what | z |
|---|---|---|
| `M_Base` | rusticated base, base-face rectangle | ground-1 .. 20.6 |
| `M_Order` | giant-order zone at the order face | 20.3 .. 40.6 |
| `M_CorniceRoof` | cornice band out to the eave lines, plus the gable roof as one prism along u. Its two end faces are the pediments, flush with the eave line for now | 40.6 .. 49.81 |
| `M_Acro_S/W/E/N` | corner acroteria | 42.45 .. 44.9-45.0 |
| `M_Acro_ApexSW/NE` | apex acroteria | 47.3 .. 52.05 |
| `M_Vent_NE`, `M_RoofBox_W/E` | copper ventilator and rear-slope boxes (`MAT_CopperRoof`) | to 51.5 / 47.8 |
| `M_RidgeVent_1..5` | small white vents behind the ridge (`MAT_WhiteMetal`) | to 49.7-50.2 |
| `M_Annex_W/Mid/E` | rear annex, buff brick, dark membrane roofs | ground-1 .. 21.0 / 18.45 / 21.0 |

Materials: `MAT_Limestone` (all temple walls, cornice, pediments, acroteria), `MAT_RoofTileRed` (the two roof slopes,
clay tile per Wikipedia, dull red-brown in Google 3D), `MAT_CopperRoof`, `MAT_WhiteMetal`, `MAT_BuffBrick` and
`MAT_RoofMembraneDark` (rear annex).

## Elevations for the facade pass (Google 3D obliques, 8 headings + top-down, 2026-12-12)

- **Correction to the brief:** the brief mentions an "Ionic portico", but the building has no projecting portico.
  It is a temple-form block. A giant order of engaged columns runs around the Fifth Ave front and both gable ends,
  standing on a tall rusticated base. Each gable end carries a full pediment, with a round medallion in the tympanum
  (visible at both ends). The capitals are too soft in Google 3D to read the order; the brief says Ionic. Confirm in
  Street View before modelling them.
- **Fifth Ave (SE):** about 11-12 engaged columns, with a tall narrow window slot (several storeys of small windows
  stacked) in each bay between them. The base below has a central entrance reached by steps, and small square
  windows. Above the columns: an entablature with a row of small attic windows in the frieze (visible on the Tennyson
  and Lytton ends as square openings just under the cornice), then the deep cornice. Recount the bays in Street View.
- **Gable ends (SW Lytton, NE Tennyson):** about 6-8 engaged columns (the obliques suggest more than 6; recount),
  window slots between them, and a frieze with square attic windows. The pediment has a raking cornice and a
  medallion. In the base, each end has a door near the Fifth Ave corner (Lytton: right of centre seen from Lytton;
  Tennyson: left of centre seen from Tennyson) and rows of small square windows.
- **Rear (NW):** brick (Wikipedia), plainer, with regular punched windows. The order face here is a plain wall at
  v 553.75. The rear annex covers the base, and its walls look buff / tan in Google 3D.
- Floor heights: nine storeys inside, with two-storey rooms. Externally, the base runs ground (8.8) to 20.6, about
  11.8 m, which reads as two tiers of openings. The order runs 20.6 to ~36.5, and the entablature/frieze ~36.5 to 40.6
  (estimate: no wall returns at z 35-41). The cornice is 40.6 to 42.65.
- The roof is clay tile, ridge along Fifth Ave. Copper ventilators and boxes, and small white vents, as in the table.

## Verify (massing only)

`node scripts/hero.mjs verify pitt_alumni_hall`: roof_residual_median_abs 0.141, p95 0.408, bias -0.138,
cells_model_only_beyond_1m 0, iou_lidar_tolerant 0.8831 (gate 0.95 missed), iou_osm 0.897.

Why the IoU misses: `src/lidar_only.py` sorts the 361 lidar-only cells by side:
- SE / Fifth Ave, 230 cells: the street trees and terrace planting in front. Cells are 8.75 m high at p50, with a point
  spread of 0.89 m at p50; Google 3D shows a continuous row of tree crowns.
- NE / Tennyson, 94 cells: trees and shrubs in the planting strip, 3-5 m high, 2-5 m off the eave.
- SW / Lytton, 34 cells: a small tree crown at u -511..-506, v 546-556 (z 13-14), plus low items.
- NW, 3 cells: low walls or cars at the rear corner.

None of these cells is building fabric. Without them, the lidar-only count beyond 1 m is about 0, so the export pass
needs `--accept-iou "street trees on Fifth Ave and Tennyson Ave, lidar cannot separate them from the building outline"`.
The -0.14 m roof bias is the 1 m max-surface DSM on a 21.5-deg slope: a cell's maximum sits up to ~0.2 m above its
centre. The planes themselves fit the raw points to 0.03 m rms, so they were not raised.

## Uncertainties

- Whether the column fronts stand forward of the order face (v 519.95 etc.). The lidar sees mostly the wall.
- Entablature height (no returns at z 35-41), and whether the pediment tympanum is set back from the raking cornice.
  In the massing it is flush with the eave line.
- Rear annex: is it original (1915) or a later addition? Its walls are taken as buff brick.
- The trees east of the NE end and south of the SE front may need `tree_hero_clash` fixes at integration.

## Facades (pass 2)

`src/facades.py` (helpers in `src/geom.py`, copied from the PAA hero) can be re-run. It runs massing.py in-process with three
changes. M_Base and M_Order are inset WT = 0.3 m on all four sides, so the 0.3 m skins rebuild the measured lines exactly
and every opening has a real reveal. M_Base gets a 2.8 x 1.6 m notch for the Fifth Ave vestibule. The gable prism is
shortened by REC = 1.5 m at each end, so the tympana sit in the frieze plane behind the raking cornices. The script then
rebuilds `PITT_ALUMNI_HALL_FACADE_{SE,SW,NE,NW}`, `_ROOFS`, `_WINDOW_DETAIL`, `_TRIM_DETAIL`, `_ROOF_DETAIL` (the last three
have `cm_collide = 0`) and `SIGN_1`, adds box UVs and saves.

There are 8 materials, the limit: the massing six plus `MAT_Glass` and `MAT_DarkBronze`. `MAT_DarkBronze` also stands in
for the wood doors, because a ninth material would break the 8-mesh budget. `hero.mjs stats` gives 48,124 triangles,
collider 15,316 / 16k, shadow 268.

Sources (reference only, nothing saved or traced):
- Street View Oct 2024: Fifth Ave head-on at the stair; Fifth x Lytton corner looking N.
- Street View Sep 2022: Lytton Ave head-on; Tennyson Ave from two positions.
- Street View Nov 2020: the rear lot at the annex door.
- The Dec 2018 user photosphere on the Fifth Ave entrance steps.
- Google 3D from the NW.

### Corrections to the massing notes
- The giant order is **flat pilasters**, not engaged columns. Their capitals are **Ionic**, with volutes clearly visible in
  Street View. There are 12 pilasters on Fifth and on the rear, and 8 on each gable end, with the corners as L-shaped piers.
- The square openings in the frieze are **carved rosette panels**, one per bay, not attic windows.

### Elevations as modelled
- **Bay system:** pilaster width 1.9 m, projecting 0.45 m from the order line. The pitch is 5.114 m on Fifth and the rear
  and 4.557 m on the ends. On each front the two end bays are blind (a moulded panel). The windowed bays are 2-10 on
  Fifth, 2-6 on each end and 3-9 on the rear (Google 3D).
- **Order windows:** a 1.5 m opening at z 24.6-31.8 with three lights and bronze spandrels; the rear has two lights. Each
  has an architrave, sill, hood and apron panel. A 1.0 m pedestal-zone window sits below each one, at z 21.3-22.4.
- **Order trim:**
  - Pedestals from 20.6 to 23.3, then a stylobate cap.
  - Attic bases at 23.7, shafts, and Ionic capitals at 33.8-35.0.
  - An anthemion band between the capitals.
  - Architrave to 36.6, frieze to 39.4 (with the rosette panels), then the bed moulding, dentils and modillions under the
    massing crown, whose soffit at 40.6 reaches the measured eave.
- **Base storey** (smooth ashlar):
  - Plinth to 9.15, then a base moulding.
  - Windows of 1.4 m at z 11.10-13.45, with a sill course under them and a head band at 13.45-13.75 over them.
  - A carved rosette at z 16.0 over every window.
  - A two-step base cornice at 19.85-20.6, projecting 0.75 m (lidar).
  - The window heights are scaled between the lidar landing (9.67) and the base cornice (20.6) in the Lytton head-on
    view: sills are about 1.45 m above the door landings.
- **Pediments:** at both ends, a horizontal cornice under each pediment out to the eave line and raking cornices 1.15 m
  deep. A wreathed medallion (Ø 3.2 m) sits in each tympanum at z 45.85.
- **Roof details:** a ridge roll, eave crown lips, tile ribs every 0.9 m, and louvre bands on the copper ventilator.
- **Rear annex:**
  - The middle block (Street View Nov 2020) has a central wood double door with transom lights, two white metal doors
    with transoms, three windows above them, and flood lights.
  - A raised concrete dock at z 10.1 (lidar points 10.1-10.4) runs u -480.75..-464.75 and v 559.8..566.0. It has a
    3.6 m stair notch (9 risers of 0.187 to the lot at 8.42) and iron railings.
  - The flanking blocks have two rows of windows and parapet copings.

### Entrances (world x, y; sill z)
| entrance | door (base line) | sill | approach modelled |
|---|---|---|---|
| Fifth Ave, main (centre bay) | (-699.51, 51.47); vestibule back wall (-700.62, 52.63) | 9.55 | 4 risers of 0.169 from the terrace walk (DEM 8.87) to a 1.4 m platform, 6.4 m wide; cheek blocks with the two iron lantern stands; a pair of centre rails. Portal: opening 2.8 x 7.25 m, eared architrave, frieze, and a cornice on consoles to 18.7. The vestibule is 1.6 m deep, with the tall wood leaves folded open against its sides, an inner glazed door with sidelights, a grille window and a pendant lantern. Bronze plaque `SIGN_1` "4227 / FIFTH AVE" right of the portal (photosphere). |
| Lytton Ave (SW, 2nd bay from Fifth) | (-727.59, 37.08) | 9.67 (lidar plateau 9.55-9.72) | landing 7.0 x 2.6 m between cheek walls; 10 risers of 0.19 straight out to the sidewalk (foot (-731.65, 33.23), grade 7.77); handrails on both cheeks. Grille transom, wood double door, eared surround, frieze and cornice, two wall lanterns. |
| Tennyson Ave (NE, 2nd bay from Fifth) | (-683.78, 78.66) | 9.60 (DEM 9.55-9.69 at the strip) | landing 4.8 x 2.4 m; 4 risers of 0.129 with 0.45 m treads (foot (-680.84, 81.45), grade 9.08); cheek walls and handrails. Door as on Lytton. |
| Rear annex (NW lot) | (-728.26, 80.64) | 10.10 (dock) | dock stair foot (-732.39, 85.00) at 8.42. Two white service doors 4.6 m either side. |

### Landscape hand-off
- The Fifth Ave lower flight (10 risers) and the walk to the face are already in `data/landscape/cathedral_heinz.json`
  (`alumni_hall_stair`, `alumni_hall_walk`, u -474.7..-469.5). The model's 4-riser upper flight starts where that walk
  meets the base (v 516.4) and is centred on it.
- Fifth Ave terrace: the hedges and lawn slope in front of the base (also in cathedral_heinz).
- Tennyson Ave: the raised planting strip with its low wall and railing along the NE base (DEM 9.5-9.6, u -441.8..-439.5),
  and the lawn / walk from the stair foot (9.08) down to the sidewalk (8.4 at u -434).
- Lytton Ave: the small tree at u -511..-506, v 546-556, and the lamp or tree at the stair foot (lidar 11.7 at u -508).
- Rear lot: the paving and parking around the dock.

### Uncertainties
- **Lytton stair:** the lidar cheek walls fall from 10.2 to 9.44 between u -505.0 and -507.0, which is steeper than the
  modelled 10 x 0.3 m treads. The real stair may be shorter, or turn. The 2022 Street View shows the landing under
  construction.
- **Tennyson stair:** trees hide the ground in the lidar, so the riser count comes from the DEM (only 0.48 m of fall to
  the foot).
- **Fifth Ave upper flight:** the riser count (4) and the platform depth come from the photosphere, which shows about
  4 steps between the lantern blocks.
- **Other estimates:** floor and window heights in the order are scaled from Street View (cornice anchors 40.6 / 42.65,
  base top 20.6). The rear wall is brick per Wikipedia but reads as pale as the stone in imagery, so it is modelled in
  `MAT_Limestone`. Rear base windows are modelled only at the two exposed corners of the base.
- **Rendering:** the Workbench comparison renders show long shadow streaks on the Fifth Ave face. These come from
  render_view's studio light grazing that face, not from the geometry.

### Verify after facades
`node scripts/hero.mjs verify pitt_alumni_hall` gives:
- roof_residual_median_abs 0.150, p95 0.408, bias -0.13
- iou_lidar 0.811, iou_osm 0.892, iou_lidar_tolerant 0.8832 (the massing-only blend gives 0.8832 with the same 367
  lidar-only cells; the brief's 361 came from an earlier run)
- cells_model_only_beyond_1m 0

There is no regression: `src/_diff_cells.py` compares the cell sets, and no lidar-only cell was added or removed, while
the model gained 14 covered cells, all next to lidar cover. The IoU waiver for the trees still applies.

Comparison renders (Workbench, eye 1.6 m above the DEM) are in `renders/facades/`: `fifth.png`, `corner.png`,
`lytton.png`, `tennyson.png`, `door.png`, `rear.png` and `gable.png`. Each matches a Street View position listed above.
