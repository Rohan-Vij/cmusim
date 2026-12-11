# 4615 Filmore St. (OSM way/543159691), slug `filmore_4615`: massing notes

A CMU-owned three-storey **Second Empire brick row house** (1886), on the N side of Filmore St. Its W neighbour is
311 S. Craig St (way/44156182, the grey/white modern block, roof h ~13.7), across an empty 2.9 m gap. E of the house is an open
lawn behind a black iron fence, with a large evergreen (G u 8..14, v -4..3, up to h 14) close to the SE corner.
A street tree stands in front (u 0..4, v -4..-7, h ~14). A tall timber utility pole stands at the curb in front of
the door bay (Street View Nov 2024).

Script: `src/massing.py` (re-runnable, runs the lidar check, saves). Helpers: `src/prof.py` (writes `src/_pts.npy`,
ASCII height map, neighbours in G), `src/map.py` (p50/max/min/n grids), `src/edges.py` (extents per strip),
`src/prof2.py` (front / rear v-h profiles), `src/fit.py` (roof planes, rear deck), `src/lidar_only.py` (IoU audit).

## Frame

`G`: origin O = (-223.29, 44.043) (OSM SW corner), rotated **5.79 deg** CCW (OSM S edge):
`u = dx cos + dy sin`, `v = -dx sin + dy cos` with dx = x - OX, dy = y - OY; `x = OX + u cos - v sin`,
`y = OY + u sin + v cos`. +u = east, +v = north. **The street front faces -v (south) onto Filmore St.**
Heights are `h = z - 4.45` (Z = NAVD88 - 272). The OSM outline (u 0..6.71, v 0..9.35) is ~1.5 m north of and ~0.9 m
narrower than the real house. Everything below uses the lidar.

Bare earth (DEM, h): the front sidewalk is +0.42 at the W corner and 0.0 at the E corner (the street falls east).
The rear yard is -0.0 (W) to -0.35 (E). `Z_BASE` = 3.78 (h -0.67).

World corners of the brick walls: SW (-223.50, 42.39), SE (-215.91, 43.16), NE (-216.90, 52.93), NW (-224.50, 52.16).

## What the lidar shows (USGS 3DEP 2024 QL1, 20,877 returns)

| Element | Measured (G, h) | Evidence |
|---|---|---|
| S (front) brick wall | v **-1.62** | wall-face returns p50 -1.55..-1.62 for h 1.5..6.5 (157 returns) |
| N (rear) brick wall | v **8.20** | p50 8.16..8.26 for h 2.5..6.5 |
| E side wall | u **7.25** | p50 7.19..7.30 for h 1.5..8.5 (49 returns) |
| W side wall | u **-0.38** | only 8 returns (-0.33..-0.55 at h 6.5..7.5). The gap is narrow. Roof edge -0.50..-0.60 |
| Top roof | very low gable, ridge along u: front half `h = 11.049 + 0.049 v`, rear `h = 11.415 - 0.0632 v` | 907 returns, med abs res 0.03. Ridge **v 3.26 h 11.21**, top edges **10.98** (v -1.38) / **10.91** (v 7.95) |
| Top-roof side edges | u -0.50..-0.60 (W), 7.40..7.50 (E) | 0.12-0.2 m outside the side walls: a coping / roll |
| Front mansard face | from (v -1.62, h 8.55) to (v -1.38, h 10.98), ~84 deg | returns v -1.6..-1.5 at h 9..10.8 |
| Rear mansard face | from (v 8.20, h 8.55) to (v 7.95, h 10.91) | returns v 8.0..8.2 at h 10.6..10.8 |
| Front cornice | top **8.55**, projects to v **-2.00** (0.38 m) | returns h 8.4-8.5 at v -2.0..-1.8 |
| Rear cornice / gutter | top 8.65 (v 8.30) -> 8.40 (v 8.75), u -0.63..7.39 | 45 returns |
| Chimneys (4, all in the side walls) | W front u -0.47..0.12 v -0.15..0.73 top **12.27**; W rear u -0.57..0.42 v 4.95..6.14 top **12.30**; E front u 6.59..7.39 v 0.53..1.89 top **12.33**; E rear u 6.86..7.38 v 5.59..6.48 top **12.33** | returns h > 11.45 |
| Rear deck | floor **h 4.76**, u 2.25..7.00, v 8.20..9.95. Rail tops h 5.5-5.7 along u 2.25 and u 6.95, and along v 9.85 | 66 + 26 returns. The ground is visible through the boards (h 1.5-1.6) |
| Rear stair / landing | sparse returns h 3.2-7.1 at u -0.4..2.2, v 7.9..8.4 (on the rear wall: downpipes, a stair W of the deck) | unresolved |

Roof fit vs the model: median abs residual 0.042 m, p95 0.073 m, model-only cells 0.

## Massing objects (`FILMORE_4615_MASSING`, 8 objects, 108 tris)

- `M_Main`: one closed prism along u from u -0.38 to 7.25. Its section, in (v, h): base (-1.62, -0.67) -> (8.20, -0.67)
  -> rear wall up to the cornice top (8.20, 8.55) -> rear mansard (7.95, 10.91) -> ridge (3.26, 11.21) -> (-1.38, 10.98)
  -> front mansard down to (-1.62, 8.55). Materials: `MAT_BrickRed` walls and both side end caps (the side walls are
  brick up to the roof, with no side mansard), `MAT_Slate` mansard faces, `MAT_RoofMembraneGrey` top.
- `M_Cornice_S` u -0.43..7.30, v -2.00..-1.60, h 7.95..8.55. `M_Cornice_N` v 8.18..8.75, same u and h.
  Both are `MAT_TrimOlive` solid blocks. The facade pass should give them the real profile.
- `M_Chimney_WF/WR/EF/ER`: `MAT_BrickRed` boxes from h 10.5 up to the tops above.
- `M_RearDeck`: a `MAT_WoodDeck` slab, u 2.25..7.00, v 8.18..9.95, h 4.51..4.76.

Materials (shared names): `MAT_BrickRed` (0.42, 0.17, 0.12), `MAT_Slate` (0.52, 0.53, 0.52),
`MAT_RoofMembraneGrey` (0.50, 0.50, 0.49), `MAT_TrimOlive` (0.29, 0.29, 0.18), `MAT_WoodDeck` (0.36, 0.29, 0.21).

## For the facade pass (Street View Nov 2024 from Filmore St; Google 3D)

**Front (S, v -1.62), four bays.** Bay centres are estimated from a near-frontal Street View photo scaled to the 7.63 m
wall. Treat them as +-0.15 m:
u **1.06**, **2.98 (door)**, **4.70**, **6.23**.
- Raised basement: rough-faced grey/buff sandstone up to ~h 1.2-1.4 above the sidewalk, with a dressed water table.
  There are two basement windows / areaways: one under bay 1 with an iron grille, and a louvred vent under bay 4.
- First floor: bay 1 window, bay 2 **red-painted panelled door** (~0.95 x 2.3 m) with a coach lamp and a mailbox to its
  right, and bays 3 + 4 windows. The window sills are ~1.9 m above the sidewalk and the heads ~4.2 m. The three
  first-floor windows have black iron security grilles on their lower halves.
- Second floor: four windows on the same bay lines, sills ~5.5, heads ~7.6.
- All the windows are tall 2-over-2 / 1-over-1 sash, ~0.85 m wide. Frames are painted olive green. Each has a cream
  **cast-stone hooded lintel with a scalloped / pedimented top** and a plain stone sill. Recess the windows ~0.12 m.
- Stoop: a concrete / stone landing at the door at ~h 1.3 above the sidewalk, with steps down to the W (toward
  bay 1) along the wall and a black iron pipe rail. It sits below the lidar mask, so it is not measured. The curb
  utility pole stands about at u 3.0, v ~-4.
- Cornice (h 7.95..8.55, projecting 0.38 m): olive-green painted wood, with a dentil band and small paired
  brackets, and a frieze board just below.
- Mansard (h 8.55..10.98): grey slate laid in a **hexagon (fish-scale) pattern**, near vertical, with a thin top curb.
  Two dormers sit on the front. The left one is a single window over bay 1-2, at about u 1.6-2.4. The right one is a
  wider **paired-window dormer** over bays 3-4, at about u 4.6-6.5. Both have olive trim with a flat cornice cap,
  and their heads stay below the 10.98 top edge.

**E side (u 7.25):** red brick, three storeys, with a few windows (Street View from the E). Two chimney breasts at
v 0.5..1.9 and 5.6..6.5 rise to h 12.33. The top roof's coping overhangs ~0.15 m. A downpipe runs at the SE corner.

**W side (u -0.38):** red brick facing a 2.9 m gap to 311 S. Craig St. It is mostly blind; one or two small windows
are possible but unseen. Two chimneys sit at v -0.15..0.73 and 4.95..6.14.

**Rear (N, v 8.20):** red brick with windows on two storeys. Google 3D shows the rear mansard with **two dormers**.
An open timber deck at the second floor (floor h 4.76) on u 2.25..7.00, v 8.20..9.95, with ~0.85 m rails and posts
down to grade, and a stair. The stair is probably on its W side at u ~0.5..2.2 (sparse returns). There is a
back door under the deck.

**Roof:** a silver-grey coated low roof with four short brick chimneys (~1.1-1.4 m above the roof), each with a
cap. There are small vents.

## Lidar check

`node scripts/hero.mjs verify filmore_4615` gives roof residual median abs **0.042**, p95 **0.073**, and
`cells_model_only_beyond_1m` **0**. Tolerant IoU is **0.551**. `src/lidar_only.py` classifies the 105 lidar-only
cells:
- 64 are the DSM smear of the 13.7 m roof edge of 311 S. Craig St (way/44156182). Its wall stands at u -3.3, and
  the gap u -2.9..-1.0 has no returns at all.
- 40 are trees: the street tree in front, and the evergreen E of the house (t622).
- 1 is a 2.5 m fence / hedge cell at (7.5, 11.3).

With those cells taken out, the tolerant IoU is **0.992**. verify.json was written with
`--accept-iou "<that reason>"`, so `gate_missed` is empty. The export pass must pass the same waiver again.

## Uncertainties

- The W wall line (-0.38) rests on only 8 wall returns and the roof-edge offset seen on the E side. Treat it as +-0.1 m.
- The rear cornice's slope (8.65 -> 8.40) may be a hung gutter rather than a sloped cornice top.
- The bay positions and floor heights are photo estimates. The stoop and areaways are unmeasured (below the 1.5 m mask).
- Side windows are not surveyed in detail (the W side is not visible from the street).
- Sources: USGS 3DEP 2024 lidar; Google Street View Nov 2024 and Google Maps 3D (reference only, not traced or
  saved). The date (1886) and storey count come from the CMU building notes.

## Facades

Script: `src/facades.py` (re-runnable: re-execs `massing.py`, rebuilds every child collection except the massing, box UVs,
lidar check, save). Review renders: `renders/multi.py` (workbench; `sv_front`, `sv_4616`, `sv_4620` stand at the Street
View pano spots, plus `stoop`, `rear`, `cornice` and four obliques). First set in `renders/r1/`.

Evidence (reference only, nothing saved or traced): SV Nov 2024 pano ughDNDSw87NZxkqbi_GlZA (Filmore St, G ~(1.7, -8.9),
heading 355, the front head-on; scaled on the 7.63 m wall, ~42 px/m, and the cornice top h 8.55 / sidewalk); panos
rVrjoAWd299EgFw05n6SGg (4616, heading 320) and 69YXJX7xixN7ChyVyBbOCg (4620, heading 300) for the E wall (the evergreen
hides its rear third); Google Maps 3D from the N for the rear (two paired-window dormers, the E one wider; a door and a
window onto the deck, a window W of it).

Collections: `FACADE_S / N / E / W` (brick skin 0.09 m proud of the massing wall, openings recessed to the glass at
0.012), `ENTRY` (stoop, steps, deck posts), `ROOFS` (dormer cheeks + caps), `TRIM_DETAIL` (cm_collide 0: sashes,
lintels, sills, grilles, rails, brackets, dentils, copings, chimney caps, downspouts, vents). The massing cornice blocks are
replaced by closed prisms with the moulded profile (bed mould, soffit, corona, crown), same top (8.55) and projection
(v -2.00 / 8.75), now returning 0.04 m past the side skins.

Levels (h, from the head-on pano, +-0.15): water table 1.25 over rough stone; first floor / stoop landing 1.35; first-floor
sills 2.05, heads 4.27; door 1.35..3.65 with a transom to 4.27; second-floor sills 5.60, heads 7.49 (floor ~4.8 = deck
4.76); hooded lintels 0.31 + a 0.07 peak; frieze 7.80..7.95. Bays u 1.06 / 2.98 (door) / 4.70 / 6.23, openings 0.86 wide.

- Front: 1-over-1 sashes in olive frames, cream hooded lintels with a low peaked top, cream sills, black iron grilles on the
  lower sashes of the three first-floor windows, red panelled door (MAT_BrickRed: the 8-material cap leaves no separate
  red paint), coach lamp + mailbox E of the door, grilled basement window under bay 1, louvred vent under bay 4, dentil
  cornice with five bracket pairs (ends + between bays), SE downspout. Stoop: landing u 2.28..3.73 out to v -2.86, 4 steps
  down to the W (bottom u 1.16, 0.85 m wide, a 0.3 m areaway left in front of the bay-1 basement window), picket rail on
  the landing, handrail down the steps.
- Dormers: front single (u 1.85, 1.05 wide) and paired (u 5.45, 1.95 wide); rear paired at u 1.45 (1.50) and u 5.00
  (1.90). Sills 9.05, heads 10.30, flat olive caps 10.62..10.80 (below the 10.98 / 10.91 top edges). Rear pane counts are
  read off the blurry 3D mesh (ASSUMED).
- Rear: second floor door onto the deck at u 4.30 and windows at u 6.00 / 1.15; first floor windows at u 6.00 / 1.15 and a
  basement-level back door under the deck at u 3.40 (ASSUMED: the yard side is not seen at eye level). Flat stone lintels.
- E wall: blank brick except one window per floor at v 7.25 behind the evergreen (ASSUMED). W wall: blind (ASSUMED).
- Roof: membrane top curbs on both mansards, side copings along the roof line and down the mansard edges (lidar roof edges
  0.12-0.2 m outside the walls), cast chimney caps with a corbel band, two vent pipes.
- Rear deck: three posts to grade, picket rail (top h 5.64, lidar 5.5-5.7) on its three open sides, rim joist.
- NOT modelled: the deck stair (Google 3D shows one, but the lidar has only sparse wall returns W of the deck and nothing
  over the yard, so its run is unresolved; a flight into the yard would also add model-only cells), the curb utility pole,
  the street sign on it.

Result: 4,620 triangles, 8 materials (MAT_BrickRed, MAT_Slate, MAT_RoofMembraneGrey, MAT_TrimOlive, MAT_WoodDeck,
MAT_Glass, MAT_CastStone, MAT_RailSteel), no signs. `hero.mjs verify --accept-iou` (same waiver): iou_lidar_tolerant 0.5556
(was 0.5513), roof median 0.042 / p95 0.073, cells_model_only 0, lidar_only 104, ok. Stats ok: SHADOW 156/3000,
COLLIDER 2416/16000.
