# Forbes Beeler Apartments (`forbes_beeler_apartments`, OSM way/1203786280)

Massing pass notes for the facade pass. Script: `src/massing.py` (re-runnable, rebuilds
`FORBES_BEELER_APARTMENTS_MASSING`, runs the lidar check, saves). Analysis helpers in `src/`: `grid.py` (coded height
grid in the building frame), `fit.py edge` (per-slice edge extremes), `zstat.py` (z percentiles in a box), `prof.py`
(z profile along u or v), `iou_cells.py` (runs verify in Blender and maps / classifies the disagreement cells).
`_pts.npy` is the ref.json point cloud.

## Lidar vs reality

The building opened in 2023 (CMU CDFD) and the lidar is USGS 3DEP Apr-May 2024, so the lidar shows the finished
building. Google 3D obliques (Dec 2026, 8 headings + top-down) match the lidar massing in every part (bar, core with
rooftop well, hipped east block, raised market corner, low lobby / porch). Nothing was built from imagery alone.

OSM: a single way (way/1203786280, building=apartments, building:levels=4, building:flats=37, 5087 Forbes Ave). No
other OSM way or building:part overlaps the site, so `hideProcedural` needs nothing extra.

## Frame

- World W: X east, Y north, Z = NAVD88 - 272 m.
- Building grid G, rotated -5.49 deg (clockwise) from world, the Forbes Ave grid (the OSM long edge):
  `u = x cos + y sin`, `v = -x sin + y cos`; `x = u cos - v sin`, `y = u sin + v cos` with TH = -5.49.
  u runs east along Forbes, v north (Forbes face = low v). All coordinates below are G (u, v) unless marked world.
- Compass: +v points to bearing 354.5; the Forbes face looks to bearing 174.5.
- The east block is skewed to Beeler St: its east face and its wing's west face run at du/dv = +0.119 (6.8 deg).
  `uE(v) = 579.23 + 0.1177 (v + 1)` (east face), `uW(v) = 558.45 + 0.119 (v + 20)` (wing W face).

## The building (sources)

- Goody Clancy (Boston), design architect and architect of record; IKM Inc. (Pittsburgh), local architect; Mosites
  Construction CM; Arup MEP / structure; Langan civil. Opened 2023, $49 M, ~113,500 GSF, 4 storeys, 266 beds in 37
  apartments; replaced the 1950s Doherty Apartments. ENR Mid-Atlantic 2024 Best Project (Higher Education /
  Research). LEED Gold. Design "follows the symmetrical Beaux-Arts design of Henry Hornbostel" with the "yellow
  brick" of the campus; exterior solar shading; green roof over the 1st-floor main lobby; a shared front porch;
  Scotty's Market (8,000 SF grocery) at the Forbes / Beeler corner; stormwater planting strip between the sidewalk
  and the building; 20-space lot (on the hill behind).
  - https://www.cmu.edu/cdfd/buildings/forbes-beeler/index.html
  - https://cmu.edu/housing/our-communities/residences/forbes-beeler.html
  - https://www.cmu.edu/housing/our-communities/residences/floor-plans/forbes-beeler/forbes-beeler-floor-1.pdf
    (also -floor-2, -floor-3, -floor-4, -flrs-1-2, -flrs-3-4)
  - https://enr.com/articles/59375-best-project-higher-education-research-carnegie-mellon-university-forbes-and-beeler-residence-hall
  - https://goodyclancy.com/project/forbes-and-beeler-residence-hall
- Floor plans (CMU housing PDFs): floor 1 exists only under the core and the east block (wellness, building lounge
  with a curved S bump, vestibule, music rooms, bike storage, Market 152 filling the east wing's S end); the bar's
  floor-1 outline is dashed (in the hill). Floor 2: bar = apartments 201-204 along a N corridor, rooms on the Forbes
  side, STUDY rooms in the three S bays, Stair West at the W end; core = Stair Central, lift, trash, Floor Lounge
  "open to below" (double-height over the lobby lounge) with a curved S wall; north band = mechanical / chiller /
  main electrical (on the hill side), apartments 215; east wing = apartments 212-214 on both sides of a corridor,
  Stair East + study at the S end over the market (curved SW corner). Floors 3-4 repeat floor 2 (no mechanical).
- Google 3D obliques (reference only): see Materials below.

## Plan (lidar; fit.py edge at TH -5.49, p50 [p10..p90] of per-1 m-slice extremes)

| Part | Edge | G value | note |
|---|---|---|---|
| Bar | S face (Forbes) | v -31.15 [-31.26..-31.07] | OSM -30.0 (OSM ~1.1 m north) |
| Bar | N face | v -12.67 [-12.77..-12.58] | gutter edge, no parapet |
| Bar | W end | shallow bow: u 433.4 (v -30), 432.75 (-27.5), 431.65 (-23.5), 432.3 (-19), 433.0 (-14) | OSM has the same V |
| Bar | study bays | u 456.0-460.5, 484.2-488.7, 510.8-515.3, out to v -32.45 | 4.5 m wide, 1.3 m deep, full height, top 36.5-36.6 |
| Core | W face | u 517.15 (v -31..-16.5), 519.05 (v -16.5) tapering to 519.86 (v -7.2) | |
| Core | N face | v -7.17 [-7.27..-7.11] | |
| Core | E face | u 533.60 (v -21..-7.2); SE corner cut (530.4, -30.48) - (533.6, -21.0) | |
| Core | S face | v -30.48 [-30.52..-30.43] | |
| Core bay | glass stack on the core S face | u 523.6-530.1, out to v -33.45, top 35.4 | curved glass in the obliques |
| North band | N face | v 0.49 [0.38..0.60] for u 524-570, falling to -0.76 at u 579 | gutter edge |
| North band | W end (N of the core) | u 524.0 (v -7.2..0.5) | parapet 1 m wide |
| North band | S face (on the lobby court) | v -18.00 [-18.09..-17.95] | parapet |
| East wing | E face (Beeler St) | `uE(v)`: 579.23 at v -1 .. 574.64 at v -40 | gutter edge |
| East wing | W face (court / walkway) | `uW(v)`: 558.45 at v -20 .. 556.42 at v -37 | parapet |
| Market tower | N face | v -38.3 at u 556 .. -40.0 at u 573 (skewed with the wing) | |
| Market tower | W face | u 556.25 (v -38.3) .. 555.80 (v -45.8) | |
| Market tower | S / SW corner | curve: (555.8,-45.8) (558,-47.55) (562,-48.5) (566,-49.1) (570,-49.35) (573,-48.9) | the curved glazed corner |
| Market tower | E face | u 574.1 (v -40) .. 573.0 (v -48.9) | the wing wall below runs ~1 m further E (roof strip 35.2) |
| Lobby | 1 storey | u 533.6-549.8, v -18.4..-27.5 | green roof |
| Porch canopy | | u 533.6-550.5, v -27.5..-34.8 | dark metal canopy, open below |
| Walk canopy | along the wing W face | u 553.3..uW, v -27.5..-46.5; widens to u 549.8 for v -22.5..-27.5 | 24.02, ~4 m clear |

World corners (x, y): bar SW (428.5, -72.5), bar NW (430.1, -54.1), core S face centre (518.5, -80.5), east wing NE
(576.5, -56.2), market corner SE (565.7, -103.5), market curved S face (558.7, -103.0).

## Heights (zstat.py / prof.py; NAVD88 - 272)

Ground (DEM): Forbes Ave sidewalk 20.1-21.2 along the bar, 19.2-19.6 at the market corner; Beeler St falls from ~24.5
(v -10) to ~20.5 (v -40); north (hill / parking lot) 27.6-28.1. So the bar shows 4 storeys on Forbes and ~2 storeys
on the hill side; the east wing shows 4 storeys + a taller market ground floor at the corner.

| Element | z | note |
|---|---|---|
| Bar roof | `zB(v) = 36.48 - 0.06625 (v + 31.15)`: 36.48 at the S parapet, 35.26 at the N gutter | standing seam, falls N; constant along u |
| Bar S + W parapet | 36.80 (S edge 36.75, W end 36.5-37.0), ~0.4 m | |
| Study bays | top 36.60 | |
| Core roof / parapet | 38.75 / 39.00 | one storey above the bar |
| Core rooftop well | floor 35.5, W unit 37.75, E unit 38.25 | open screened well in the obliques; the DSM reads 38.2-38.9 over part of it (screens / grating catch the max-surface), raw points show the 35.5 floor |
| Core glass bay | 35.40 | |
| North band roof | `zN(v) = 36.49 - 0.06625 (v + 18)`: 36.49 at the S parapet, 35.30 at the N gutter | |
| East wing roof | `zE = 36.48 - 0.06625 d`, d = distance from the W face line: 36.48 .. 35.25 at the E gutter | hip with the north band from (uW(-18), -18) to the NE corner (visible as a diagonal on the grey roof) |
| North band / wing parapets | 36.90 | on the S face of the band and the W face of the wing |
| Market tower roof / parapet | 38.94 / 39.10 (parapet ~0.8 m) | ~2.5 m above the wing roof |
| Lobby (green roof) | plane 24.6 (v -20) rising to 25.2 (v -27.5) | |
| Porch canopy | 25.2 (v -27.5) rising to 25.8 (v -34.8) | |
| Walk canopy | 24.02 [23.94..24.07] | flat, ~2 m wide |

Floors (estimates for the facade pass; confirm with the obliques): Forbes sidewalk ~20.2, floor 2 ~25.0 (above the
lobby roof line 24.6-25.2 and the walk canopy 24.0), floors 3 / 4 at ~28.2 / ~31.4 (3.2 m), roof 35.3-36.5. The
market ground floor is taller (tower top 38.9, ~19.4 m above the corner).

## Materials per elevation (Google 3D obliques, Dec 2026)

- Bar, Forbes (S) face: tan / buff ("Hornbostel yellow") brick, 4 storeys of punched windows (dark frames), windows
  in pairs; three full-height dark glass study-bay stacks (the S bays). Planting strip and stormwater beds along the
  foot. Plain brick parapet with a light coping.
- Bar, W end: light face with windows (lighter than the brick in the obliques: maybe light panel; check up close).
- Bar, N face: short (hill side), light grey / buff; mostly hidden by the woods.
- Roofs of the bar, north band and east wing: light grey standing-seam metal (fine ribs in the obliques), low slope
  falling away from the court / Forbes side; hip line on the east block. Small vents.
- Core: off-white / light panel cladding, a grid of windows, a tall curved glass stack on its S face (the core bay;
  stair / floor lounge), a white rooftop screen enclosing an open mechanical well with units.
- Porch: dark grey metal canopy over the entrance, between the core and the east wing; green roof (sedum) over the
  lobby behind it; the main entry is under the porch (floor 1 plan: vestibule 105 just E of the lounge).
- East wing, court (W) face and Beeler (E) face: buff brick, 4 storeys of punched windows, ground floor visible on
  Beeler as the street falls.
- Market tower (Forbes / Beeler corner): light grey panel volume with a curved SW corner wrapped in horizontal ribbon
  glazing (Scotty's Market), one storey higher parapet than the wing. Market signage: not legible in the obliques;
  if a sign is modelled it needs real wording from a source (e.g. "Scotty's Market") as a SIGN_ panel with real
  font glyphs, never strokes.

## Object names (FORBES_BEELER_APARTMENTS_MASSING)

`M_Bar`, `M_BarParapet`, `M_Bay1..3`, `M_CoreBase`, `M_CoreUpN/W/S/E` (upper storey round the well),
`M_CoreParapet`, `M_CoreUnitW/E`, `M_CoreBay`, `M_NorthBand`, `M_EastWing`, `M_NBParapetW`, `M_EBParapet`,
`M_MarketTower`, `M_TowerParapet`, `M_Lobby`, `M_PorchCanopy`, `M_WalkCanopy`. 628 triangles. Bottoms are the lowest
DEM under each part minus 1 m (bar 19.91, core 19.18, east block 18.05, tower 17.93, lobby 19.16).

## Lidar check (`node scripts/hero.mjs verify forbes_beeler_apartments --accept-iou ...`)

roof residual median 0.043 m, p95 0.29 m, bias -0.04; iou_lidar_tolerant 0.9412 (gate waived), 0 model-only
cells beyond 1 m, 257 lidar-only cells beyond 1 m (`src/iou_cells.py`):
- 201 north of the building: the wooded Penton Rd hillside the bar and north band are cut into (crowns to z 44)
  plus small shrubs / lamp blobs along the path N of the bar (z 29-31, 2-3 m above grade, 1-4 cells each).
- 31 east of the Beeler face: shrubs and small trees on the slope.
- 17 south of the Forbes face: street trees, plus 6 cells with no lidar returns where the DSM interpolates ~24-25.8
  in front of the core's glass bay (u 521.5-527.7, v -32..-35: possibly glass or the porch canopy continuing W at
  ~25.5; not modelled - check in Street View).
- 3 trees W of the bar W end; 5 other (shrubs just E of the NE corner, one smear cell).
Waiver reason recorded in `hero/verify.json`.

## Uncertainties for the facade pass

- Ground floor under the bar on Forbes: the floor-1 plan shows the bar's floor 1 as dashed (in the hill), yet the
  Forbes face shows 4 window rows from the sidewalk: confirm in Street View whether the lowest row is floor 1
  (partly below the hill) or floor 2 above a retaining base.
- Core well: modelled open (obliques); a grate / screen top at ~38.7 may cover part of it.
- West end cladding (brick vs light panel) and the north face (mostly hidden).
- Walk canopy: lidar shows a flat 24.0 surface ~2 m wide along the wing's W face; it may be a canopy or an elevated
  walkway; north of v -22.5 the same level meets the rising ground (landing / terrace, not modelled).
- The porch canopy is modelled as a slab (open below); the lobby glazing line under it is not measured.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/forbes_beeler_apartments.blend --python blender/reference/forbes_beeler_apartments/src/facades.py`.
It re-execs `massing.py`, applies the massing edits below, rebuilds every other child collection, adds box UVs
(1 unit = 1 m), runs the lidar check and saves.

- **Evidence** (reference only; nothing saved, traced or committed):
  - Street View, Nov 2024, Forbes Ave:
    - pano `xqDs4bezfkhIidTTdUdqmA` (40.4441005, -79.9400429), headings 354 and 0: the bar face, the oriels, the window rhythm.
    - pano `dGPC1k_kM7FDmrd5OKAn4Q` (40.4441658, -79.9403834), heading 330: the W end and the window surrounds.
    - pano `GgDY2R6lkPz3Z476bHDvRQ` (40.4439535, -79.9392094), headings 330, 355 and 20: the core glass stack, the
      porch, the lobby doors, the north band's court face, the wing's court face and the market.
    - pano `2OapsoDBRF9B_a1MuZDdFw` (40.4439271, -79.9390837), heading 20: the market corner up close.
  - Street View, Beeler St: pano `ixQnyriGHMYtRBtI-XdzHg` (40.4440726, -79.9383751), heading 265.
  - Google Maps 3D, Dec 2026, from the N and the NE: the hill faces, the roofs, the hip and the core well.
  - No Street View reaches the N (hill) side; the only panos there are 2015 and 2023 user photospheres of the old site
    or the woods.
- **Method** (as fairfax_apartments): every vertical face of every volume is clipped against the others, sampled every
  0.25 m. Each exposed band gets a skin 0.10 m proud of the massing, with recessed openings (0.08 m reveal). New
  here:
  - The skin top follows each edge's own top: the parapet, or the sloped roof plane at a gutter edge.
  - Covers can float: the oriels cover the wall only from 24.70 to 36.60.
  - A neighbour that overlaps the inside of a wall hides that wall only if the neighbour is taller.
  - Collections:
    - `_FACADE_N/E/S/W`: skins; these collide.
    - `_WINDOW_DETAIL`: surrounds, sills, under-sill panels, transoms, curtain-wall mullions, ledges, storefront
      frames, the tower's panel reveals and the canopy over the market storefront.
    - `_ORIEL_DETAIL`: the oriel bands and mullions, and the core stack's spandrels and sunshade ledges.
    - `_ROOFS`: `F_Coping`, metal coping on every parapet, plus a fascia and box gutter on the gutter edges.
    - `_ROOF_DETAIL`: standing-seam ribs at 0.5 m on the bar, north band and wing roofs (down the slope), the hip
      cap, vents, two small exhaust units and the porch fascia.
    - `_SIGNS`: `SIGN_1`.
    - All of these except the skins carry `cm_collide = 0`.
- **Massing edits**, all made in `facades.py` (which runs after `massing.py`); the lidar fit is unchanged or better:
  - `M_Bay1..3`: now canted oriels (a front, two 45-degree cheeks, chamfer 1.0 m) spanning 24.70..36.60, cantilevered
    over the planting strip as in Street View. They were boxes from grade.
  - `M_CoreBay`: has canted front corners (0.9 m).
  - `M_Lobby`: now runs to the north band's wall (v -18.0), closing the 0.4 m slot.
  - `M_EastWing`: its W edge now turns into the tower at the tower's N face (v -38.3). Before, the wing's W face stood
    0.1-0.35 m proud of the tower's W face; the two are flush in Street View.
  - `M_WalkCanopy`: 0.22 m thick, with its top kept at 24.02.
  - Massing materials are mapped onto the 8 names below.
- **Storeys**:
  - Floor 1 is 20.30 (under the core and the east block only), floor 2 is 24.90, then 3.45 m storeys (28.35, 31.80);
    the roofs are 35.3-36.5.
  - Window rows: floor 1 at 22.10-23.90 (high windows), then 25.60-27.70, 29.05-31.15 and 32.50-34.60.
  - These are scaled from pano `xqDs4bez` between the Forbes sidewalk and the 36.80 parapet.
  - **Answer to the massing question**: the bar's Forbes face shows three window rows, floors 2-4. The lowest row is
    floor 2; the bar's floor 1 is in the hill, as the floor plans show. Below it is plain brick down to the planting
    beds, which rise from the sidewalk (~20.8) to ~22.4 at the wall.
- **Bar, Forbes face** (buff brick, `MAT_BuffBrick`):
  - Each run between the oriels has eight windows per row, from pano `xqDs4bez` heading 0 (23.7 m run): narrow at
    1.75, 4.5, 6.6, 13.9, 16.4, 20.4 and 22.8, and wide (2 lights) at 10.4. This is scaled to each run.
  - Two more narrow windows sit between the 3rd oriel and the core.
  - Every window has dark glass in a deep reveal and a projecting dark grey metal box surround (deeper at the sill),
    a low transom, and a dark panel under the sill. These are the most visible features in Street View.
  - **Oriels**: light glass between grey metal bands: a soffit band 24.70-25.40, bands at floors 3 and 4, and a tall
    cap 34.90-36.60. Mullions are at ~1.3 m.
- **Bar, W end**: brick. **Answer to the massing question**: in the obliques and pano `dGPC1k_k` it is brick, not
  panel. It has three window columns (v -27.6, -22.0, -16.4) on the bowed facets, and the parapet and coping wrap
  round it.
- **Bar, hill (N) face**: brick, with two rows (floors 3-4) above the slope, narrow-narrow-wide every ~2.9 m. The
  obliques show two rows. The floor-2 row is below grade there.
- **Core**:
  - Greige striated panel (`MAT_StonePanelGrey`, the same panel as the market) on the faces above the bar and north
    band, and off-white (`MAT_WhitePanel`) on the SE corner (curved in reality, a chamfer here) and on the E face over
    the lobby.
  - The bar's brick carries on to the glass stack (u 519.3-523.6, one window column including floor 1).
  - There is a tall glazed slot in the SE face.
  - **Glass stack**: a curtain wall from grade to 35.40 with mullions at ~1.1 m, grey spandrels at floors 2-4, and
    0.45 m sunshade ledges above each spandrel.
  - The rooftop well stays open, with its units, as in the massing. **Answer to the massing question**: the obliques
    from the N and NE show an open well, which keeps the massing's worst residual cells (DSM ~38.7 over the well
    floor at 35.5).
- **North band**:
  - Court face over the lobby and porch: three rows (plus floor 1 where the ground allows), mostly narrow windows with
    a wide one every fourth.
  - W end and hill faces: floors 3-4.
- **East wing**:
  - **Court (W) face**: tall narrow windows (0.85 m) every 2.4 m on floors 2-4. The market storefront (light glass,
    mullions at 1.5 m) runs from v -29.0 to the tower under the walkway canopy.
  - **Answer to the massing question**: the 24.0 strip is a canopy, not a walkway. Street View shows a thin dark
    ledge over the storefront that carries on round the tower.
  - **Beeler face**: four rows where the street falls (floor 1 high windows), narrow-narrow-wide every ~2.7 m. A tall
    glazed slot sits at v -41; south of it the wall is the tower's panel base, with no windows.
- **Scotty's Market tower** (greige panel with dark horizontal reveals every 0.9 m):
  - A curtain wall wraps the curved SW corner, from the W face at v -44.6 along the Forbes face to u 567.5. It runs
    from 25.50 to 35.70, with light grey mullions at ~1.15 m, transoms at 27.90 and 33.20, and 0.55 m sunshade ledges
    at 25.50, 30.55 and 34.75.
  - Under it is a storefront (grade to 23.30, mullions at ~1.55 m, base rail), a panel band 23.30-23.92 and a thin
    dark canopy at 23.92-24.02.
  - W face: two columns of narrow slot windows. E face: plain panel above the wing roof.
  - **Sign**:
    - `SIGN_1` (text "scotty's market") is a plain 3.0 x 0.48 m panel on the chord (558, -47.55)-(562, -48.50) of the
      curved face, z 23.38-23.86, just above the storefront.
    - The wording and lower-case styling are from panos `2OapsoDB` and `GgDY2R6l`: white letters applied to the
      greige band.
    - The runtime draws real font glyphs; no letters are modelled.
    - Suggested `data/signs.json` style for the integrate step: `{ "font": "sans", "colour": "#f4f4f2",
      "background": "none", "align": "center" }`.
    - The lane did not edit `data/signs.json` (a shared file).
- **Lobby and porch**:
  - Lobby: glass walls with dark mullions at ~1.5 m and a dark fascia under the green roof.
  - Glazed double doors at u 539.2-541.2 in the S face under the porch.
  - The porch canopy has a dark fascia lip. Its wood soffit is not modelled: dark here, because of the 8-material
    budget.
- **Materials** (8, shared names and colours):
  - `MAT_BuffBrick` (0.80, 0.72, 0.56): reset from the massing's darker value to the shared colour.
  - `MAT_StonePanelGrey`, `MAT_WhitePanel`.
  - `MAT_MetalPanel`: roofs, oriel frames, mullions, copings and units.
  - `MAT_GlassLight`: curtain walls, oriels, storefronts and lobby.
  - `MAT_GlassDark`: punched windows.
  - `MAT_MullionDark`: window surrounds, canopies and lobby frames.
  - `MAT_GreenRoof`.
- **Renders** (`renders/facades/`, WORKBENCH, eye 1.6 m above grade at the pano spots):
  - Compared with the panos: `forbes_mid.png`, `forbes_far.png` and `forbes_w.png` (bar face, oriels, rhythm),
    `porch_330.png` (core glass stack, 3rd oriel, brick to the stack), `porch_20.png` (court faces, porch, lobby,
    walkway canopy, tower W face), `market.png` (tower curtain wall, ledges, storefront) and `beeler.png` (Beeler face
    and slot).
  - `aerial_ne.png` and `aerial_nw.png` show the roofs and hill faces.
- **Result**:
  - 20,438 triangles and 8 materials.
  - Shadow proxy 638 tris; collider 15,419 tris (budget 16k; `hero.mjs stats` ok).
  - Lidar (`hero.mjs verify --accept-iou`, ok:true): IoU tolerant 0.9447 (up from 0.9412), roof median 0.041 m,
    p95 0.29 m, 0 model-only cells, 242 lidar-only cells (down from 257; still vegetation and no-return cells). The
    only target missed is 0.97 IoU.
- **Uncertain**:
  - Window positions on the hill faces and the Beeler face follow a rhythm, not a count. Street View does not reach
    the hill side, and the Beeler pano is oblique.
  - The core's SE corner is a curved white drum in reality; the chamfer is kept.
  - The exact tier heights of the market curtain wall.
  - Whether the lobby's E face is all glass.
  - No "5087" or building-name lettering was legible on the porch, so it has no `SIGN_` panel.
