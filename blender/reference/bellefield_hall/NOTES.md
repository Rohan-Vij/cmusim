# Bellefield Hall: massing notes (pass 1)

University of Pittsburgh, 315 S Bellefield Ave, OSM way/154108395. **Not CMU: `cmu:false`.**
Built 1924–26 as the Young Men's & Women's Hebrew Association (YM&WHA). Architect Benno Janssen. Italianate:
the design combines the Palazzo Piccolomini delle Papesse (Siena) with the Lee house at Stratford Hall (Virginia).
Flemish-bond brick over a high basement. The "high attic" (the tile hip ring) hid a flat roof used for sunbathing.
Samuel Yellin made the iron lanterns at the main entrance. About 110,000 sq ft: 676-seat auditorium (originally a
concert hall with a Spanish stalactite ceiling), gym, pool, studios and classrooms. OSM: 4 levels, brick,
`roof:shape=double_saltbox`.

Sources: en.wikipedia.org/wiki/Bellefield_Hall (architect, dates, Flemish bond, high basement, attic/sun roof, Yellin
lanterns). Google Maps 3D obliques at 8 headings plus top-down (reference only, nothing saved). 2024 USGS 3DEP lidar
in `ref.json`.

## Site and frame

- Block: S Bellefield Ave on the **west** (main front, facing Heinz Memorial Chapel), Filmore St on the **south**
  (facing the Pittsburgh Public Schools administration building), S Dithridge St on the **east**, and Winthrop St
  on the **north** (a narrow street against the Mellon Institute; trucks are parked along it).
- Plan frame TH = 5.7°: `x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`. u runs E along Filmore St, v runs N.
  The west front is skewed 13° to the plan (S Bellefield Ave): wall line `u = −0.2318 v − 458.18`.
- Grade falls 2.6 m to the SW. Ground just outside the walls (DEM): SW corner 5.09, S front centre 5.72,
  W entrance 5.80, NW 6.19, N centre 6.59, SE 6.86, E centre 7.18, NE 7.71. So the high basement shows most at
  the Bellefield/Filmore corner.

## Measured geometry (all lidar fits: src/fit_edges.py, src/fit_planes.py, src/grid2.py)

| Item | Plan (u, v) | z |
|---|---|---|
| Wall line | S v 66.35, N v 109.95, E u −418.4, W `u = −0.2318 v − 458.18` | ground → 21.4 (eave soffit, assumed) |
| Wall corners (world x, y) | SW (−477.81, 18.99), SE (−422.92, 24.47), NE (−427.25, 67.85), NW (−492.20, 61.37) | |
| Eave line (1.2 m overhang on all four sides) | S v 65.15, N v 111.15, E u −417.2, W `u = −0.2318 v − 459.42` | gutter band 22.10–22.14 |
| Outer tile slopes | pitch 0.514 (27°), plane 21.84 on the eave line (S, N, E; W 21.78) | |
| Ridge | S wing v ≈ 71.9, N wing v ≈ 103.3, W wing parallel to the skewed front about 6.2 m in; E wing flat-topped u −429.3..−423.85 | 25.28 (+0.04) |
| Inner tile slopes | pitch 0.52, falling to the inner flats: S to v 77.9 (21.95), N to v 97.9 (22.2 with a gutter/curb at v 98.0–98.75), E to the valley at u −433.9 (23.0) | |
| Inner court roof (auditorium/gym block below) | u −465.7..−443.6, v 77.9..97.9 (W edge wobbles −465.1..−465.9) | 19.95 |
| East inner flat (the old sun roof) | u −443.6..−434.6, v 76.7..99.2; 0.85 m step down to the E valley gutter | 23.85 |
| West inner strip | between the W wing slope and the court, u ≈ −470..−465.7 | 22.62 (falls 22.8 → 22.5 toward the court) |

The lidar sees a continuous roof at 19.95 across the court (about 14 m above grade), so it is a covered lower block,
not an open courtyard.

Roof objects (boxes; pick them up or replace them in the facade pass):
`M_Penthouse` u −442.2..−438.8, v 69.6..73.9, top 28.42 (stair/elevator head on the S wing, E end).
`M_Chimney_SE` u −447.4..−446.2, v 73.0..75.0, top 28.5 (tall brick stack at the SE inner corner; a lone return at
29.80 above it, probably a pipe or antenna, is left out). `M_Chimney_SE2` u −445.4..−443.3, v 74.6..75.6, 27.7.
`M_Chimney_E1` (26.8) and `M_Chimney_E2` (26.4) at v 72–74 on the SE hip. `M_Chimney_NE` u −427.5..−425.5,
v 98.5..100.5, 26.5. `M_Chimney_NW` u −474.3..−470, v 101.2..104.8, 26.2 (may be two stacks). `M_Stack_W1/W2` on
the west court edge, v 82–84 and v 92–94, 24.2. `M_Vent_E` on the E ridge flat, 26.42. `M_Unit_EFlat_S/N` on the
east flat, 24.6. `M_CourtUnit_*` (21.15–21.4) are rooftop units and a block in the SW corner of the court.

## Objects (collection BELLEFIELD_HALL_MASSING, 18 objects, 338 tris, all closed manifolds)

- `M_Base`: the brick body (wall polygon from ground_min − 0.6 to 21.4) with the court cut out of its top down to 19.99.
- `M_Roof`: the tile ring (eave polygon, 21.4 → outer planes, cap 25.32) plus the gutter band, minus the inner
  slopes and the court, plus the east flat and the west strip. Materials are set by normal: `MAT_RoofTileRed` on
  slopes, `MAT_RoofMembraneDark` on flats, `MAT_BrickRed` on walls.
- Roof boxes as listed above.

## For the facade pass

- **Materials:** dark red-brown brick in Flemish bond (`MAT_BrickRed`) on all four elevations; red clay-tile hip
  roof (`MAT_RoofTileRed`); stone trim (limestone, use the shared `MAT_Limestone`) at the main portal and probably at
  the sills, string course and basement water table. Check Street View for any stone or rustication on the basement.
  The eave is a deep (1.2 m) Italianate overhang, probably bracketed. Model the cornice and soffit from 21.4 to 22.1.
- **Main entrance:** centred on the **west front** (S Bellefield Ave), about u −478.6, v 88.15, world (−485.0, 40.2),
  grade 5.80. It is a tall round-arched portal with a stone surround, seen in the 45° and 90° obliques, with
  Yellin iron lanterns. The street trees in front stop at the entrance bay (v 85–92). Floor/sill level and any steps
  are not measured: get them from Street View (`landscape_context.py geo street -500 40 75`) and model steps or a
  landing down to the sidewalk.
- **Floors:** OSM gives 4 levels: a high basement plus 3 storeys under the 21.4 soffit. Wall height from grade is
  about 15.6 m at the entrance and 16.3 m at the SW corner, so roughly 4 × 3.9 m. Window modules and bay counts per
  elevation were not counted at massing time. The south front (Filmore St) shows regular rows of windows in the
  obliques. Count the bays from Street View.
- **Secondary doors:** likely on Filmore St (S) and S Dithridge St (E; the back has service and loading doors near
  the tall SE chimney). Unverified.
- **Roof:** the hips at the four outer corners and the valleys at the inner corners come straight out of the
  plane intersections in `M_Roof`. Ridge cap 25.32, wide on the E wing. Keep the lidar planes if the roof is
  rebuilt with tile detail.

## Lidar check (hero/verify.json)

Roof residual median 0.06 m, p95 0.345 m, bias −0.02, 0 model-only cells. Tolerant IoU is 0.932 because of 224
lidar-only cells, all outside the walls (src/lidar_only.py): 135 W are street-tree crowns over the Bellefield Ave
sidewalk 3–4 m off the eave (4–8 m above grade, rough, with a gap at the entrance); 59 N are trucks/trailers on
Winthrop St (a flat surface 4.7 m above grade at v 113–118, seen in the obliques); 23 S and 7 E are trees and
kerbside vehicles on Filmore St and S Dithridge St. Masking those gives a tolerant IoU of 1.0. Verify was run with
`--accept-iou` and this reason. The worst residual cells are the narrow valley gutter between the east flat and the
E wing (the 1 m DSM does not resolve the 1 m gutter at 23.0) and small bumps near the NW inner corner.

## Uncertainties

- Eave soffit height (21.4) and the cornice profile are assumed; the lidar shows only the 1.2 m overhang and the
  gutter at 22.1.
- What the penthouse is and which stacks are chimneys rather than vents is inferred from heights and the obliques.
- The court roof's curbs/skylights (the 20.8/22.2 pattern along v 98) are not modelled.
- The tree/vehicle classification of the lidar-only cells comes from point roughness and the obliques.

## Scripts (src/)

`massing.py` (re-runnable, saves), `fit_edges.py`, `fit_planes.py`, `grid2.py` (plan-frame height grid),
`lidar_grid.py`, `plot_dsm.py` (renders/dsm.png), `lidar_only.py` (classifies verify's lidar-only cells),
`check_closed.py` (manifold check).

## Facades (pass 2, src/facades.py)

Re-runnable: `blender -b blender/bellefield_hall.blend --python blender/reference/bellefield_hall/src/facades.py`
(re-runs massing.py in-process, rebuilds the facade collections, saves). 34,110 tris, 7 materials
(`MAT_BrickRed`, `MAT_RoofTileRed`, `MAT_RoofMembraneDark` from the massing, plus `MAT_Limestone`, `MAT_Glass`,
`MAT_TrimWhite`, `MAT_DarkBronze`, shared names and values). Collider 15,555 / 16,000, shadow 306 / 3,000.
Verify after the pass (same `--accept-iou` reason as the massing): tolerant IoU 0.933 (was 0.932), roof residual
median 0.065, p95 0.347, 0 model-only cells, gate ok; target miss is the tree/vehicle IoU explained above.

Collections: `BELLEFIELD_HALL_FACADE_{W,S,E,N}` (skins, bands, sills, keystones, glass, portal, landing, steps,
doors: all collide), `_ROOFS` (tile courses, hip and ridge rolls, chimney caps, cornice crown), `_WINDOW_DETAIL`
and `_TRIM_DETAIL` (frames, muntins, louvres, lanterns, rails, dentils, rustication faces, cartouche shield:
`cm_collide = 0` on the collections).

Imagery (reference only, nothing saved): Street View Dec 2024 (W front head-on from across S Bellefield Ave, and from
the Bellefield/Filmore corner), Nov 2024 (S front head-on and its east end, E front head-on from S Dithridge St),
Nov 2020 (SE corner). Heights were scaled from those views between the DEM grade and the lidar gutter (22.1), and
they agree on the W, S and E fronts within about 0.2 m. Winthrop St has no Street View, and the Google 3D mesh there is
hidden behind the Mellon Institute.

### How it is built
- The skin sits proud of the massing walls, so every opening is a real reveal. The limestone high basement is
  w 0..0.25 from below grade to the water table at 9.80 (level all round: 4.7 m of stone at the SW corner, 2.5 m on
  Dithridge St). Above it, the Flemish-bond brick skin is w 0..0.2 from 9.80 to the architrave at 20.35. Skin ends are
  mitred at the skewed corners.
- Mitred stone bands run round the plan: the water-table cap (9.58–9.84, broken at the portal), the string course
  (18.10–18.35), the architrave (20.35–20.57), a dentil course (one dentil every 0.34 m), the bed mould, and a cove out
  to the massing's 1.2 m eave at the 21.4 soffit. A crown face covers the massing gutter band (21.4–22.14).
- Levels: 1st-floor windows 10.10–13.55, 2nd floor 15.30–17.00, attic frieze 18.65–19.95, basement heads 8.65.
  Basement sills sit at 1.3–1.45 m below the head, and never less than 0.35 m above the lidar grade.
- The attic frieze alternates small windows (1.4 × 1.3) with brick panels framed in stone, each with five stone
  diamonds. This is the band of patterned panels under the cornice that shows on all three photographed fronts.
- Windows have glass on the massing wall plane, white frames, mullions and meeting rails, limestone sills, and
  keystones over the 1st floor. The S and N 1st-floor windows carry the white louvre (AC grille) panels in their heads
  that Street View shows on Filmore St.

### Elevations
- **West (S Bellefield Ave), the main front, 44.76 m.** It is symmetric about the portal axis (s 22.38 from the NW
  corner, v 88.15). The 1st and 2nd floors and the basement have 3 bays each side, at ±7.8, ±13.0 and ±18.2 m. The
  attic has 4 windows each side (±2.6 … ±18.2), with panels between them and at both ends.
  - The portal is a semicircular arch: intrados r 2.4, springing 13.64, rusticated limestone voussoirs out to
    r 4.2 (top 17.84, as measured). It has 13 jamb courses, a moulded architrave, a projecting keystone and impost
    blocks.
  - A scrolled cartouche with a shield rises from the keystone to the string course (16.55–19.45).
  - The glazed arch has bronze frames with 3 mullions and transoms at 11.3 and 13.64. Below it, 4 glass doors with
    bronze stiles and rails (1.2 m leaves, 5.95–8.85) stand under a transom bar.
  - On the jambs: dark bronze panels (6.25–8.7), and the two Yellin iron lanterns on brackets (9.15–10.05).
- **South (Filmore St), 55.16 m, 10 bays at 5.4 m.**
  - Bay 8 from the west is the stair bay: a narrow 1st-floor window, then an arched brick recess holding a
    round-headed 2nd-floor window.
  - Bay 10 (east end) has the wide 3-light windows and a grilled basement window.
  - Bay 7 has the steel service door at sidewalk grade with a lamp over it. The other basement openings are windows
    and two louvres.
- **East (S Dithridge St), 43.6 m, the concert-hall front.**
  - Five two-storey round-arched windows: 2.5 m wide, sill 12.05, springing 14.5, apex 15.75, 4 lights with 2
    transoms. Each sits in an arched brick recess (r 1.8) with a rowlock ring, a keystone and a brick apron panel
    below.
  - The end bays 16.5 m either side of centre each have a tall rectangular window in a recessed panel with a
    keystone, and a blind limestone oculus above it (r 0.8, centre 16.6).
  - In the attic frieze, the windows sit over the arches and the panels between and at the ends, as photographed.
    The basement has louvred vents under the arches.
- **North (Winthrop St), 65.27 m: not seen (assumed).** It uses 12 regular bays at 5.4 m with the S-front window set.
  Check it if imagery turns up; any loading door here is unmodelled.
- **Roofs.**
  - On the outer slopes, tile courses step every 0.17 m of rise (about 0.37 m along the 27° slope). Hip rolls run up
    the four hips and ridge rolls run along the cap's outer edge. These follow the massing's lidar planes exactly.
  - Limestone caps sit on every chimney and stack.
  - The inner slopes and flats are left as massed. They are not visible from the street.
- **No lettering** shows on any front in the imagery, so there is no `SIGN_*`. Pitt's free-standing building sign is
  part of the landscape hand-off below.

### Entrances
| Entrance | Faces | Plan (u, v) / world (x, y) | Sill | Notes |
|---|---|---|---|---|
| Main portal, 4 glass doors | S Bellefield Ave sidewalk (W) | (−478.61, 88.15) / (−485.0, 40.2) | 5.95 landing | DEM 5.88 at the wall, 5.68 at the step foot, 5.6 on the sidewalk. Landing 1.55 deep × 9.0 wide, then 1 tread (0.36 deep) and 2 risers of 0.154 to the sidewalk, all collide; a bronze centre handrail (no collide). |
| Level approach walk | S Bellefield Ave sidewalk, north of the portal | from the landing to (−481.56, 97.3) / (−488.8, 49.0) | 5.93 | The walk runs along the facade to where the sidewalk has risen to the landing level (DEM 5.90). Its outer edge has a 2-rail bronze railing, as in Street View. This is the step-free route to the doors. |
| Service door, steel | Filmore St sidewalk (S) | (−437.88, 66.35) / (−442.3, 22.5) | grade + 0.02 (≈ 6.07) | A single leaf at sidewalk level with a lamp above (S bay 7). |
| Basement areaway | S Dithridge St, near the SE corner | ≈ (−419, 70) | below grade | Street View 2020 shows a small grated areaway with a stair down to the basement next to the SE corner. Not modelled (it is below grade). |
| Loading / back doors | Winthrop St (N)? | — | — | Not seen (no imagery). Massing notes suggested service doors on the north and east; nothing like that is visible on the photographed E front. |

### Landscape hand-off
- Two cast-iron street lamps on the S Bellefield Ave sidewalk flank the entrance, about ±5 m either side of the portal
  axis at the curb side of the walk, around world (−489, 35) and (−491, 45).
- The street-tree row along S Bellefield Ave stops at the entrance bay. These are the lidar-only cells that are
  waived in verify.
- Pitt's blue building-name sign on posts stands at the Bellefield/Filmore corner, around world (−480, 14).
- There is a planting strip with low shrubs along the S Dithridge St base, a bike rack at the NW of the W front, and
  sidewalk paving all round.
- On Filmore St, the sidewalk against the base has parking meters and the utility pole near the SE corner.

### Open points for review
- Bay positions on the W and E fronts came from symmetric spacing checked against the head-on views. The S front has
  10 equal bays, inferred from a perpendicular wide-angle view plus the east-end view, so its exact count could be off
  by one.
- The north front is assumed throughout.
- The portal's dark side panels may be directory cases or polished granite. They are dark bronze here.
