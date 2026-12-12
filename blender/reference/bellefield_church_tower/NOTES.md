# Bellefield Presbyterian Church bell tower: massing notes (pass 1)

OSM `way/104206036`, slug `bellefield_church_tower`, collection `BELLEFIELD_CHURCH_TOWER`. NE corner of Fifth Ave
and N Bellefield Ave (Oakland), in front of the curved SW corner of Bellefield Towers (hero `bellefield_towers`).
Operator is the University of Pittsburgh. **Not CMU: `cmu:false`.** It is the free-standing Gothic bell tower of the
1889 Bellefield Presbyterian Church (architect Frederick J. Osterling). The rest of the church was demolished in 1985,
and the tower was kept in front of the new office tower. OSM tags: sandstone, tan, `building:levels=4`, flat roof.

Script: `src/massing.py` (re-runnable, saves the file). The analysis helpers are `src/lidar_grid.py` (rotated height
map; it also writes `src/_pts.npy`), `src/walls.py` (wall-face positions per height band from side returns),
`src/finecheck.py` (point-level fit of the massing top) and `src/classify.py` (verify's lidar-only cells by source).

## Frame

The plan frame is **TH = 20.0°** CCW from east, origin **O = world (−539.40, 203.00)**. `u` runs ENE along the
Fifth Ave (S) face and `v` runs NNW along the N Bellefield Ave (W) face:
`x = −539.40 + u cos TH − v sin TH`, `y = 203.00 + u sin TH + v cos TH`. The minimum-area fit of the top returns
gives 19.75° and the OSM edges 21.3°. Bellefield Towers' frame is 18.8°, so the two are almost parallel.

Faces: **S = Fifth Ave** (normal heading ~160°), **W = N Bellefield Ave** (~250°), **E** faces the Fifth Ave plaza
toward Webster Hall (~70°), and **N** faces the Bellefield Towers lobby curve (~340°).

## Massing objects (17 closed, opaque objects; 312 tris)

| Object | Plan (u, v) | z | Evidence |
|---|---|---|---|
| `M_Shaft` | u −3.05..3.12, v −3.42..2.62 (6.17 × 6.04 m). World corners: SW (−541.10, 198.74), SE (−535.30, 200.85), NE (−537.36, 206.53), NW (−543.16, 204.42) | ground (9.09, i.e. DEM min − 0.6) to the roof deck **42.83** | Deck returns: median 42.83, p5 42.78. N-face wall returns sit at v 2.55–2.64 from 16 to 42 m, and E-face returns at u 2.9–3.15. W and S have no side returns; their lines come from the top-grid edges. |
| `M_Parapet` | 0.95 m ring on the shaft edge | 42.73..**43.63** | Rim returns form a ~1 m band: merlon tops 43.5–43.7 and crenel returns 43.0–43.2 (median 43.42). The massing is solid to the merlon tops. **The facade pass cuts the crenels** (about 0.55 m deep). |
| `M_Cornice` | 0.22 m proud of the shaft | 40.95..41.35 | Returns at 41.1–41.4 just outside the N and E parapet lines (v 2.64–2.85, u 3.12–3.20). This is the corbel table under the parapet. |
| `M_Turret` | round, centre u −2.60, v −3.05 (world (−540.80, 199.24)), r 0.75, 16 sides | ground to **46.13** | 17 returns at 45.97–46.15 over a 1.3 m disc (the lidar maximum, 46.15). Ring returns at 44.4–44.8 between them suggest a crenellated or pinnacled crown: merlons 46.1, gaps about 44.5. Street View shows a round stair turret engaged at the SW (Fifth / Bellefield) corner and rising above the parapet. |
| `M_Plinth` | 0.15 m proud | ground..10.70 | Water-table plinth (Street View). |
| `M_Buttress_{NW,NE,SE}_{face}_{0,1}` | 0.75 m wide on each face at the NW, NE and SE corners (6 buttresses × 2 stages) | stage 0: 0.45 m proud to 15.0; stage 1: 0.25 m proud to 19.0 | Street View shows stepped angle buttresses at the NW corner (W view) and the SE corner (S face, right edge). **Heights and depths are estimates**, because the lidar cannot see them under the trees and hedge. The NE pair is by symmetry, not observed. There is none at the SW corner, where the turret stands. |

Materials: `MAT_SandstoneRough` (0.62, 0.55, 0.45) on every wall, and `MAT_RoofMembraneDark` on the flat deck and the
turret top only. UVs are box-projected at 1 m.

### Fit (`src/finecheck.py`, raw points > 40 m)

Deck residual median +0.00 (p95 +0.56, where crenel and merlon inner faces lean in). Rim median −0.33: this is the
crenels, and it clears when the facade pass cuts them. Turret median −0.06. There are 27 points outside the plan:
21 are the cornice and parapet-coping returns on the N and E edges (covered by `M_Cornice`), 3 are an outlying corner
return, and **3 at 42.65–42.72 lie at u −3.1..−3.4, v −4.2..−4.6** (world about (−540.9, 197.8)), 1.3 m SSW of the
turret. In the Street View from Fifth Ave a **gargoyle / spout projects from the turret** at about parapet height. It
is not modelled in massing; the facade pass should add it as a detail (`cm_collide = 0`).

The deck has scattered returns at 28–38 m (u −1..0.5, v 1.8–2.5 and u 2.2, v 0): probably a roof hatch or an open
stair well over the belfry. No massing change.

## Elevations (Street View Nov / Dec 2024; nothing saved or traced)

Panos: `bzzuajGfai6RSms8Weqmkw` (40.44669, −79.95198, Nov 2024), headings 35 and 345 (the SW corner, S and W
faces); `3JJnbQdbLjvNSQrbWl9miw` (N Bellefield Ave, Nov 2024), heading 110 (the W face); `31H568cjlQKls4xLpEC9Tw`
(Fifth Ave E, Dec 2024), heading 300 (the S face and top, with the E face behind a red maple).

The whole tower is **rough-faced, coursed buff / grey-brown sandstone** (rock-faced ashlar) with smoother dressed
trim: hood moulds, string courses, colonnettes, copings. Stages from the bottom (heights are estimates except where
lidar is cited):

1. **Plinth** to about 10.7, with a chamfered water table.
2. **Ground stage** (to a string course at about 17):
   - **S face (Fifth Ave): main portal.** A pointed-arch doorway with a moulded hood, a traceried tympanum (a
     rosette / foiled circle) and a **red-painted panelled double door**. It sits right of centre: door centre about
     u +0.9 (world about (−537.4, 200.1)), uncertain by ±0.7 m. A short stone stair of about 4–5 risers runs along
     the face from the east, with stone cheek walls and a steel handrail, onto a landing. The sidewalk is at 9.75
     there, so the door sill is roughly 10.6–10.9.
   - **W face (N Bellefield Ave):** a large pointed window with plate tracery (a foiled rose over the lights) under
     a hood mould, with a **pair of small square-headed windows** under it at about 11.5–12.8.
   - **N and E faces:** not well seen. The N face is behind the Bellefield Towers lobby columns and the E face is
     behind the maple. Assume plain ashlar with a small lancet.
3. **Middle stage** (about 17–27): plain ashlar with a **3-light band of small square-headed windows** between
   colonnettes under a small gablet, at roughly 21–24 on the W and S faces. The buttresses end in weathered set-offs
   at about 15 and 19.
4. **Belfry** (lidar: N- and E-face returns recess by 0.3–0.5 m at **28–32**; the openings run about 27.5–34): on
   each face, **two tall louvered lancets** under one large pointed arch with a hood mould, colonnettes and a small
   oculus or foil in the head.
5. **Gallery stage** (lidar recess at **38–40** on the N face): an **arcade of 4 small round-headed openings** per
   face, between colonnettes, just under the cornice.
6. **Corbel table / cornice** at 40.95–41.35, then the **crenellated parapet** to 43.6. Merlons are about 0.55 m
   deep above crenels at about 43.05; count about 4–5 merlons per face.
7. **SW turret:** round, the full height from the plinth. It has string courses at the stage lines, a few slit
   windows, and a crown above the parapet to 46.1 with a gargoyle on its SW / W side.

Windows and openings are dark (louvers / recessed glass). There is no glazing that needs `Glass` naming, except
possibly the W tracery window (use `MAT_GlassDark`-style naming if it is glazed). There are **no signs on the tower**.
A small blue interpretive sign stands in the plaza on the E side (landscape, not this hero).

## Neighbours and the `bellefield_towers` interface

- **Clearance:** the nearest Bellefield Towers geometry (its slab, ribbon mullions and roof details at 20.6 m and
  above, round the curve) is **1.6 m** from the shaft's NE corner and about 1.4 m from `M_Cornice`. Its ground-floor
  lobby columns are 2.6 m away. The two heroes do not touch or overlap. Keep it that way: the facade pass must not
  add anything that projects more than about 1 m off the N or E faces above 20 m.
- Bellefield Towers' manifest has `hideProcedural: []` and documents that it does not hide this tower. This hero
  replaces the procedural `way/104206036` box (33.56 m tall, top 43.38) through its own OSM key, so **no
  `--hide`** is needed.
- **Ground and plaza (landscape hand-off, not this hero):** clipped **hedges** of about 1.5–2.3 m (lidar 11.3–12.3)
  wrap the W and NW sides, and a red maple stands at the E / SE side (lidar 17–24 m). There are low stone walls, a
  paved forecourt and the tower's front steps area on Fifth Ave. The ground falls from 10.25 at the N face to 9.75 at
  the S face (DEM).

## Lidar check (`hero.mjs verify`)

`roof_residual_median_abs` **0.04**, `roof_residual_p95_abs` **0.05** (only 3 cells qualify on a 25 m² footprint),
`cells_model_only_beyond_1m` **0**, `iou_osm` 0.556 (the OSM outline is 5.2 × 4.8 m; the lidar tower is 6.2 × 6.0
m), and `iou_lidar_tolerant` **0.4737** (70 lidar-only cells). Every lidar-only cell is something else inside
verify's 6 m band (`src/classify.py`):

| Source | Cells |
|---|---|
| Bellefield Towers slab and curve (DSM 41–42.6) | 40 |
| Trees: the maple E / SE of the tower and the street tree at the Fifth Ave curb (DSM 14–24); one cell (−541, 197) is DSM interpolation off the turret gargoyle (3 returns at 42.7) | 29 |
| Hedge (DSM < 4 m above grade) | 1 |

**Excluding them, `iou_lidar_tolerant` = 1.0000.** Suggested waiver for the export pass:
`--accept-iou "Bellefield Towers' slab and curve (40 cells) and the plaza maple, Fifth Ave street tree and hedge (30) lie inside verify's 6 m band around this 25 m2 footprint; excluding them iou_lidar_tolerant = 1.0, 0 model-only cells"`.

`hero.mjs stats`: 312 tris, 2 materials, `SHADOW_BELLEFIELD_CHURCH_TOWER` 312, `COLLIDER_BELLEFIELD_CHURCH_TOWER` 312, ok.

## Suggested viewpoints (for the manifest)

- `fifth-bellefield-corner`: x −541.5, y 185.2, heading 15, pitch 25 (the SW turret corner, S and W faces).
- `fifth-ave-east`: x −522.1, y 196.5, heading 285, pitch 20 (the S portal and the top).

## Uncertainties

- The W and S face lines rely on top-grid edges alone (no wall returns). The E line could be 0.05 m further out.
- Stage heights, buttress heights and the door position come from Street View proportions, not measurement.
- The turret crown form: whether 46.1 is a crenellated crown or a cap with a finial. The ring returns at 44.5
  suggest a crown.
- The N and E ground-stage openings are not seen.
- The roof deck may hold a hatch or an open well (low returns through it).

## Sources

- Father Pitt on the Bellefield church tower (https://fatherpitt.com/?p=6398): Gothic, Osterling, 1889, the church
  demolished in 1985 except for the tower.
- WESA, "Historic Bellefield tower demonstrates balance of preservation and progress"
  (https://www.wesa.fm/post/historic-bellefield-tower-demonstrates-balance-preservation-and-progress)
- Waymarking, "Bellefield Presbyterian Church, Pittsburgh PA"
  (https://www.waymarking.com/waymarks/WM771W_Bellefield_Presbyterian_Church_Pittsburgh_PA)
- USGS 3DEP PA_17County_D24 lidar (2024), via `ref.json`; OSM `way/104206036`.

# Facades (pass 2)

Script: `src/facades.py` (re-runnable; it re-runs `massing.py` in-process without saving, reworks three massing objects,
rebuilds every facade collection and saves). 14,370 triangles, 7 materials, 48 objects.

## Extra survey (Street View, Dec 2024; nothing saved or traced)

The pano `rh7RWkweeNXNsdY2Mcn95w` on Fifth Ave, straight in front of the portal (heading 345), settles the entrance. The
portal is **centred on the S face** and is not offset east. It sits under a **gabled hood** whose apex reaches almost to
the 3-light band. The **front steps face Fifth Ave directly**: a broad flight of about six risers runs the width of the
face, with a landing about 1 m deep at the door. The lower steps spread wider and curve round the turret base. One
handrail runs down the middle-right. The stair does not run along the face from the east as pass 1 guessed. The pano
`31H568cjlQKls4xLpEC9Tw` (Fifth Ave E) shows the gallery as **four tall round-headed arches** that fill the stage between
the belfry hood and the corbel table, so it is taller than the 38–40 lidar recess alone suggested.

## What was built

| Where | What | Numbers |
|---|---|---|
| `M_Shaft` (MASSING, rebuilt) | The shaft is still one closed solid, but every opening is now a real hole with stone jambs and a back plane. Nothing is pasted onto the wall, so there is no z-fighting, and the shadow and collider see the recesses. | See the openings below. Deck 42.83. |
| `M_Parapet` + `M_Merlon_0..11` (MASSING) | Crenels are cut: the ring rises to the crenel sill at **43.08**. There are 1.0 m corner merlons and two 0.85 m merlons per side (3 crenels of about 0.78–0.82 m per face), up to 43.63. | Point fit of the rim: median **−0.05** (was −0.33 before the crenels). |
| `M_Turret`, `M_TurretCorbel`, `M_TurretCrown`, `M_TurretMerlon_0..3` (MASSING) | The turret shaft (r 0.75) rises to 44.20. A corbel flare takes it out to r 0.92 at 44.65. The crown drum runs to a 45.70 deck, with four 60° merlons (r 0.52–0.92) to **46.13**. | Turret point median −0.07. |
| `FACADE_S` | Portal: a pointed arch 2.1 m wide, sill **10.80**, springing 13.45, apex 15.60, recess **0.55** deep. Inside it, a red panelled double door 1.9 × 2.43 m and a glazed tympanum with 7-spoke wheel tracery. Outside: jamb colonnettes, an archivolt, a hood mould with label stops, and a gabled hood to 18.9 with a finial. `Entrance_S_Steps` (collides): see Entrances. | |
| `FACADE_W` | Pointed window 2.2 m wide, 11.85–16.20, recess 0.30. Two small square-headed lights (12.05–13.05) split by a colonnette, and a traceried head with a centre mullion, two sub-arches and a 6-spoke rose. Hood mould, jamb colonnettes, sill. | |
| `FACADE_N`, `FACADE_E` | A small ground-stage lancet (12.6–14.75) with a hood. This is an assumption: neither face is seen at ground level. | |
| Every face | **3-light band**: 0.42 × 1.2 m lights at 20.75–21.95, recessed 0.22, on a corbelled shelf (20.45–20.72), with colonnettes and a lintel cornice (to 22.32; lidar shelf returns at 22.2–22.5 on N). **Belfry**: an arch 2.9 m wide, 27.55 → springing 31.70 → apex 34.30, recess 0.40. Behind it are two louvred lancets (0.84 m, 27.85–32.45, louvre slats every 0.22 m) and an oculus with a quatrefoil cross. It has a hood mould (apex 34.60; lidar 34.5–34.7 on N), label stops, jamb colonnettes and a centre colonnette. **Gallery**: 4 round-headed arches 0.64 m wide, 37.10–40.00, recessed 0.40, with 5 colonnettes and small hoods. | Face centres (s): S 0.20, N −0.20, E −0.40, W 0.35. On S and N this puts the axis at u +0.2, which matches the N hood-apex returns. |
| `TRIM_DETAIL` (cm_collide 0) | String courses at 27.30–27.55 and 36.82–37.07. A corbel table: corbels 0.2 m proud at a 0.45 m pitch, 40.55–40.95, under `M_Cornice`. Buttress set-offs at 15.0 and 19.0, with a gablet on each top stage. | |
| `TURRET_DETAIL` (cm_collide 0) | Turret plinth, string rings at 10.55, 20.45, 27.30 and 36.82, a crown drip ring, 5 slit lights with dressed surrounds on the SW facet, and the **gargoyle** at 42.3–42.9, pointing SSW to the 3 lidar returns. | |
| `ROOFS` (cm_collide 0) | Dressed copings on the merlons and on the crenel sills. | |
| `RAIL_DETAIL` (cm_collide 0) | The front-step handrail: steel, 3 posts, 0.92 m high. | |

Materials: `MAT_SandstoneRough` (walls), `MAT_SandstoneDressed` (0.69, 0.62, 0.51: hoods, strings, colonnettes, tracery,
copings), `MAT_RoofMembraneDark`, `MAT_StainedGlass` (as `st_paul_cathedral` and `first_baptist_church`),
`MAT_DoorRed` (as `heinz_memorial_chapel`), `MAT_Louvre`, and `MAT_IronBlack` (the handrail, and the dark backs of the
open gallery arches). The tower has no signs. UVs are box-projected at 1 m.

Nothing projects more than 0.26 m off the N or E faces above 20 m, so the 1.4–1.6 m clearance to `bellefield_towers`
is unchanged.

## Entrances

| Entrance | Faces | Door centre (world) | Sill | Approach |
|---|---|---|---|---|
| **Main portal** (the only public door) | S, Fifth Ave sidewalk | (−538.04, 199.85), u 0.20 | **10.80**. The landing is at 10.78 and the recess floor at 10.80. | `Entrance_S_Steps`: a landing 1.0 m deep across u −1.60..3.37, then **6 risers of 0.191 m** (5 treads of 0.33 m) straight down to the Fifth Ave paving at **9.63** (DEM at the foot). The foot of the flight is at v −6.07, world about (−536.6, 197.6). Each lower step is 0.1 m wider at each end. Every collider riser is ≤ 0.35. The recess is walkable up to the closed doors (0.55 m deep). |

## Landscape hand-off (not in this hero)

- **Fifth Ave forecourt paving** between the foot of the steps and the curb, about (−537, 196) to (−533, 192), and the
  low stone curb or cheek walls that curve round the bottom steps at both ends (Street View).
- **Clipped hedges**, 1.5–2.3 m tall (lidar 11.3–12.3), wrapping the W and NW sides along N Bellefield Ave. Also the
  low shrubs at the SE corner (lidar 12.1–12.2 at u 3.2–4.0, v −2.9..−4.2, world about (−536.0, 200.8)).
- The **red maple** on the E / SE side, and the Fifth Ave street tree.
- The blue **interpretive sign** on a post in the E plaza, about (−534, 199).

## Viewpoints (eye at 1.6 m over REF_terrain; renders in `renders/`)

- `fifth-ave-portal`: eye (−536.6, 191.0, 11.2), looking at the door (−538.9, 199.6, 12.5) (`renders/entrance.png`).
- `fifth-bellefield-corner`: eye (−549.1, 187.6, 11.1), target (−540.5, 200.5, 24) (`renders/sv_sw.png`; Street View `bzzuajGf…`).
- `fifth-ave-east`: eye (−516.1, 181.4, 10.8), target (−539.4, 203, 26) (`renders/sv_fifth_east.png`; Street View `31H568cj…`).
- `bellefield-ave`: eye (−556.2, 206.9, 11.7), target (−541.5, 202, 24) (`renders/sv_west.png`; Street View `3JJnbQdb…`).

## Check after the facades

- `hero.mjs verify`: `iou_lidar_tolerant` **0.4812** (massing 0.4737, so no regression; the steps fill one more cell).
  `roof_residual_median_abs` 0.04, p95 0.05, `cells_model_only_beyond_1m` 0, `iou_lidar` 0.3383, `iou_osm` 0.5435,
  `model_max_z` 46.13. The IoU waiver text above still applies (69 lidar-only cells: Bellefield Towers, trees, hedge).
- Point fit of the whole model (a BVH ray-cast down onto the raw returns above 40 m): deck median −0.00, rim −0.05,
  turret −0.07.
- `hero.mjs stats`: ok. 14,370 tris, 7 materials. `SHADOW` is **2896/3000**: the recessed shaft is the massing, so the
  shadow is close to budget. Do not add massing triangles without checking it. `COLLIDER` is 8630/16000.

## Uncertainties (facades)

- Stage heights come from the frontal Fifth Ave view scaled by face width (±10 %), cross-checked with lidar where it
  exists: the band shelf at 22.2–22.5, the belfry recess at 28–32, the hood apex at 34.6 and the gallery recess at 38–40.
- The N and E ground-stage lancets are assumed. The 3-light band is seen on S and W, and on N only through lidar. On
  E it is assumed.
- The crenel count (3 per face) and the 4-merlon turret crown are taken from the distant views.
- The lower steps' curved flare round the turret is simplified to straight steps that widen.
