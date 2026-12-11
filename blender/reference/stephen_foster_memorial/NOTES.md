# Stephen Foster Memorial: massing notes (pass 1)

University of Pittsburgh, 4301 Forbes Ave, on the Forbes side of the Cathedral of Learning lawn. **Not CMU: `cmu:false`.**
OSM way/121051329 (`building:levels=4`, which undercounts: the theatre is one tall volume over a basement theatre).
Charles Z. Klauder, 1935-37 (ground broken 13 Jan 1935, dedicated 2 Jun 1937). Gothic Revival, steel frame faced with
the same Indiana limestone as the Cathedral of Learning (about 35,000 cu ft of stone). Roofs are green-patina copper.
Inside: the 478-seat Charity Randall Theatre (proscenium, vaulted stone ceiling), the Henry Heymann Theatre (thrust
stage, about 150 seats, downstairs, with a tunnel to the Cathedral's loading-dock level), the Fred Kelly Lobby
(Samuel Yellin chandeliers, Connick glass), and in the left (west) wing the 12-sided Foster Shrine reached down a
corridor with five small casement windows.

Script: `src/massing.py` (re-runnable, saves the .blend). Fits: `src/fit_planes.py`, grids: `src/lidar_grid.py`
(`u0 u1 v0 v1 max|med|spread|n`, TH 14), lidar-only cell audit: `src/iou_cells.py -v`, height map: `src/plot_dsm.py`.
All run from `pipeline/`. Every number is from the 2024 USGS 3DEP points (QL1).

## Frame

Plan frame **TH = 14 deg** CCW from east (the building's axis; the Cathedral is on its own 43-deg-ish grid):
`x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`. +u = ENE along Forbes, +v = NNW towards the Cathedral.
The Forbes (main) front faces -v (SSE). Ground: 1.9-2.2 along the Forbes front and the west lawn, ~1.2-1.3 in the
sunken service yard on the east, 3.0-4.7 rising to the Cathedral terrace on the north (DEM is interpolated under
the building). All heights are Blender z (NAVD88 - 272).

Roof heights in the model are the robust point fits + `LIFT` 0.08 m: the 1 m DSM reads ~0.16 m over the point fits on
every roof including the flat ones (max of noisy returns); the model sits between the two.

## Objects (`STEPHEN_FOSTER_MEMORIAL_MASSING`, all closed; materials MAT_Limestone / MAT_CopperRoof / MAT_RoofMembrane)

| object | plan (u, v) | heights | world centre |
|---|---|---|---|
| `M_Auditorium` (Charity Randall Theatre) | octagon u -635.9..-615.05, v 9.4..30.5; 45-deg chamfers 3.6 m (south corners), 5.2 m (north) | cross-gable copper roof: ridge 24.0 along u at v 19.90 and along v at u -625.48, slopes 0.25-0.26, valleys on the diagonals; eaves ~21.3-22.5 on the faces | (-611.7, -132.0) |
| `M_NorthBlock` (stage / back block) | u -635.75..-617.49, v 26..41.75 (south part hidden in the auditorium); polygonal north end: (-617.49,36.5) (-619.6,39.5) (-623.8,41.75) (-629.45,41.75) (-633.65,39.5) (-635.75,36.5) | gable ridge 20.85 along v at u -626.62 (0.267 W, 0.277 E), eaves 18.38; hips 0.466 over every north edge | N face mid (-618.1, -111.1) |
| `M_Shrine` (Foster Shrine) | 12-gon, centre (-646.47, 18.24), apothem 6.18 (R 6.40), flat faces square to u/v (the W face is the OSM edge at u -652.6) | walls to eaves 13.88, 12-sided pyramid to 15.67 | (-631.7, -138.7) |
| `M_Link` (shrine corridor) | u -641.4..-635.5, v 12.4..26.0 | flat 7.13 | (-624.2, -135.8) |
| `M_Lobby`, `M_Lobby_E` (Fred Kelly Lobby) | u -632.5..-616.2, v 2.3 (3.8 east of u -619.3)..9.4 | 8.93 (copper, effectively flat: crown < 0.2 m) | |
| `M_LobbyEntrance` (Forbes entrance bay) | u -629.6..-619.3, v 0.3..2.3 | 9.28; 10.3 points at u -626 / -622 (pinnacles / gable crest) | S face mid (-606.0, -150.8) |
| `M_Lobby_SW`, `M_Lobby_SE` | u -632.5..-629.6 x v 0.4..2.3; u -619.3..-616.2 x v 1.4..3.8 | 7.68; 7.53 | |
| `M_EastAnnex` | u -615.3..-610.4, v 12.7..18.5 (outside the OSM outline) | 8.8 ring (1 m wide) round a recessed 8.0 centre at u -614.5..-612.5, v 14..16.5 (not modelled) | (-598.5, -133.1) |
| `M_EastDoor` | u -615.3..-611.8, v 24.0..27.2 | 5.0 (stair head / canopy at the theatre's east door, ground 1.2) | (-601.5, -123.6) |
| `M_NorthPorch` | u -630.1..-624.7, v 41.2..44.2 | 8.28 (ground 4.7; towards the Cathedral terrace) | (-619.2, -110.1) |

Triangles: 260 (shadow proxy 244, collider 244).

## For the facade pass

- **Material**: everything is Indiana limestone ashlar (MAT_Limestone, shared value with cathedral_of_learning).
  Roofs: patina copper (MAT_CopperRoof) on the auditorium, north block, shrine and lobby; the link, annex and porch
  roofs read flat/dark in the top-down imagery.
- **Auditorium** (the tall block seen from Forbes over the lobby): sheer limestone walls with stepped buttresses and
  tall pointed (lancet) windows on the long W and E faces; buttresses / small pinnacles at the octagon corners (the
  lidar shows extra height at the south chamfers, z 15-21 just outside the 3.6 m chamfer). The roof is a low cross gable
  whose 8 radiating lines (4 ridges, 4 diagonal valleys) are clear in the top-down imagery; copper standing seams run
  down-slope. A plain parapet/coping is likely on the faces (DSM edges sit ~0.3-0.6 m over the planes in places).
- **North block** (behind the auditorium, facing the Cathedral): lower (eaves 18.4), copper roof with a light
  skylight frame in the top-down imagery and a pale stone parapet; polygonal (apse-like) north end with buttresses.
  The sunken service yard on its east (ground ~1.3) has a wall at about z 5.4 along v 31-33 (u -617..-603, not modelled).
- **Shrine**: 12 faces, each about 3.3 m wide, lancet windows (Connick stained-glass medallions inside), copper
  12-sided low pyramid; a finial at the apex is possible (point max 15.9).
- **Link**: the corridor with five small casement windows, flat roof at 7.1, between shrine and theatre.
- **Lobby / Forbes front**: entrance bay (u -629.6..-619.3) projecting to v 0.3 with the double red doors up a flight
  of steps from Forbes (sidewalk ~1.9-2.1); the bay's parapet reads 9.2-9.3 with two 10.3 points at u -626 and -622
  (pinnacles or a gable crest; the oblique shows a small gable over the entrance). Lower flanking pieces (7.5-7.7) on
  both sides. Big trees stand in front of the west half of the front (the lidar-only cells at v < 0).
- Floors: the theatre is one volume over the basement Heymann Theatre; the north block has ~4 storeys of
  back-of-house (OSM levels 4); the lobby is one tall storey (eaves ~7 m over the Forbes sidewalk).

## Lidar check (`hero/verify.json`)

After the export pass (facades + Forbes steps): roof_residual_median_abs 0.115, p95 0.431, bias -0.073,
cells_model_only_beyond_1m 0, iou_lidar_tolerant 0.8757 (gate waived with `--accept-iou`), 158 lidar-only cells in
verify's grid. The Forbes steps and cheek walls now cover the 5 cells in front of the lobby that were lidar-only before,
so the old "158 of 163" wording is gone. `src/iou_cells.py -v` (plan approximation, now including the steps footprint)
sorts them: the crowns west and north-west of the shrine (HAG 11-19 m, above the shrine's 12 m eaves, z-std up to 3 m),
the street trees in front of the Forbes lobby (v < 0, HAG 5-9), a low ramp wall on the east (v 31-38) and shrubs south
of the link (HAG 2.5-4). No building cell is missing.

The `targets_missed` line is the IoU only. Verify's worst roof cells, (-607,-124) u -619.0 v 26.5, (-616,-140) u -631.6
v 13.2, (-604,-137) u -619.2 v 13.2 and (-621,-117) u -630.9 v 36.7, read 0.7-0.9 m over the model only because the DSM
keeps each cell's maximum return along the auditorium's diagonal valleys and the north block's NW hip, where the roof
changes slope inside the cell. The 1 m point medians there agree with the model within 0.25 m, so the roof planes are
left as they are.

## Sources

- Wikipedia, "Stephen Foster Memorial" (architect, dates, limestone, theatres, shrine, lobby).
- University of Pittsburgh tour, tour.pitt.edu "Stephen Foster Memorial".
- Google Maps 3D obliques (8 headings + top-down) and Street View (Sep 2026), reference only, nothing saved.

## Uncertainties

- The south chamfer corners: lidar shows a lower (z 15-21) element beyond the 3.6 m chamfer; whether it is a corner
  buttress/pinnacle cluster or a stepped roof corner needs a closer look in the facade pass.
- `M_EastAnnex` and `M_EastDoor` sit outside the OSM outline; lidar shows flat built roofs there, so they are kept.
- `M_NorthPorch` (z 8.3, ~3.5 m above the terrace) is only ~60 points; it may be a stair head / areaway enclosure.
- The lobby roof reads flat to 0.2 m; the oblique imagery suggests a very low copper roof with standing seams.

## Facades (pass 2)

Script: `src/facades.py` (re-runnable; re-runs `massing.py` in-process, then saves). Renders for the comparison:
`src/render_sun.py` (the stock `render_view.py` with the sun turned to suit the view; the stock sun at az 215 leaves
every south face in shadow). Views in `renders/f_*.png`: `f_front` (Forbes, eye 1.6 m over the far sidewalk, cf. the Sep
2026 Street View at h 346), `f_door` (the two doorways from the lower landing), `f_se` (Forbes / the east drive, cf. the
3D oblique at h 300), `f_west` (west lawn: shrine + link, cf. the oblique at h 70), `f_north` (Cathedral terrace),
`f_aerial`. Imagery is reference only; nothing was saved or traced.

Approach: the lidar wall line stays the massing face (w = 0). Stone detail sits proud of it (surrounds 0.16-0.18 m,
so every window has a real reveal), except the Forbes entrance bay, whose massing front is cut back from v 0.30 to the
door plane at v 1.65 and rebuilt as a 1.35 m deep limestone front with the two doorways through it.

Collections: `_FACADE_S/E/W/N/SHRINE` (stone that collides: plinths, buttresses, parapets, the entrance front, the
steps), `_TRIM_DETAIL` (surrounds, courses, copings, niches, gablets, pinnacles), `_WINDOW_DETAIL` (glass, doors),
`_RAIL_DETAIL`, `_ROOFS` (ridge / valley / hip caps, shrine finial), `_ROOF_DETAIL` (standing seams). The detail
collections have `cm_collide = 0`. Materials (6): MAT_Limestone, MAT_CopperRoof, MAT_RoofMembrane (massing), MAT_GlassDark
(the Connick stained glass reads dark), MAT_DarkBronze (leading bars, handrails, stage doors), MAT_DoorRed (the Forbes
doors). Triangles 15,456; collider 12,748; shadow 244.

What is modelled, by elevation:
- **Forbes (S)**: entrance bay with two pointed doorways (2.2 m clear, crown 4.6 m over the sill), each with an outer
  moulded order and an inner order in the 1.35 m reveal, red double doors with rails, strap hinges and ring pulls, a stone
  tympanum with a small pointed tracery panel, and over each a crocketed gablet (8.2 to 10.3 = the lidar tip points at
  u -626 / -622) with a roundel and a finial. Three slender pinnacled piers (both corners and between the doors), a hood
  course at 8.2, and a coping at 9.28. Flanking lobby pieces each have one lancet; the lobby W and E faces have two
  two-light lancets each (sill 4.1). Above, the auditorium S face has the big blind pointed arch (12.2 to 22.0, 7.2 m
  wide, two blind mullions) seen in every oblique and in Street View, the string course at 11.2 and a low coping
  following the gable.
- **Auditorium chamfers**: SE and SW carry 1.7 m buttresses (1.0 m deep to 11.4, 0.7 m above, weathered top 18.3-19.1,
  which matches the lidar returns of 15-18.9 just outside the chamfer line). Each has a canopied niche (13.0-16.9) with a
  gablet and a pinnacle to about 21. NE and NW only show over the north block and get a small parapet pinnacle.
- **Auditorium E / W**: blind arches centred on the gables (v 19.9; 11.6 to 21.9). On E, two small lancets low down
  between the annex and the east door.
- **North block**: two tiers of lancets on every exposed face (8.6-11.3 and 13.0-15.8), a tall two-light window
  over the north porch (9.6-16.2), stepped corner buttresses on the polygonal end, a course at 7.9 and a parapet at
  eaves + 0.45.
- **Shrine**: a two-light lancet (5.4-12.3; 7.7 on the two faces above the link) on 11 of the 12 faces (the E face is
  behind the link), stepped buttresses on the 10 free angles, a course, a parapet ring, 12 hip caps, standing seams and a
  finial.
- **Link**: five small casements (2 on S, 3 on W), as described on the Pitt tour.
- **East annex**: two storeys of square-headed windows, a course at 5.35, and a coping on the 8.8 parapet ring.
- **Roofs**: auditorium standing seams run down each slope of the cross gable, clipped at the four diagonal valleys.
  There are copper caps on both ridges (24.0) and valley flashings, plus north block seams and a ridge cap.
- **Heights vs lidar**: parapets are 0.35 m over the auditorium edges. The edge points sit 0-0.4 m over the roof planes,
  so this is a coping, not a tall parapet. Model max 24.34 vs DSM max 24.33.

## Entrances

| entrance | faces | plan (u, v) / world (x, y) | sill | what is modelled |
|---|---|---|---|---|
| Main (Charity Randall Theatre / lobby), two doorways | Forbes Ave sidewalk | u -626.6 and -622.3, door plane v 1.65 / door centre (-605.8, -151.4) | 3.35 | Recess 1.35 m deep with a walkable floor to the closed doors. Door landing (v 0.3 to -1.6, top 3.35), 6 risers x 0.15 (treads 0.33), a deep landing (v -3.25 to -6.9, top 2.45), 4 risers x 0.16 (treads 0.35) to the sidewalk at 1.82 (v -7.95). Stone cheek walls on both sides (tops 3.55 / 2.80; the lidar sees the E cheek top at 3.45-3.6 along u -619.06). Dark handrails on both edges of both flights. |
| East stage door | sunken service yard (east drive) | E face of the east door block, u -611.8, v 25.6 / (-599.6, -123.1) | about 1.37 | Pointed 1.6 m doorway with dark double leaves, a surround, and a 1.1 m threshold slab one 0.10 riser above the yard (grade 1.26). |
| North porch | Cathedral of Learning terrace | u -627.4, v 44.2 / (-619.5, -108.7) | about 4.82 | Pointed 1.8 m doorway, dark double leaves, tympanum panel, and a 1.2 m landing one 0.12 riser over the terrace (grade 4.70). Not seen in imagery (the Cathedral blocks every north view), so the door is assumed from the porch's massing. |

The Heymann Theatre tunnel to the Cathedral's loading dock and any accessible entrance are not visible from outside.
The accessible route is probably the east yard (level with the stage door); unconfirmed.
Sill levels: the Forbes sill is scaled from the head-on Street View (doors about 2.9 m, arch crown 4.6 m over the sill,
gablet tips 7.0 m over the sill = lidar 10.3, so the sill is 3.3-3.4). The bare-earth DEM is interpolated across the steps
(2.1-2.2 at the bay), so it is not used for the sill.

## Landscape hand-off

- Forbes frontage: planting beds with clipped shrubs on both sides of the steps (u -634..-630 and u -619..-612, v -8..0),
  the free-standing blue "Stephen Foster Memorial" Pitt sign on the sidewalk east of the steps (about u -617, v -11),
  and the street trees in front of the west lobby (the lidar-only cells).
- East drive / service yard (ground 1.2-1.4, u -612..-603, v 4..30) and the ramp wall up to the Cathedral terrace
  (about z 5.4 along v 31-33, u -617..-603).
- West lawn round the shrine (ground 2.0-2.3) and its big trees; the Cathedral terrace on the north (4.6-4.7).

## Facade open questions

- The north elevation and the north porch door are assumed (no imagery).
- The window pattern on the north block and the east annex is generic (tiers of lancets / square-headed windows) and
  comes from the 3D mesh only.
- The blind arches may hold real tracery or glazing; the imagery reads them as stone.
- The parapets on the shrine and the north block (0.45) are not checked against the lidar as closely as the auditorium's.
