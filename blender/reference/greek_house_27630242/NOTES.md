# 5035 Forbes Ave garage court (OSM way/27630242): massing notes (for the facade pass)

OSM way/27630242 (`building=yes`, no name or address tags). Collection `GREEK_HOUSE_27630242`, massing in
`GREEK_HOUSE_27630242_MASSING` (`src/massing.py`, re-runnable:
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630242.blend --python blender/reference/greek_house_27630242/src/massing.py`).
The script rebuilds the collection, runs the lidar check and saves. `ref.json` and the `.blend` were made fresh with
`hero.mjs ref` / `hero.mjs blend` at the start of this pass.

Analysis scripts (all in `src/`, numpy on `ref.json`, grid G below): `look.py` (max-z grid at any step / window, writes
`_pts.npy`), `pick.py` (stats, raw point list, `hu` / `hv` profiles of a G box), `lidar_only.py` (classifies every
lidar-only cell of the IoU check).

## Identity (put this in the manifest name)

- **This is not a fraternity / sorority house.** It is a one-storey **brick garage court**. Google Maps labels the
  building **"5035 Forbes Ave"** (place type "Building", no business name); the label sits on the S bar's roof.
- No signage seen in Street View (Morewood Pl, Nov 2020). No published source found for its builder, year or owner. It
  lies inside the Greek Quad block (Morewood Pl on the W, Devon Rd on the E, Alpha Sigma Phi (way/27630262; Delta Gamma's house until 2021, CMU FSL history) on the S,
  Alpha Chi Omega / Tri Delta (way/27630031) across Morewood Pl on the W), so it is most likely the Quad's CMU-owned
  garage / storage block, but **CMU ownership is not confirmed** (decide `cmu` in the manifest with that in mind).
- Suggested manifest name: **"5035 Forbes Ave Garages (Greek Quad)"**.
- The workflow note expected a chapter house near Alumni House; the house the note had in mind is probably one of its
  neighbours. Nothing on or in this outline is residential.

## Site

Between Morewood Pl (W, court entrance) and Devon Rd (E, about 4-5 m higher). The ground falls from Devon Rd (24-26) and
the hill to the N (25-26 at v 158) to the court and Morewood Pl (19.6-19.7). S of the S bar is the Alpha Sigma Phi (formerly Delta Gamma) parking
lot (19.6-20.5) with marked bays along the S bar's S face. The N bar is dug into the hill: its roof is at grade on its
N side (DEM 22.8-22.9 over v 147-156). The E arm of the OSM outline is an **earth terrace at Devon Rd level** (23.6-23.7)
held up by concrete retaining walls; trees and shrubs grow on it (crowns to 34-40).

## Google survey (one render-lock burst, viewed only, nothing saved)

3D obliques from headings 23, 68, 113, 203, 248, 293, 338 (two zooms), top-down, Street View on Morewood Pl (Nov 2020)
at the S bar's SW corner (heading 100 and 27), at the court mouth (heading 72 and 126) and just N of the N bar's W end
(heading 126).

- **Plan:** a U opening W onto Morewood Pl: S bar and N bar, both about 24.4 m long and 8 m deep, facing each other
  across a 11.25 m paved court; the court ends at the terrace's concrete retaining wall (E). Three blue roll-off
  dumpsters stand in the court (not modelled). Large round shrubs in stone-edged planters at the S bar's NW corner and
  beside the N bar's W end.
- **Garage fronts (court faces):** both bars have a row of garage bays facing the court: **cream raised-panel
  sectional doors** (about 2.4-2.7 m wide, about 2.2 m high) alternating with **narrow cream steel man-doors**, separated
  by **red brick piers**; over them a continuous **cream / beige precast concrete fascia band** (about 0.8-0.9 m deep)
  that forms the parapet. N bar: about 7-8 garage doors plus 4-5 man-doors in Street View (heading 72), regular rhythm
  E-W. S bar N face: the same system (heading 126 from N of the N bar shows doors on the S bar's court face).
- **S bar S face (Alpha Sigma Phi lot) and W end (Morewood Pl):** **blank red brick** (stretcher bond), no openings seen,
  thin light coping at the top (23.2). A blue recycling cart at the W end. Privacy blur on part of the W end in one pano.
- **N bar W end:** red brick, a cream concrete band at the top, a pale door near the court corner.
- **Court E end:** the terrace's retaining wall, **concrete, cream / grey**, about 4.8 m high from the court
  (19.7 to the coping 24.5-24.6); obliques (113h) suggest openings (doors) in it; uncertain, check the 113h view.
  Shrubs hang over its top.
- **Terrace SW corner (S end, Alpha Sigma Phi lot side):** from the S lot (heading 100) the corner reads as a taller
  **concrete block with a door** beyond the S bar's E end, with a **brick pier** (`M_Pier_SE`, top 26.75, about
  3.9 m over the S bar roof) at the S bar's SE corner. The terrace's S retaining wall runs E along the lot to Devon Rd.
- **Roofs:** both bars flat, dark stained membrane with the cream coping / fascia on the court and street edges; the N
  bar roof reads darker (debris / moss). No rooftop units seen.

## Frame

Grid G: TH = **-24.2 deg** (clockwise from east), the OSM outline's own angle (long edges at -24.2, short at 65.6).
- u = x cos + y sin runs **along** the bars (ESE). Larger u is east (Devon Rd).
- v = -x sin + y cos runs **across** them (NNE). Larger v is north (the hill / Greek Quad).
- Inverse: x = u cos - v sin, y = u sin + v cos.

## Massing (all heights Z = NAVD88 - 272)

| Object | Plan (G) | Z | Evidence |
|---|---|---|---|
| `M_Bar_S` | u 312.60..336.95, v 126.65..134.65 | ground-1 (18.19) → **22.85** roof | membrane p25-p75 22.83-22.91 (~1,000 pts); S coping v 126.6-127.1 with wall returns to 20.9; N coping v 134.25-134.5 (returns to 21.3); W coping u 312.5-313.0; E end stops at u 336.75-337.0 against the terrace wall |
| `M_Bar_S_Coping_S/N/W` | 0.35 m strips on the S, N, W edges | 22.25 → **23.22** | coping returns 23.15-23.3 on every edge |
| `M_Bar_N` | u 312.60..336.95, v 145.90..153.75 | 18.30 → **22.95** | S fascia returns from v 145.9-146.0; W end roof 22.9-23.0 at u 313-315; roof at grade otherwise (no class-1 returns), N face = OSM line |
| `M_Bar_N_Fascia_S/W` | 0.35 m strips on S and W edges | 22.35 → **23.28** | fascia top 23.2-23.3 at v 146.0-146.5 (u 313-336.5); W coping 23.1-23.2 at u 312.75-313.25 |
| `M_Terrace` | polygon: u 337.00..351.00, v 122.45..149.00, minus the court notch u 337.00..340.25, v 134.65..145.90 | 18.67 → **23.68** (green top) | DEM 23.6-23.7 over u 341-349, v 128-148; lowest returns under the shrubs 23.64-23.74 |
| `M_TerraceWall_S` | v 122.45..122.85, u 337..351 | 23.38 → **24.57** | S face v 122.4, coping 24.57-24.79 at v 122.5-123.25 (u 337-351), lot at 19.8-20.5 below |
| `M_TerraceWall_WS` / `_WN` | u 337.00..337.40, v 122.85..134.65 / 145.90..149.00 | → 24.57 | W coping 24.43-24.55 at u 337.0-337.5 |
| `M_TerraceWall_C` (+ `_CS`, `_CN` returns) | u 340.25..340.65 along the court, returns along v 134.65 / 145.90 from u 337.4 | → 24.57 | court wall coping 24.5-24.6 at u 340.25-340.75 (returns down to 22.1); return walls: points 24.4-26 at v 134-134.5 and 146-146.5, u 337-340 |
| `M_TerraceWall_SE` | u 349.10..351.00, v 122.45..124.90 | → **24.80** | 61 pts z 24.2-24.9 (p50 24.6) over u 349.0-351.0, v 121.8-124.9 |
| `M_Pier_SE` | u 337.00..338.60, v 126.00..127.30 | 18.19 → **26.75** | 53 pts z 26.2-26.9 (p50 26.68) over u 337.05-338.8, v 126.0-127.96 |

World coordinates (x, y) of key corners: S bar SW (337.0, -12.6), S bar NE (362.5, -15.3), N bar SW (344.9, 4.9),
N bar NE (370.4, 2.1), terrace SW (357.6, -26.5), terrace SE (370.3, -32.2), terrace NE (381.2, -8.0), court E wall
middle (367.9, -11.5), pier (360.0, -23.0), court centre (354.9, -5.7).

Floor levels for the facade pass: court / lot slab **19.65** (DEM 19.6-19.7 all along both court faces and the S lot);
garage clear height about 2.3-2.5 m, fascia band from about 22.4 to the coping (S bar 23.22, N bar 23.28).

Materials: `MAT_BrickRed` (walls, pier), `MAT_Concrete` (cream fascia / coping, terrace walls), `MAT_RoofMembrane`
(dark bar roofs), `MAT_GreenRoof` (terrace top).

Triangles: 208 (16 objects); the shadow proxy is the massing (208 tris).

## Lidar check (`hero.mjs verify`, `hero/verify.json`)

roof residual median **0.03 m**, p95 **0.08 m**, bias -0.03 (74 cells); `iou_lidar_tolerant` **0.357**,
`cells_lidar_only_beyond_1m` 635, `cells_model_only_beyond_1m` **5**. Gate passed only with `--accept-iou` (reason in
verify.json). Why the IoU is low, from `lidar_only.py`:
- 622 of 671 lidar-only cells are tree / shrub crowns (median z spread 6.6 m, median top 34.3 m): on the terrace, on the
  N bar roof, and in the 6 m ring round the outline (Morewood Pl trees, the Devon Rd slope, the hill N).
- The terrace top and the N bar roof are at the DEM, so the model does not "cover" those cells by the check's
  definition (model top more than 2 m above the DEM); that is most of the OSM outline (`iou_osm` 0.25).
- The rest: a 3.3 m shrub at the S bar's NW corner (u 312-315, v 135.7-137.5, z 22.4-23.05) and empty DSM-smear cells.
- The 5 model-only cells (x, y = (350, 3), (352, 2), (354, 1), (356, 0), (365, -4)) sit on the N bar's S fascia line
  (v 145.9-146.2). Raw points there are 23.05-23.37, so the fascia is real; the DEM there is smeared up to about 21 by
  the bermed roof, so the DSM - DEM is 1.9-2.3 m, under the check's 2.5 m threshold. Not a model error.

## Uncertainties

- Owner / builder / year unknown (no published source); identity is the Google address label only.
- N bar's N face position is the OSM line (lidar cannot see it); its N side is at grade.
- Whether the court-end retaining wall has doors / store rooms behind it (113h oblique hints at openings). The terrace
  is modelled solid either way.
- Exact garage count and door widths on each court face (Street View is oblique and partly blocked by shrubs and the
  dumpsters).

## Facades (pass 2, `src/facades.py`)

Re-runnable: `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630242.blend --python
blender/reference/greek_house_27630242/src/facades.py`. It re-execs `massing.py` (no verify / save), rebuilds every other
child collection, adds box UVs (1 unit = 1 m), runs the lidar check and saves. Each facade is a skin OFF = 0.12 m proud
of its massing wall (0.05 m on the N bar's court face, see below) with recessed openings, so the massing stays the shadow
and collider source.

Massing change made in this pass: the court-side parapets `M_TerraceWall_CS` / `_CN` / `_C` and `_WN` were moved so
they sit on the terrace flush with the court faces (v 134.25-134.65, 145.90-146.30, u 340.25-340.65). They used to stick
0.4 m out into the court. The lidar return walls are at v 134-134.5 and 146-146.5, so the new position matches better.
Verify did not change.

### Evidence (Street View Nov 2020, viewed only; nothing saved or traced)

- Court mouth pano on Morewood Pl (40.444988, -79.941533), headings 75 / 95 / 100 / 150: the N bar's court face end to
  end, and the S bar's W end and NW corner.
- Pano N of the N bar (40.445073, -79.941485), heading 135: the court E end and the S bar's court face from its E end.
  It also shows the N bar's W end.
- Alpha Sigma Phi lot pano (40.444907, -79.941588), headings 60 / 85: the S bar's S face and W end, the SE brick pier and
  the terrace's W face with its door.
- Garage positions come from projecting pixel columns of the heading 75 / 95 views onto the face line
  (scratch `proj.py`; the vertical-FOV reading of Google's `y` parameter), then scaling to the 27.65 m court face.

### What is modelled

| Face | Collection / object | Content |
|---|---|---|
| N bar court face (faces S), u 312.60 → 340.25 at v 145.90 | `FACADE_S` / `F_BarN_Court_skin` | from the W: brick 2.05, **module**, brick bay 3.66, **module**, brick 0.40, garage, brick 0.95. Module = man-door 1.03, brick 0.34, garage 2.29, brick pier 1.60, garage 2.29, brick 0.57, man-door 1.03. So 5 garages and 4 man-doors |
| S bar court face (faces N), u 340.25 → 312.60 at v 134.65 | `FACADE_N` / `F_BarS_Court_skin` | from the E: brick 0.35, module, bay 3.66, module, brick 0.40, garage, brick 2.65. The W third is hidden by the planter shrub in every pano; I assumed it is point-symmetric with the N bar |
| Court E end (faces W), u 340.25, v 145.90 → 134.65 | `FACADE_W` / `F_CourtE_skin` | brick base with, from the N: man-door, man-door, garage, garage, man-door (the last is behind the dumpsters, so assumed). Cast-concrete wall from 22.30 up to the 24.57 coping, with two lamps on the concrete. Black steel picket fence on top (`F_Fence_detail`, 1.2 m, no collide) |
| Both court faces, above the doors | skins | cream precast fascia band (`MAT_Concrete`) from 22.30 (S) / 22.35 (N) to the coping, in about 2.8 m panels with 20 mm joints. The band's end block (about 0.4 m deep) projects past each bar's W end wall. Over the court corners at u 337.0-340.25 a concrete return rises to the terrace parapet (24.57) |
| S bar S face, S bar W end, N bar W end | `FACADE_S` / `FACADE_W` | blank red brick with a thin cream cap (0.16 m) |
| N bar N face (bermed) | `FACADE_N` / `F_BarN_N_skin` | blank brick to 23.07 with a cap. It shows only at the W end, where the ground is 19.6; by u ~322 it is buried |
| Terrace W face S of the S bar (faces the lot) | `FACADE_W` / `F_TerraceW_skin` | cast concrete to the coping, a dark steel door (1.0 x 2.13) with a vision panel 0.4-1.4 m from the pier, and a grey electrical box |
| Roofs | `ROOFS` / `F_Roof_detail` | concrete cap on the SE brick pier (top 26.77), coping on the terrace's S parapet. Both bar roofs stay plain membrane; no rooftop units were seen |
| Detail (no collide) | `TRIM_DETAIL` | garage doors: 4 sections x 4 raised panels, dark head and jamb seals, lift handle. Man-doors: cream frame, lever and rose. Wall-pack lamps under the band with conduit and a junction box: 3 per court face, as seen near each W corner and over the wide bays |

Levels: garage doors 2.40 high (8 ft) and man-doors 2.13 (7 ft), both on the court slab (19.65-19.9). Door sills are
sampled 1.6 m out from the face and clamped to the slab, because the DEM right at the N bar's face is smeared up to
about 21.

Materials (6, within the 8-mesh pack budget): `MAT_BrickRed`, `MAT_Concrete`, `MAT_RoofMembrane`, `MAT_GreenRoof`
(massing), plus `MAT_GarageDoorCream` (0.80, 0.75, 0.61) and `MAT_MetalDark` (shared tone 0.25, 0.26, 0.27).

No `SIGN_*`: the only signs are small placards on the brick and on the man-doors, and they can't be read in any pano.

### Checks

- `hero.mjs stats`: **4,632 triangles**, 30 mesh objects, 6 materials. SHADOW proxy 208 tris; COLLIDER 3,650 tris. ok.
- `hero.mjs verify` (with the same `--accept-iou` reason): roof residual median 0.03 m, p95 0.08, bias -0.03 (74 cells);
  `iou_lidar_tolerant` 0.365 (was 0.357), `iou_lidar` 0.261, `iou_osm` 0.250; `cells_lidar_only_beyond_1m` 630 (was
  635); `cells_model_only_beyond_1m` 5, the same five N-bar fascia cells as in the massing pass. model_max_z 26.77
  (pier cap). No regression.
- The N bar's court skin and band are kept within 7 cm of the massing line (OFF 0.05, band +0.02). The fascia edge
  measured in the lidar is that line, and the full 0.18 m projection pushed two more N-fascia cells (349, 3) and
  (360, -2) into model-only.
- Renders in `renders/facades/` (EEVEE, `--hide-ref`, eye 1.6 m over the DEM). `sv1_court_mouth_h75`,
  `sv2_court_mouth_h95z`, `sv3_north_h135` and `sv4_lot_h85` copy the three panos above. `court_close_N` / `_S` and
  `aerial_sw` / `aerial_ne` are extra views. In all of them the rhythm, band, lamps, fence and W-end caps match the
  panos.

### For the review and integrate steps

- **Terrain smear in front of the N bar.** `REF_terrain` (the 1 m DEM) rises to about 21 in a ~1 m strip along the N
  bar's court face. In every court render it buries the bottom 0.5-1 m of the N bar's doors. If the sim terrain comes
  from the same DEM, the court needs flattening to 19.65-19.9 up to the N bar face. That is a landscape / terrain fix and
  outside this lane.
- The terrain also pokes through the terrace's green top in places (DEM above 23.68 under the shrubs). This shows only
  in REF renders.
- Unconfirmed: the S bar's W third (behind the shrub), the fifth door on the court E end (behind the dumpsters), and
  the wording of the small placards.
- Not modelled: the dumpsters, the stone-edged planters and shrubs at the court mouth, and the hedge on the terrace.
  They are landscape, not building.
