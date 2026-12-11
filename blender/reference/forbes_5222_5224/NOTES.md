# 5222-5224 Forbes Avenue (OSM way/544174046), slug `forbes_5222_5224`: massing notes

A CMU-owned **two-storey red-brick twin house** (1928, ~158 m2 OSM footprint) on the SW side of Forbes Ave, between
Margaret Morrison St and Normlee Pl. It is a side-gabled house with the ridge parallel to the street. Two units sit side by
side along the street: 5222 is one half and 5224 the other, split at about v 4.98. Which half carries which number is
not confirmed. The roof is dark grey shingle with deep eaves. A wide shed dormer on the rear slope runs up to the ridge,
and there are two chimneys on the front slope next to the gable walls. A full-width front porch has a low shed roof
that meets the front wall just under the second-floor sills.

Neighbours (both private): **5216 Forbes** to the NW (orange-roof house, its wall ~2.5 m from ours) and **5228 Forbes**
to the SE (way/544174014, flat roof with a white parapet, ~3 m gap). The lot falls ~2.5 m from the rear yard to Forbes
Ave, so the front basement is exposed under the porch and the porch is reached by concrete stairs from a terraced lawn.
Street trees stand on the Forbes Ave verge in front (trees t4428, t4421). A tall canopy hangs over the rear yard.

Script: `src/massing.py` (re-runnable, runs the lidar check, saves). Helpers: `src/prof.py` (writes `src/_pts.npy`,
DEM table, 1 m max map), `src/map.py` (max / p50 / min / n grids: `uv run python map.py u0 u1 v0 v1 step stat`),
`src/fit.py` (roof / dormer / porch plane fits, wall lines, extents, chimneys),
`src/lidar_only.py` (IoU audit: classifies every lidar-only cell as neighbour / tree / other).

## Frame

`G`: origin O = (684.232, -334.442) (the OSM S corner), rotated **28.95 deg** CCW:
`u = dx cos + dy sin`, `v = -dx sin + dy cos` with dx = x - OX, dy = y - OY; `x = OX + u cos - v sin`,
`y = OY + u sin + v cos`. **+u points ENE, toward Forbes Ave: the street front is the +u face.** The rear is -u. The SE
gable wall is at v ~0 and the NW gable wall at v ~10. The OSM outline edges run at 30.8 deg, but both gable-wall lines
fit at -1.85 deg to them (123 + 164 wall returns, mad 0.06 m). G follows the lidar. In G the OSM outline is offset and
skewed by up to ~0.5 m.

Heights are `h = z - 20.61` (Z = NAVD88 - 272). Bare earth (DEM, h): rear yard **+1.0..+1.2** (u 0..2), mid-sides
+0.4 (u 6), front wall -0.8..-1.1 (u 13), porch front -1.3..-1.9 (u 16), sidewalk -2.4..-3.2 (u 22). The ground also
falls ~0.3-0.5 m from SE to NW. `Z_BASE` (body) = 18.98 (h -1.63), `Z_BASE_PORCH` = 18.09 (h -2.52).

World corners of the brick walls: rear-SE (685.34, -333.86), front-SE (695.53, -328.22), front-NW (690.68, -319.46),
rear-NW (680.49, -325.10). Porch roof front corners: SE (698.60, -326.95), NW (693.37, -317.50).

## What the lidar shows (USGS 3DEP 2024 QL1, 31,112 returns in ref.json)

| Element | Measured (G, h) | Evidence |
|---|---|---|
| SE gable wall | v **-0.03** | wall returns p10/50/90 -0.13 / -0.03 / 0.09 (123, h 1.7..6.8) |
| NW gable wall | v **9.99** | p10/50/90 9.88 / 9.99 / 10.12 (164 returns) |
| Rear wall | u **1.25** | 16 returns at u 1.06..1.59, h 2.6..4.7 (p50 1.24). The eave hides the upper wall |
| Front wall | u **12.90** | not seen directly. The porch-roof returns reach u 12.92 (h 5.1-5.3) under the main eave, so the wall is at or just behind that line |
| Main roof, rear slope | `h = 6.725 + 0.4493 u` | 573 returns, med abs res 0.033 (v term +0.0074 folded in at v 5) |
| Main roof, front slope | `h = 13.159 - 0.4446 u` | 914 returns, med abs res 0.024 (v term -0.0072 folded in) |
| Ridge | **u 7.20, h 9.96**, parallel to Forbes, ~24 deg pitch | intersection of the planes |
| Eaves | rear edge u **0.50** (h 6.95), front edge u **13.80** (h 7.02): overhang 0.75 rear, 0.90 front | roof-return extents (min 0.50 / max 13.86) |
| Rakes | v **-0.45** and **10.45**: 0.42 / 0.46 m past the gable walls | roof-return v extents (p2 -0.30 / p98 10.35, min -0.68 / max 10.69) |
| Rear shed dormer | v **2.45..7.15**, roof `h = 9.20 + 0.1038 u` from its eave u **0.80** (h 9.28) up to the ridge | 284 returns, med abs res 0.025, v min/max 2.41 / 7.18 |
| SE chimney | u 10.05..11.20, v -0.15..0.45, top **9.86** | 21 returns 0.3+ m above the front plane, top 9.82-9.87 |
| NW chimney (stub) | u 10.38..10.88, v 9.55..10.08, top **9.02** | 7 returns at h 8.89-9.03 |
| Porch roof | low shed, `h = 7.561 - 0.215 u` from u 13.40 to the front edge u **16.20** (**h 4.08**), v **-0.40..10.40**. It steepens next to the wall: (12.90, **5.20**) -> (13.40, 4.80) | 284 returns, med abs res 0.068. Returns at u 12.92..13.30 sit 0.3-0.6 m above the plane |

Roof fit of the massing: median abs residual 0.084 m, p95 0.386 m, bias -0.077 (a 1 m max-surface DSM over a 24 deg
slope reads high). Model-only cells: 0.

Tolerant IoU is 0.48 (waived in `hero/verify.json`). All 247 lidar-only cells lie outside the house. 102 belong to the
two neighbours inside the 6 m test ring. 137 are trees: the street trees in front and the rear-yard canopy. 8 are a
rear fence line at h ~3, shrubs by 5216's stoop and street-tree edges. Without the neighbour and tree cells the IoU is
**0.966** (`src/lidar_only.py`).

## Massing objects (`FORBES_5222_5224_MASSING`, 10 objects, 148 tris)

- `M_Body` (`MAT_BrickRed`): closed prism along v from -0.03 to 9.99. Section (u, h): base (1.25, -1.63) ->
  (12.90, -1.63) -> front wall top (12.90, roof_f - 0.22 = 7.20) -> under the ridge (7.20, 9.74) -> rear wall top
  (1.25, roof_r - 0.22 = 7.07). The gable triangles are brick.
- `M_Roof`: 0.22 m slab on the two planes, u 0.50..13.80, v -0.45..10.45. `MAT_RoofShingle` on top, `MAT_TrimWhite` on
  the fascias, soffits and rake ends. The facade pass should add the rake boards / bargeboards and gutters.
- `M_Dormer`: prism along v 2.45..7.15. Face at u 1.30 (assumed: the rear wall line + 0.05; the lidar cannot see it under
  the dormer eave). Roof from (0.80, 9.28) to (7.15, 9.94) at the ridge, with a 0.18 m fascia. Face / cheeks
  `MAT_SidingWhite` (Google 3D shows a light face; material unsure), roof `MAT_RoofShingle`.
- `M_Chimney_SE`, `M_Chimney_NW`: `MAT_BrickRed` boxes from h 7.6 (buried) to 9.86 / 9.02.
- `M_PorchDeck` (`MAT_Concrete`): u 12.88..16.00, v -0.03..9.99, from h -2.52 to the floor at **h 0.70**.
- `M_PorchPier_SE / _Mid / _NW` (`MAT_BrickRed`): u 15.55..16.00 at v -0.03..0.42, 4.76..5.20 and 9.54..9.99, from the
  floor up to the porch-roof underside.
- `M_PorchRoof`: 0.30 m slab on the measured profile (12.88, 5.20) -> (13.40, 4.80) -> (16.20, 4.08), v -0.40..10.40. Shingle top, `MAT_TrimWhite`
  fascia and soffit.

## For the facade pass (Street View Nov 2024 from Forbes Ave; Google 3D obliques)

Storeys (from the porch roof meeting the wall at h ~5.2 just under the second-floor sills, and 2 storeys to the eave):
**first floor h ~0.7, second floor h ~4.1, wall plate h ~7.0** (the eave soffit meets the front wall at h ~7.2). Treat these as +-0.4 m. The exposed basement (front)
runs from the lawn (h -1.0..-1.9) up to the porch floor.

**Front (+u, u 12.90), red brick.** Bay centres are estimated from a near-frontal Street View photo scaled to the
10.02 m wall, +-0.3 m:
- Second floor: 4 single 1-over-1 double-hung windows with white frames, about v **1.85, 4.45, 5.85, 8.50**
  (two per unit, paired near the party wall).
- First floor (behind the porch): SE unit has a wide triple window at v ~**1.7** (~2.2 m wide) and a white door at
  v ~**3.85**. The NW unit has a door at v ~**6.1** (mirrored, partly hidden by a tree) and a window at v ~**7.9**.
- Porch: brick piers and a low brick or iron railing between them, with black iron handrails on the stairs. Two
  concrete stairs go down to the lawn, roughly at v ~1.4 and ~5.4 (unclear). There is a concrete or stone base with
  basement windows under the porch floor.
- The eave soffit and fascia look white or light. The porch roof edge is a plain fascia.

**SE gable (v -0.03)**: red brick, with a few windows on each floor. The SE chimney stands on this wall line near the front.
**NW gable (v 9.99)**: red brick. The stub chimney is near the front. It faces 5216 across a ~2.5 m gap, so it is
rarely seen.
**Rear (-u, u 1.25)**: brick. The shed dormer above (face width 4.7 m) probably carries two or more windows, one or two
per unit. The rear is mostly hidden by trees in Google 3D. The rear yard is ~1 m above the front lawn, and a fence runs
along the SE line behind the house (h ~3).

## Uncertainties

- The front wall line (u 12.90, hidden under the eave and behind the porch roof).
- The porch floor (h 0.70), the pier positions and the stair positions are not in the lidar (they are below the 1.5 m
  mask). They come from Street View plus storey arithmetic.
- The dormer face position (u 1.30) and its siding colour.
- Which unit is 5222 and which is 5224 (probably 5222 = NW half next to 5216 and 5224 = SE half next to 5228, because the
  street numbers rise to the SE, but this is unconfirmed).

## Sources

- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024, QL1), via `ref.json`.
- Google Street View (Nov 2024) and Google Maps 3D obliques, used as reference only (not saved or traced).

## Facades (`src/facades.py`, re-runnable; re-execs massing.py, rebuilds every non-massing child collection, box UVs, lidar check, save)

Street View Nov 2024, used as reference only (nothing saved or traced):
- Pano `QoQoPqR4WdwwGQJJHDn2sA` (Forbes Ave in front, G u 30.0 / v 7.7), headings 225-252, shows the front head-on.
  `src/svcal.py` fits a pinhole camera (f 897 px, residual ~10 px) on the porch-roof front corners and the two front
  downspouts, then maps pixel readings onto the wall planes (+-0.2 m across). Heights come from the porch-roof fascia
  (lidar h 4.08 / 3.78) and window proportions, +-0.3 m.
- Panos `dQ2kcGL1LMLBBEkcj2fh7w` (5231 Forbes) and `xipf1E32ESanrgB-YpQuIA` (5230 Forbes) show the SE gable, its
  chimney and the porch from the SE.
- Google Maps 3D: the rear and the NW gable are hidden by trees.

**Unit numbers settled:** the plaque next to the SE door reads **5224**. So the SE half (v -0.03..4.98) is **5224** and the
NW half is **5222**. This corrects the massing guess.

**The porch is not symmetric.** The 5224 (SE) half of the full-width porch is **enclosed in brick** up to the porch roof.
The enclosure is solid at u 12.90..15.98, v -0.03..5.18, with skins at u 16.04 and v -0.09 / 5.24. It has:
- a wide 3-part window (narrow sash | picture | narrow sash) at v 0.56-2.85, h 1.85-3.40
- a white door with a storm door at v 3.45-4.40, sill 1.01, head 3.10, set in a limestone quoined surround with a stone
  head (v 3.17-4.70)
- the "5224" plaque under the window's NW end (SIGN_1)
- one window on its SE side

The 5222 (NW) half is an **open porch** (floor 0.70) with tan square columns: the massing NW pier, recoloured
`MAT_CastStone`, and a new middle column at v 6.84-7.24. A black iron rail runs along its front and NW side. 5222's
door is on the house front wall at v 5.30-6.20, with a stone step up from the porch floor. Two windows sit at v 7.67
and 8.90.

| Element | Value (G, h) | Source |
|---|---|---|
| Second-floor front windows | centres v 0.94 / 4.18 / 5.78 / 9.02, 0.90 wide, sill 5.30, head 6.75 | head-on; raw 0.70 / 4.00 / 5.61 / 8.77 made symmetric about the party wall. Sills clear the porch roof (5.20 at the wall) |
| First floor | door sills 1.01. Windows 1.85-3.40 | head-on, +-0.3 |
| Porch base | limestone band h 0.50-0.70, brick -0.05..0.50, the massing concrete below (CMU block in Street View) | head-on, heading 252 |
| Basement door | white, v 0.20-0.82, under the enclosure, left of stair A | head-on + 5230 view |
| Stair A (5224) | v 1.00-2.60. Climbs toward the house to a landing at h 0.35, then 2 steps NW to the door landing (h 0.86, v 3.20-5.05, iron guard on its front) | head-on |
| Stair B (5222) | v 5.25-6.35, straight up to the porch floor 0.70. CMU cheek walls and iron handrails on both stairs | head-on |
| Chimneys | corbelled top course, limestone cap, clay flue | 5230 / 5231 views |
| Gutters / downspouts | white K-gutters on the front, rear and porch-roof eaves. Downspouts: front corners (eave to porch roof), enclosure SE corner and NW porch corner (to the lawn), rear corners | head-on, SE views |

Materials (8, the pack budget): `MAT_BrickRed`, `MAT_RoofShingle`, `MAT_TrimWhite`, `MAT_SidingWhite`, `MAT_Concrete`
(from massing), plus `MAT_GlassDark` (shared dark sash glass), `MAT_MetalDark` (black iron rails) and `MAT_CastStone`
(limestone quoins, sills, band, columns, chimney caps; shared colour 0.80/0.77/0.69). Windows are 1-over-1 with white
frames, limestone sills and brick soldier-course lintels.

ASSUMED (not seen):
- the gable windows: on each gable, two a floor at u 3.30 / 9.20 and an attic window under the ridge. The SE attic
  window is seen from 5231 Forbes. The NW gable mirrors the SE.
- the whole rear: a door (with a concrete stoop) and a window per unit on the first floor, two windows per unit
  upstairs
- the four dormer windows on light siding
- one plumbing vent per unit on the rear slope
- the basement-door areaway pad

The stairs run out to where the treads meet the DEM lawn: A has 15 risers to u 21.0, B has 18 risers to u 20.8. Street
View suggests shorter flights (~10 risers) ending on a lawn bank. The 1 m DEM shows a steady slope instead, so the
flights follow the DEM to keep them grounded in the sim.

Collections: `FACADE_E` (front + enclosure front + porch base), `FACADE_S` / `_N` (gables, enclosure sides, base sides),
`FACADE_W` (rear), `FACADE_DORMER`, `PORCH` (enclosure solid, columns, stairs, landings; collide), `ROOFS` (chimney caps),
`TRIM_DETAIL` (frames, rails, gutters, downspouts, vents; `cm_collide = 0`), `SIGN_DETAIL` (SIGN_1 "5224").

Result: **3932 tris**, 34 objects, 8 materials. SHADOW is 148 tris and COLLIDER 2610, both ok. `hero.mjs verify` is
ok: true with the IoU waiver re-recorded. The lidar fit did not regress: roof median |res| 0.084, p95 0.386, bias
-0.077, model-only cells 0, tolerant IoU 0.4937 raw (0.4811 before; waived).

Comparison renders: `renders/fac_front.png` (the head-on pano spot), `fac_se5230.png` and `fac_se5231.png` (the SE
views), `fac_porch.png`, `fac_nw.png` and `fac_rear_air.png`.
