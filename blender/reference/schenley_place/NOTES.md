# Schenley Place (`schenley_place`, OSM way/313512143): massing notes for the facade pass

Office building at 4420 Bayard Street, Oakland, on the block between Bayard St (NW), Ruskin Ave (SW), the
Information Sciences Bldg (SE, across a service gap) and First Baptist Church (NE). **Not CMU (cmu:false).**
Seven storeys, about 105,000 sf. Floors 1-3 have ~20,200 sf plates and floors 4-7 ~13,583 sf. There are 2.5 levels
of integral parking underground, with direct elevator access. Clear heights are 8.75-9 ft. Listings give 2015 as the
year built. Architect not found.
Sources: CBRE listing (cbre.com, "Schenley Place 4420 Bayard Street"), CityFeet / Showcase listings (year built), OSM tags
(`building:levels=7`, `building:colour=beige`, `roof:shape=flat`, website elmhurstgroup.com/schenley-place). Visual
reference: Google Maps 3D obliques at headings 46/136/226/316 and the top-down view, and Street View on Bayard St
(Nov 2024) and Ruskin Ave (Aug 2021). These are reference only and nothing was saved.

## Frame

Grid G is rotated +43.8 deg from world: `x = u cos - v sin`, `y = u sin + v cos`. u runs NE (Ruskin Ave -> church)
and v runs NW (ISB -> Bayard St). All four roof edges hold to +-0.15 m in this frame (`src/edge_slices.py`).
`src/massing.py` has `G()` / `rectG()`, and every number below is in G unless it is marked world.

| Line | G | Measured |
|---|---|---|
| SW wall (Ruskin Ave) | u = -325.80 | outermost returns -325.74..-326.00 per 3 m slice |
| NE wall (church side) | u = -284.20 | -284.02..-284.26 |
| SE wall (ISB side) | v = 630.85 | 630.78..630.98 |
| tower NW wall (over the base roof) | v = 663.55 | 663.32..663.79 |
| base NW wall (Bayard St) | v = 678.60 | 678.45..678.76 |
| corner notches (Bayard St end) | u -324.0 / -286.3, from v 675.5 | u/v profiles at v 676-679 |

World corners: S (-671.79, 229.82), E (-641.76, 258.62), base N (-674.81, 293.08), base W (-704.84, 264.29);
tower NW corners: NE side (-664.40, 282.22), SW side (-694.42, 253.42).
The OSM outline is a pentagon that overshoots the real walls by up to 4 m on Bayard St and 1.6 m on Ruskin Ave. The
model follows the lidar.

## Volumes (`SCHENLEY_PLACE_MASSING`, 40 objects, 496 tris)

- `M_Tower`: full width (41.6 m), v 630.85..663.55, roof deck **45.45**, with the `M_Tower_Parapet*` ring 0.60 m
  wide to **46.75** on all four sides.
- `M_Base`: v 663.55..678.60, roof deck **28.80** (drains to the middle, 28.70-28.85). Side parapets 0.5 m wide
  to **30.02**; the Bayard St parapet (`M_Base_ParapetNW`, 0.65 m) to **30.35**.
- `M_CornerW` / `M_CornerE`: the two Bayard St corners (1.8 x 3.1 m and 2.1 x 3.1 m) are **one storey**. Parapet
  21.62 round a deck at 20.83 (modelled as a closed box to 21.62). In Street View the end bays of the Bayard face
  are lower than the three-storey centre: ground-floor windows only.
- Base roof: six small condensing units (`M_BaseUnit_*`, top 29.90, in two rows of three at u -309.3..-301.8,
  v 671.3..676.3) and a low pipe run (`M_BasePipe`, v 670.3..670.9, 30.35).
- Tower roof, mechanical penthouse (`M_PH_*`, `MAT_MetalPanel`, C-shaped): W leg u -322.0..-317.85 and E leg
  -292.5..-288.3, both v 635.9..653.2 at **49.02**. Centre block u -315.6..-303.3, v 643.9..654.9 at **48.93**, with
  a 49.62 vent. North band at 47.78 (v 655..659.4) with steps at 47.33 off the leg ends, and a **49.0 screen wall**
  (`M_PH_Screen`, v 659.4..660.0) along its NW edge. Exhaust units 49.33 on the S ends of the legs, equipment
  boxes 47.3-48.5, and duct runs at 48.6. In Google 3D the penthouse reads as light grey metal / louvre panels and
  the deck as white membrane.

## Ground, floors

- Grade on Bayard St is 16.1-16.2 along the whole NW face. The SW side slopes from 15.5 (Bayard end) to 13.5 (SE
  end), the SE side is level at ~13.3, and the NE side runs from 16.2 (Bayard half) to 14.5 (SE end) (DEM).
- Floor-to-floor is ~4.15 m. Lobby floor ~16.3 (Bayard St entrance, about level with the sidewalk). Floor levels:
  16.3, 20.45, 24.6 | base roof 28.8 = floor 4 level | 32.9, 37.05, 41.2 | roof 45.45. On the SE / Ruskin SE end the
  ground storey is taller (grade 13.3-13.5): the garage level is exposed there.

## Elevations (for the facade pass)

- **NW / Bayard St, main entrance.** Three-storey base in light grey-beige precast / cast stone panels (scored
  in a large ashlar pattern). The **main entrance** is near the middle of the face (centre about u -304, world
  (-689.1, 279.4); +-2 m): a recessed doorway between two stone piers with **"SCHENLEY PLACE"** cut / raised in the
  panel band over the door (real letters, so use a `SIGN_` panel with that text). Above it is a tall glazed bay of
  three narrow vertical window strips over floors 2-3. Punched windows in pairs either side, and a flat stone
  parapet. The one-storey corner pieces hold ground-floor windows only. Planters and a low wall line the
  entrance forecourt (landscape, not the model). The tower's NW face rises behind, set back 15 m, with the same
  central vertical glass bay continued up and a light top band / cornice.
- **SW / Ruskin Ave.** Base end (v 663.5..678.6) in the light precast like Bayard St. The tower (v 630.85..663.55)
  is **tan / buff brick** (`MAT_BuffBrick`) over a precast base course about one storey tall. Punched windows
  (single, roughly square, in a regular grid of ~9-10 columns) with precast sills. A **tall glazed stair /
  curtain-wall slot** (~2 m wide, full height, above the base roof up to the tower top) sits at the base/tower
  junction, about v 661-663.5, world about (-693.4, 252.3). At the SE end (v ~631-640) the street level has the
  **garage entrance**: two brick-lined vehicle bays about 1 m deep with yellow corner guards, a light grey service door with a vision lite and transom NW of them, and plain brick with a small sign plate between the SE bay and the corner (no louvre; the review checked the 167 Ruskin Ave pano).
- **SE / ISB side.** Buff brick with punched windows (about 10-11 columns) on 7 floors plus the exposed garage
  level. Mostly hidden from public view behind the ISB.
- **NE / church side.** Tower in buff brick with punched windows (~8-10 columns visible in the oblique). The base
  end is light precast with windows on 3 floors.
- **Roof.** Tower parapet coping is light precast (reads as a white frame from above). The deck is white membrane.
  The base roof deck is mid-grey membrane in the top-down view; the model uses `MAT_RoofMembrane` for both, and the
  facade pass may darken the base roof.

## Uncertainties

- Window column counts and the exact entrance bay position are from obliques and Street View, not measured. Count
  them again in Street View before modelling.
- The corner-piece decks (20.83) are inside their 21.62 parapets. The massing closes them to the parapet top.
- The penthouse's north band is louvred screens around equipment, not an enclosed room (the 49.0 returns form a
  thin line along its NW edge). The massing keeps it closed for the shadow proxy.
- The base roof equipment is approximate (units 1-1.2 m tall). Google 3D shows about 10 small units.

## Lidar check (`node scripts/hero.mjs verify schenley_place`)

Roof residual: median 0.03 m, p95 0.19 m, bias +0.02, cells_model_only_beyond_1m = 0. The `iou_lidar_tolerant` of
0.854 misses the gate and the target only because of the 6 m buffer round the oversized OSM outline. All 362
lidar-only cells lie outside the walls (`src/iou_audit.py`, checked against raw points):

- Ruskin Ave street trees: 135 cells, point spread ~2.9 m per cell.
- Bayard St street trees: 111 cells.
- Trees in the gap to First Baptist Church: 65 cells, domed crowns 20-24, with an empty 0.5 m strip at the wall.
- Information Sciences Bldg wall and trees across the SE gap: 46 cells.

The building-only tolerant IoU is **0.985**. Verify passes with `--accept-iou` (reason recorded in verify.json); the
export pass must pass the same waiver again.

## Scripts

`src/massing.py` (re-runnable, rebuilds the collection, verifies, saves), `src/lidar_probe.py` (dumps `_pts.npy`),
`src/fit_edges.py`, `src/edge_slices.py`, `src/profile.py` (strip profiles), `src/ascii_roof.py`, `src/roof_blobs.py`,
`src/roof_png.py`, `src/rect_stats.py`, `src/iou_audit.py`, `src/topview.py`. Renders: `renders/roof_main.png`,
`renders/roof_low.png`, `renders/lidar_top.png`, `renders/massing_nw.png`, `renders/massing_se.png`.

## Entrances

Sills are sampled from `REF_terrain` (the DEM) at the doorway. World coordinates are given on the wall line.

| Entrance | Faces | World (x, y) | Sill | Model |
|---|---|---|---|---|
| Main entrance, 4420 Bayard St | Bayard St sidewalk (NW) | wall line (-689.93, 278.58); storefront (-688.76, 277.35) | 16.35 (sidewalk 16.15-16.30) | Recess 6.8 m wide, 2.0 m deep, head 19.60. Glazed storefront 1.7 m back: a double door (2.1 m) on the axis, two sidelights each side, transom 18.70-18.80, door pulls, three soffit downlights. "SCHENLEY PLACE" raised letters on the band over it (`SIGN_1`, 19.95-20.55). The two "4420" pylons (0.8 x 0.8 m, top 19.3, lamp on top; `SIGN_2` / `SIGN_3`) stand at +-4.6 m, (-686.89, 282.05) and (-693.53, 275.68). |
| Garage entrance (2 roll-up doors) | Ruskin Ave (SW), SE end | NW door (-677.91, 236.21), SE door (-675.42, 233.61) | 13.69 / 13.63 | Two brick-lined bays 3.0 x 2.6 m, 0.95 m deep (massing notched below 16.60), brown roll-up leaves at the back with slat ribs, a soffit downlight in each, pipe bollards at the jambs (grey here, yellow in reality: 8-material budget). A small sign plate (`SIGN_4`, "(garage sign, illegible)") sits between the SE bay and the S corner. |
| Service door | Ruskin Ave (SW) | (-680.13, 238.52) | 13.83 | Light grey steel door (`MAT_MetalPanel`) 1.0 x 2.2 m with a vision lite and a glazed transom to +2.75, lever handle, NW of the garage bays. |

No other public entrances could be seen. The NE (church) and SE (ISB) sides are hidden in Street View, so any exit doors
there are unverified and not modelled.

## Landscape hand-off

- **Bayard St forecourt:** the model only includes a 3.0 m paved apron in front of the entrance recess (6.8 m wide,
  16.35 at the wall falling to grade+0.03 at its street edge; outer edge centre about (-692.01, 280.74)). The landscape
  layer should add the large round planters with shrubs on each side of the walk, the low precast planter walls along
  the whole Bayard St front (about 0.5 m tall, 1-3 m out from the wall), the planting beds, and the street trees.
- **Ruskin Ave:** a planted strip with a row of street trees runs between the sidewalk and the building, with a gravel /
  stone mulch edge. The concrete drive from Ruskin Ave runs to the two garage doors at about (-676.5, 234.9), with a
  curb and a gravel bed on its SE side.
- **NE gap to First Baptist Church and the SE service gap to the ISB:** paving or lawn, not seen.

## Facades (`src/facades.py`, re-runnable; re-execs massing.py, rebuilds the facade collections, saves)

- **Massing edits:** `M_Tower` / `M_Base` are replaced by `M_TowerLow` / `M_TowerUp` / `M_BaseLow` / `M_BaseUp`, inset
  0.45 m behind every exterior wall line. `M_BaseLow` has the 2.0 m entrance recess cut out. The corner pieces are
  inset under a full-size 0.3 m top slab (`M_Corner*_Top`). The massing is still a closed shadow source (576 tris).
- **Wall planes:** the walls sit on the measured lines and are tiled around every opening, with full-depth reveals back
  to the inset massing. Glass sits 0.15 m behind the wall face, so the massing is 0.30 m behind every pane.
  - Tower: `MAT_BuffBrick`. Street View at the garage end shows brick running down to grade, so there is no light
    water table.
  - Base: `MAT_CastStone`.
- **Proud cast-stone rings:**
  - floor-2 band course 20.95-21.40 round the whole plan (Street View: one band across the base and the tower);
  - tower cornice 44.95-45.45 (0.30 out), over a flush frieze from 44.50;
  - base cornice 29.40-29.95 (0.35 out), with end caps where it meets the tower walls;
  - parapet coping lips on the tower and base, and corner-piece copings.
- **Windows (295):**
  - Floors: 16.30 / 20.45 / 24.60 / 28.80 / 32.95 / 37.10 / 41.25.
  - Tower: two-light windows 1.65 m wide, sill at floor + 1.00, head at floor + 3.10, with precast sills.
    - SW (Ruskin): 9 columns on a 3.25 m module (v 632.65..658.65). Floor 1 is left out at the garage end
      (the 4 SE columns).
    - NE (church side): 9 columns at the same module. Hidden in Street View; mirrored from SW.
    - SE (ISB side): 12 columns at 3.30 m.
    - NW, over the base roof: 13 columns. The outer ten are at 3.20 m. The central three are a continuous glazed
      bay (1.30 m strips at 0 / +-2.90 m) over floors 4-7, with spandrel-glass panels at the floor lines.
  - Stair slot on Ruskin at the base/tower junction: 2.1 m wide, 21.45-31.20, transoms every 1.6 m. Street View
    shows it over floors 2-3 next to the base cornice; its top is EST.
  - Bayard St base (Street View head-on, scaled from the 37.7 m face), centred on u -305.15:
    - Side columns at +-6.4 / 9.8 / 13.2 / 16.6 m. Ground windows 2.4 m wide, three lights (16.85-19.60, transom
      19.00). Floors 2-3 windows 1.75 m wide, two lights (21.45-23.75, 25.65-27.95).
    - Centre: three 1.6 m glazed strips (0 / +-3.0 m) running 21.45-28.05 continuously, with a spandrel at
      23.95-25.50 and a precast ledge above at 28.25-28.55.
  - Base side faces (Ruskin / church): two 2.5 m windows per floor at 4.05 / 9.30 m from the Bayard end.
  - Notch returns over the corner pieces: one 1.3 m window on floors 2-3.
  - Corner pieces: one ground-floor window on their side-street faces.
- **Materials (8):** MAT_BuffBrick, MAT_CastStone, MAT_RoofMembrane, MAT_MetalPanel, MAT_Glass, MAT_SpandrelGlass,
  MAT_MullionSilver (window frames read light / white in Street View), MAT_MetalPanelDark (garage doors, service door,
  louvre). The base-roof deck stays MAT_RoofMembrane: a darker membrane would be a 9th material.
- **Roof:** louvre slats (9 rows, 45.85-48.73) on the outer long faces and S ends of the penthouse legs, cap flashings on
  the legs and the centre block, and a roof hatch near the S parapet (EST).
- **Collisions:** frames, sills, slats, lamps and signs are `cm_collide = 0` (`*_DETAIL`). Walls, glass, the storefront,
  the garage-door panels, bollards, pylons and the apron collide. The recess floor is level at 16.35, and the apron's
  street edge is a 0.03-0.15 m lip, so there are no risers.
- **Uncertain / EST:** the column counts on the hidden NE / SE faces; the garage-door, louvre and service-door
  positions (about +-1 m); the stair-slot top; the corner-piece Bayard returns, left plain because trees hide them.
  Ashlar joint lines in the precast are not modelled.
- **Check renders** (WORKBENCH, eye 1.6 m above `REF_terrain` at the Street View pano positions): `renders/fac_bayard.png`
  (head-on, matches the 4+3+4 rhythm, recess, pylons and band), `renders/fac_bayard_obl.png`, `renders/fac_ruskin.png`
  (base end, notch, stair slot, tower module), `renders/fac_garage.png` (garage end), and the aerials
  `renders/fac_air_w.png` and `renders/fac_air_e.png`.
- **Lidar check after the facades:** median 0.03 m, p95 0.21 m, bias +0.03, model-only cells 0, iou_lidar_tolerant 0.8587
  (0.8544 before; passes only with the same `--accept-iou` waiver). 16,458 triangles; shadow 576, collider 10,901.

## Export pass changes (after REVIEW.md)

- Tower string course 41.85-42.25 (0.08 proud, cast stone) on all four faces, broken by the three NW glazed strips. It is
  the floor-7 windows' sill, so floor 7 has no separate precast sills.
- The invented Ruskin louvre is gone; plain brick with a small `SIGN_4` plate (text is a note: not legible).
- Bayard St parapet: 30.02 at the ends, 30.40 over the centre bay u -310.7..-299.6 (`M_Base_ParapetNW_W/C/E`), with the
  coping lip stepping up with it. The centre bay is not modelled proud of the wall (not measured).
- Stair slots: Ruskin slot widened to s 0.20..2.95 (v 663.35..660.6) with 3 pane columns; its twin added on the NE tower face
  at v 660.6..663.4, z 21.45-31.20 (**EST**, from the Google 3D oblique at heading 226 only).
- Ruskin tower floor-1 windows (the 5 NW columns): sill 17.00, head 20.30, two transoms (2 x 3 panes).
- Garage bays 0.95 m deep with brick jambs, soffit and floor (`M_TowerLow0` below 16.60 is notched; `M_TowerLow` above).
  Service door is `MAT_MetalPanel` with a glass lite and a glazed transom.
- Base-roof plant: the lidar row at v 670.5-671.0 is continuous 30.0-30.4 from u -313 to -288.5 (`src/ascii_roof.py -316 -286
  668 678.5 0.5 28.9`), so `M_BasePipe` stays a single bar, lengthened to u -313.0. The unit block has a 4th column, so there are
  now 2 rows x 4 units (`M_BaseUnit_S1..4 / N1..4`).
- `MAT_BuffBrick` darkened to (0.70, 0.55, 0.38).
- Z-fighting: window sills start at the wall line (w 0), so their tops no longer overlap the reveal floors. Corner parapets are
  trimmed to the side parapets' inner faces.
