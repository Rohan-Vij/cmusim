# Central Catholic High School (`central_catholic`, OSM way/544174671): massing notes for the facade pass

This is the 1927 main building of Central Catholic High School, 4720 Fifth Ave. **It is not a CMU building**: set
`"cmu": false` in the manifest (data/heroes/README.md). The school's other buildings are already heroes and stand
apart from this one: the Zupancic STEM Center (`zupanic_stem`, about 30 m WSW across the Quad) and Alumni Hall
(`alumni_hall`, the gym on the lower campus). The Brother's House (way/544174672, u -63..-27 x v 160..190) and
Residence on Fifth (way/739910512) are separate OSM buildings and stay procedural. No other OSM way is part of the
main school building: its only `building:part` (way/1010489886, the SE annex) sits inside way/544174671 and is
replaced along with it, so `hideProcedural` stays empty.

- Built 1926-27 and dedicated on 11 Sep 1927 as Central District Catholic High School. Architect **Edward J. Weber**
  of Link, Weber & Bowers. The school calls the style "Flemish Gothic". It is a City of Pittsburgh historic landmark.
- **Materials: red-brown face brick, not yellow.** The task note said "yellow-brick", but the Google 3D obliques from
  8 headings and the Sep 2026 Street View on Fifth Ave all show dark red-brown brick (like Alumni Hall and the
  Zupancic STEM Center) with buff limestone trim: copings, belt courses, window surrounds and the entrance portal.
  The roofs are grey slate with green copper ridge and hip flashing. The lantern and spire are dark sheet metal.
- The geometry is the 2024 USGS 3DEP lidar only. The OSM outline is 0.6-1.6 m off in places; the tower front is
  drawn 1.8 m too far north. The imagery is reference only: nothing was saved or traced.

Sources for the manifest `sources`:

- https://fatherpitt.com/2021/07/23/central-catholic-high-school (1927, Edward J. Weber)
- https://sah-archipedia.org/node/16950 (Link, Weber and Bowers, 1926-27, 4720 5th Ave)
- https://www.centralcatholichs.com/students/handbook/about-central ("Flemish Gothic")
- https://phlf.org/?p=178 (city historic landmark)
- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024, QL1)

## Helpers in `src/`

Run the numpy helpers from `pipeline/` with `uv run python ../blender/reference/central_catholic/src/<x>.py`.

- `lidar_probe.py`: raster / dsm / box / hist / edges / grid over the raw points. Set the env `TH=5.1` for the plan frame.
- `fit_edges.py`, `turrets.py`: the wall-line and turret-circle fits behind the numbers below.
- `point_residual.py`: model roof planes against the RAW points. Main roof median +0.001, wing -0.001, tower hip
  +0.000.
- `iou_cells.py`: lidar-only DSM cells beyond the dilated massing, with point roughness (trees are rough).
- `verify_cells.py` (Blender): runs the kit's verify and lists every lidar-only / model-only cell in (u, v).
- `massing.py` (Blender): builds `CENTRAL_CATHOLIC_MASSING`. It can be re-run and saves the .blend.

## Frame

Plan frame **G**, TH = 5.1 deg CCW from east. u runs ENE along Fifth Ave, and v runs NNW, so +v is the Fifth Ave
front. Conversions: `x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`, `u = x cos TH + y sin TH`,
`v = -x sin TH + y cos TH`. Z is NAVD88 - 272 m. Every massing object sits at the identity transform, with its
vertices already in world coordinates.

Grade, from the DEM:

| where | grade z |
|---|---|
| Fifth Ave front at the portal (u -7.85, v 223) | +5.6 |
| W end (S Neville St side) | +4.0 |
| behind the tower, the Quad side (u -8, v 194) | +2.5 |
| E end of the main block | +1.7 |
| wing E side at the stair turret | +0.5 |
| wing S gable, the lower campus / parking lot | -1.9 |

Fifth Ave falls to the east and the site falls south to the lower campus. On the Fifth front, the ground floor is a
raised basement and the main floor is reached up the portal steps.

## Plan and heights (all lidar)

| object | what | plan (u, v) | z |
|---|---|---|---|
| `M_Main` | the long Fifth Ave block | u -43.95..28.20 x v 198.35..218.70 (72.2 x 20.35 m) | eaves 22.86, ridge 27.88 at v 208.55 (gable along u, slope 0.495) |
| `M_GableW` / `M_GableE` | brick gable parapets at both ends, 0.85 m thick, stone coping | at u -43.95 / 28.20 | apex 30.40, slope 0.65 |
| `M_Pinn_WS/WN/ES/EN` + caps | octagonal corner pinnacles on the gable ends | (-42.45 / 26.80, 200.20 / 216.90), r 0.9 | shaft to 27.3, cap to 28.8 |
| `M_Tower` | central entrance tower | u -15.60..-0.35 x v 196.40..220.40 (it projects 2.0 m N and S of the block) | parapet 26.0 |
| `M_TowerRoof` | steep slate hip roof | base u -14.285..-1.415 x v 197.515..219.085 at 26.0 | ridge 41.765 along v (v 203.95..212.65), slope 2.45 |
| `M_Lantern` / `M_LanternCap` / `M_Spire` | octagonal metal lantern on the ridge, then a cap and a spire | axis u -7.85, v 208.40 (x -26.34, y 206.88) | lantern 39.8..50.0, cap to 51.8, spire to 53.6 |
| `M_Turret_NW/NE/SW/SE` | round corner turrets, brick | centres u -13.35 / -2.40, v 197.05 / 219.85, r 2.35 | wall top 26.3 |
| `M_TurretCap_*` | conical slate caps | r 2.50 | apex 32.0 |
| `M_Portal` | stone entrance porch on Fifth Ave, between the N turrets | u -11.30..-4.40 x v 220.40..221.75 (x -27.5, y 220.2) | eave 12.2, gable apex 14.6 |
| `M_VestW` | gabled entrance porch centred on the W gable | u -46.10..-43.75 x v 207.0..211.9 | eave 7.7, ridge 9.1 |
| `M_VestE` | gabled one-storey vestibule on the E end | u 28.0..30.4 x v 207.3..212.3 | eave 6.6, ridge 9.2 |
| `M_Wing` | south wing on the E half, gable along v | u 10.10..27.85 x v 155.20..193.80 | eaves 14.2, ridge 18.7 at u 18.975 |
| `M_WingGableS` + `M_WingPinn_SW/SE` | the wing's S gable parapet with corner pinnacles | v 155.2..156.0; pinnacles at u 11.55 / 26.40, v 157.10 | gable to 19.0, pinnacles to 19.5 |
| `M_Link`, `M_LinkE` | link from the wing's N end to the main block | u 15.6..21.5 x v 193.5..198.45 | 17.15 / 15.5 |
| `M_LeanToW`, `M_LeanToE` | shed-roofed lean-tos either side of the link | u 10.9..15.6 / 21.5..25.4 x v 193.5..196.6 | 12.3 -> 8.7 / 11.0 -> 8.7 |
| `M_StairLink` | cross gable from the wing E wall to the stair turret | u 24.2..32.3 x v 183.6..189.2 | eave 12.9, ridge 16.1 along u at v 186.4 |
| `M_StairTurret` / `M_StairCap` | round stair turret on the wing's E side | centre u 32.30, v 186.40 (x 15.60, y 188.53), r 2.60 | wall 12.9, cone apex 20.4 |
| `M_StairVest` | shed-roofed entry N of the stair turret | u 27.55..32.6 x v 189.2..192.8 | 11.6 -> 7.3 |
| `M_AnnexSE` / `M_AnnexSE_Low` | flat one-storey annex on the wing's SE corner (OSM part way/1010489886) | u 27.55..31.5 x v 159.9..165.3 / 157.8..159.9 | 3.2 / 1.7 |

There are 43 objects and 1002 triangles, in four materials: `MAT_BrickRed`, `MAT_Slate`, `MAT_Limestone` and
`MAT_MetalGrey`. `MAT_BrickRed`, `MAT_Slate` and `MAT_Limestone` are the names Alumni Hall and Zupancic use for the
same real materials, so keep them.

## Elevations (from the 3D obliques and Street View; confirm the counts in Street View)

- **N, Fifth Ave (the main front).** It is symmetric about the tower axis. Each half of the block (u -43.95..-15.60
  and u -0.35..28.20, about 28.4 m each) has **6 bays** of tall window groups between brick piers. Each group is
  2-3 lites wide and runs up through the upper floors with spandrel panels and transoms, over a row of smaller
  raised-basement windows. The halves end in a pier and the pinnacled gable end. The eaves line at 22.86 carries a
  brick parapet with stone coping, which mostly hides the slate roof from the sidewalk.
  The **tower front** has a tall pointed-arch window group between the two round NW / NE turrets, which have
  narrow slit windows and conical slate caps. At its base is the stone **portal** (`M_Portal`): a pointed-arch
  doorway under a stone gable, reached by a flight of steps from Fifth Ave. The steps and the low brick-and-stone
  garden wall with piers along Fifth belong to landscaping, not the hero.
- **S, the Quad side.** The same 6 + 6 rhythm of tall windows. The tower's rear face has its own pair of turrets
  (SW / SE) and a tall pointed window. The rear tower face sits at v 196.40, 2.0 m proud of the block's rear wall.
- **W end (S Neville St / Residence on Fifth side).** A brick gable with stone coping and two corner pinnacles, a
  tall pointed window group up the centre, and the small gabled entrance porch (`M_VestW`) at its foot, with a
  curved path.
- **E end.** A gable like the W end. A one-storey gabled vestibule (`M_VestE`) has steps down to the E parking
  area.
- **South wing.** A long gabled hall: its E face has a row of small lower windows under tall pointed upper windows,
  which suggests a double-height room (auditorium or chapel; the use is unconfirmed). Its S gable has two pinnacles,
  a pointed window and a small pointed doorway / niche. The round stair turret on its E side has a cross gable and a
  curved flight of exterior steps at its base. The flat SE annex has a low parapet.
- **Roofs.** Grey slate on the main block, wing, tower hip and turret cones. The ridges and hips are capped in
  green copper. The tower roof has small dormer / louvre openings low on each face. The lantern is octagonal dark
  sheet metal, with a slender spire and finial to 53.6.

## Lidar check (`node scripts/hero.mjs verify central_catholic`)

`iou_lidar_tolerant` 0.959, `roof_residual_median_abs` 0.151, `roof_residual_p95_abs` 0.309, `roof_bias_median`
-0.149, `cells_model_only_beyond_1m` 0, `cells_lidar_only_beyond_1m` 113. The gate passes, but two targets are
missed narrowly. Both are explained below, and I checked both against the raw points.

- **IoU 0.959 (target 0.97): every lidar-only cluster is vegetation or a tent, not building.**
  - u 2..7 x v 162..190, hag 8-15, rough 0.4-2.0: the big tree in the Quad, west of the wing. Its crown overhangs
    the wing's W wall. It is the bulk of the misses.
  - u 8..10 x v 160..168, plus a strip along the block's S wall at u 1..10 x v 192..195, hag 2.2-4.6, sparse
    returns: a **long white peaked tent** along the wing's W wall, from near the S gable to the main block. It shows
    in the obliques but is mostly hidden under the tree in the lidar. It is fabric, so it is left out. The facade
    pass may add it as a light non-colliding detail, but it is probably not a permanent structure.
  - u -49..-45 x v 210..216, hag 3-4.4, p10-max spread about 1 m per cell: dense shrubs / small trees north of the
    W porch, visible in the Sep 2026 Street View.
  - u 26..32 x v 191..198 and v 216..221, hag 1.8-3.9: shrubs, the areaway and the steps around the E end.
  - u 28..30 x v 166..169, z 2.1-3.4 scattered: low walls / steps N of the SE annex. This is not a roof.
- **Roof median 0.151 (target 0.15).** This is the 1 m max-surface DSM riding above sloped roofs. Against the raw
  points the main roof's median residual is +0.001 (med |r| 0.08), the wing's -0.001 and the tower hip's +0.000. The
  worst cells are all just off the main ridge (v 210-211), where the DSM takes the ridge cap and the cell maximum on
  a 0.495 slope.

## Uncertainties for the facade pass

- The window counts per bay and the exact floor lines are from 3D obliques. Confirm them in Street View along Fifth
  Ave. A floor-to-floor of about 4.3 m above a raised basement fits the 17 m from Fifth Ave grade (+5.6) to the
  eaves (22.86).
- The tower roof dormers / louvres and the lantern's openings are not in the massing.
- The wing's use (auditorium / chapel / classrooms) and its N-end link details are unconfirmed. The link block is
  partly hidden by the tree in the imagery.
- Carved lettering: if the portal or the frieze carries the school name, it must be real font glyphs
  (`SIGN_<n>` with `text` and a `roman` style in data/signs.json, or a `(...)` note if it is not legible). Never
  model letters as strokes or boxes.

## Facades (pass 2, `src/facades.py`)

`facades.py` re-runs `massing.py` in-process (no save), insets the skinned massing faces, rebuilds every other child
collection of `CENTRAL_CATHOLIC` and saves. Collections: `_FACADE_N` / `_S` / `_W` / `_E` / `_WING_E` / `_WING_W` /
`_WING_S` (masonry skins with real reveals, buttresses, porch fronts, steps, `SIGN_1`), `_ROOFS` (copper caps, tower
dormers), `_WINDOW_DETAIL` and `_TRIM_DETAIL` (windows, doors, copings, string courses, turret rings and slits,
crosses; all `cm_collide = 0`).

**Imagery** (reference only, nothing saved or traced): Street View Sep 2026 on Fifth Ave at the portal (h 175 and
235), Street View Nov 2020 at the W end (h 85), a Dec 2016 photosphere at Fifth Ave / the E lot (h 215), plus the
massing pass's Google 3D obliques. The Quad side and the wing have no street-level imagery: the 3D view would not
load in this session, so they follow the massing notes and are marked as assumptions below.

**Massing edits.** `M_Main` (all four faces), `M_Tower` (N, S) and `M_Wing` (E, W, S) are pushed in by D = 0.30 m,
with the eave vertices lifted back onto their lidar roof planes (main 22.86 -> 23.01, wing 14.2 -> 14.35). `M_Portal`'s
front is pushed in 0.60 m and the porch fronts (`M_VestW` W, `M_VestE` E) 0.40 m. The skins rebuild the outline on
the lidar lines, so the plan is unchanged.

**Levels (Fifth Ave head-on view, 0.066 m/px between the coping, lidar 23.0-23.1, and the lawn, DEM 4.0-5.5):**

| what | z |
|---|---|
| window strips (sill .. top of the round lite heads) | 9.10 .. 20.50 |
| blue spandrel panels at the floor lines | 12.0-13.3, 16.3-17.5 |
| raised-basement windows (2 per bay, round heads) | N sill 5.4 (or grade + 0.45), S sill 4.0 .. crown 7.6 |
| pier caps / string course / parapet coping | 20.55-21.10 / 21.10-21.25 / 22.98-23.16 |
| tower window (3 lights, drop-pointed) | 12.0 .. crown 22.2 |
| portal threshold (top of the Fifth Ave steps), Tudor-arched doorway | 7.10, crown 11.0 |
| W / E gable lancets | sill 10.8, crown 20.75 |
| wing tall pointed windows / small lower windows | 6.0 .. 12.95 / 2.3 (or grade + 0.6) .. 3.9 |

**Bays.** The strip centres are the midpoints of the lidar pier returns proud of the N wall: W half u -39.55, -35.15,
-30.80, -26.35, -22.00, -17.65; E half 1.83, 6.20, 10.52, 14.97, 19.43, 23.80. Mirrored about the tower axis, the two
halves agree within 0.2 m. Each strip is 2.90 m wide: two round-headed lites under a flat stone head, with a 0.30 m
stone mullion, blue spandrels at the floor lines, white sash bars and a stone sill. The Quad side reuses the same
centres.

**Entrances.** Fifth Ave: a limestone frontispiece with side pinnacles, an apex finial, raking copings and a
0.6 m-deep Tudor arch. Inside are two pairs of dark doors with a stone trumeau, which carries the white "A" plate
(`SIGN_1`, `text` "A", seen in Street View). The landing (7.10) and the top 9-riser flight down to 5.6 are modelled.
The lower flight, the cheek walls, the gate piers and the garden wall belong to landscaping. W porch: a pointed door
at grade (3.95). E vestibule: a pointed door at 2.5, with a landing and 5 steps down to the south (2016 photo).
Assumed entrances: a pointed Quad door under the tower's rear window, a small pointed door in the wing's S gable, and
a door in the stair-entry's N face.

**Roofs.** Copper caps sit on the main and wing ridges and on the tower hip roof's ridge and four hips. Their tops are
flush with the lidar ridge line, because a cap 3 cm proud raised the roof median from 0.151 to 0.152. The tower roof
has four small louvred dormers (front 28.0-29.2, apex 29.6). There are finials on the turret cones and the stair cone,
and stone crosses on the W and E gable apexes. Each corner turret has stone rings at 24.2 and at its top.

**Materials (8, the pack limit):** `MAT_BrickRed`, `MAT_Slate`, `MAT_Limestone`, `MAT_MetalGrey` (darkened to
0.17-0.19, for the lantern, spire, doors and louvres), `MAT_Glass` (shared dark values), `MAT_WhiteMetal` (sash),
`MAT_SpandrelGlassBlue` (opaque blue floor-line panels) and `MAT_CopperRoof` (shared). Adding any other material
breaks the pack's 8-mesh budget.

**Not modelled.** The diaper (diamond) brick patterns on the turrets, parapet and porch gables (they would need a
texture). The tracery inside the tower window, which is simplified to mullions and bars. The garden wall and the gate
piers (landscaping). The fabric tent on the Quad.

**Uncertain, for the review.** The Quad-side elevations and the wing's details are not confirmed by street-level
imagery: the S strip rhythm, the S basement sills, the Quad door, the wing's bay pitch (4.675 m), its lower windows,
the buttresses and the S gable door. There may be a lower entrance level on the Quad side.

**Lidar check after the facades:** `iou_lidar_tolerant` 0.9612 (massing 0.959), `roof_residual_median_abs` 0.151
(unchanged), p95 0.309, bias -0.148, `cells_model_only_beyond_1m` 0, `cells_lidar_only_beyond_1m` 107 (was 113),
model max z 53.6. Stats: 20,415 triangles, 213 objects, 8 materials, SHADOW 1002 / 3000, COLLIDER 12,053 / 16,000,
ok true. Review renders are in `renders/review/` (`fifth_sv`, `fifth_w_eevee`, `west_sv`, `east_sv`, `quad_s`,
`wing_e`, `ne_air`, `sw_air`).
