# 5218 Forbes Ave. (`forbes_5218`, OSM way/544173747): massing notes for the facade pass

CMU-owned house (1931, 2.5 storeys, brick, ~96 m² footprint). It stands on the SW side of Forbes Ave between 5216
(NW, a lower brick house with a grey roof) and the larger grey-roofed block way/544174046 (SE, ~2.6 m gap). The lot
falls ~2.2 m from the back yard to the street, and the house sits up a long flight of front steps through clipped
hedges.

On the street it reads as a **dark red-brown brick house of two full storeys under a side-gabled brown shingle roof**.
The ridge runs parallel to Forbes Ave, so the eaves face the street and the back yard, and the two long side walls
(NW and SE) are tall brick gable walls. Both slopes carry a **wide shed dormer in white siding**. A **two-storey front
porch** fills the NW three quarters of the street front. Below is an open entry porch at the top of the steps, with
the front door. Above is an upper porch with a dark wood-panelled parapet under a shed roof that tucks under the main
fascia. A **tall chimney** rises on the SE wall near the front, and a **smaller chimney** on the NW wall just behind the
ridge. At the back, a **two-storey open porch** carries a roof deck with a railing that opens off the rear dormer. An
outside stair runs down from it to the yard.

Script: `src/massing.py` is re-runnable. It rebuilds `FORBES_5218_MASSING`, runs the lidar check and saves.
Helpers, which all read `ref.json` or `src/_pts.npy`:
- `src/prof.py [cell u0 u1 v0 v1]` writes `_pts.npy` and prints a height map plus the neighbours in G.
- `src/map.py u0 u1 v0 v1 [cell] [p50|max|min]` prints a height map in dm.
- `src/prof2.py` prints the robust roof-plane fits, the dormer edges per strip and the chimney points.
- `src/iou_cells.py [-v]` classifies every lidar-only verify cell and prints the masked IoU.

## Frame

- World: X east, Y north, Z = NAVD88 − 272.
- Grid G: origin O = (672.438, −317.176), the OSM W corner, rotated TH = −60.9°. The OSM ring is at −59.18°, but in
  that frame both long walls drift 0.4 m. At −60.9° the lidar wall lines are straight. u = dx·cos + dy·sin
  (+u = SE, from the NW wall toward the SE wall), v = −dx·sin + dy·cos (+v = NE, from the back yard toward Forbes).
  `G(u, v)` in massing.py converts to world.
- Heights: h = Z − 20.45 (the median bare earth). Grade is about h −0.9 at the front wall, +0.5 at mid-depth and
  +1.3 at the rear wall (DEM ring Z 19.28–22.38). `Z_BASE` = 18.98.
- Elevations: **NE = Forbes Ave front** (wall v 14.30), **SE side** (u 7.45, gable wall, toward the gap to
  way/544174046), **NW side** (u 0.20, gable wall, toward 5216, gap ~4 m), **SW = back yard** (v 1.35).

## Objects (`FORBES_5218_MASSING`, 140 tris, all closed and manifold with positive volume)

| Object | Extent in G | Heights h (Z = 20.45 + h) | Material |
|---|---|---|---|
| `M_Main` | u 0.20..7.45, v 1.35..14.30 | base −1.47; walls and gable triangles up to 0.12 m inside the roof shell (ridge 11.16) | `MAT_BrickRed` |
| `M_Roof` | u −0.40..8.05, v 0.70..14.85 | rear eave 6.755, ridge v 7.744 / h 11.277, front eave 6.78; 0.25 m shell | `MAT_RoofShingleBrown` top, `MAT_TrimWhite` fascia / soffit / rake ends |
| `M_DormerRear` | u 1.35..6.25, face v 1.65, roof edge v 0.80 | face from 7.21 to 9.22; roof 9.25 at the edge → joins the slope at v 6.27 / h 10.33 | `MAT_SidingWhite` face / cheeks, `MAT_RoofShingleBrown` roof, `MAT_TrimWhite` soffit / fascia |
| `M_DormerFront` | u 1.35..6.20, face v 13.05, roof edge v 14.20 | face from 7.77 to 9.20; roof 9.10 at the edge → joins the slope at v 9.08 / h 10.43 | as above |
| `M_Chimney_SE` | u 6.85..7.44, v 11.20..12.70 | top 11.20 | `MAT_BrickRed` |
| `M_Chimney_NW` | u 0.21..0.80, v 5.35..6.20 | top 11.30 | `MAT_BrickRed` |
| `M_PorchRoof` | u 0.20..5.55, v 14.30..16.70 | shed 6.40 (wall) → 5.45 (front), 0.25 m slab | `MAT_TrimWhite` edges, `MAT_RoofMembraneDark` top |
| `M_PorchFloor` | u 0.20..5.55, v 14.30..16.70 | upper-porch floor, top 3.78, 0.30 m slab | `MAT_TrimWhite` / `MAT_RoofMembraneDark` |
| `M_RearPorchDeck` | u 1.90..6.20, v −1.05..1.33 | roof deck top 6.71, 0.30 m slab | `MAT_TrimWhite` / `MAT_RoofMembraneDark` |
| `M_RearPorchFloor` | u 1.90..6.20, v −1.05..1.33 | upper-porch floor top 3.86, 0.30 m slab | `MAT_TrimWhite` / `MAT_RoofMembraneDark` |

World corners of the walls: NW-rear (673.71, −316.69), SE-rear (677.24, −323.03), SE-front (688.56, −316.73),
NW-front (685.03, −310.40). Ridge from (679.01, −313.06) on the NW rake to (683.12, −320.44) on the SE rake.
Front-dormer face centre (685.68, −314.13), rear-dormer face centre (675.73, −319.69). Front porch outer corners
NW (687.13, −309.23) and SE (689.73, −313.90). Rear porch outer corners NW (672.44, −319.35) and SE (674.54, −323.10).
Chimney centres: SE (686.36, −317.61), NW (677.73, −314.80).

## Lidar measurements (USGS 3DEP 2024 QL1; `prof2.py` robust lstsq, median |res|)

- **Side walls** (wall-face returns h 1–6.4, per 2 m strip): NW u 0.18–0.29 (median 0.24) → 0.20. SE u 7.42–7.46
  → 7.45. Width 7.25 m.
- **Rear wall** v 1.35: the NW-wall returns start at v 1.38, and rear-face returns sit at v 1.37–1.61. **Front wall**
  v 14.30: the side-wall returns of the house end at v 14.25, and two face returns are at 14.17 / 14.32. Depth 12.95 m.
- **Rear slope:** h = 6.305 + 0.642v (295 returns, 0.035; 32.7°). **Front slope:** h = 16.176 − 0.6326v (280, 0.036;
  32.3°). The u terms are < 0.011, so both are level along the ridge. The ridge-band returns read 11.05–11.2 against
  the 11.28 plane intersection, because the cap is rounded inside the 0.3 m lidar footprint.
- **Overhangs:** rear eave v 0.65–0.94 → 0.70, front eave 14.59–14.90 → 14.85, rakes −0.29..−0.52 → −0.40 and
  7.91..8.09 → 8.05. So there are 0.55–0.65 m boxed eaves and rakes all round.
- **Rear dormer:** h = 9.091 + 0.198v (336, 0.020; 11.2°). Side edges u 1.31–1.53 / 6.06–6.54 → 1.35..6.25. Roof edge
  v 0.79. Main-slope returns (h 6.85–7.4) run in under it to v 1.5–1.7, so the face is at v 1.65 (0.85 m overhang).
- **Front dormer:** h = 12.799 − 0.2605v (343, 0.023; 14.6°). Edges 1.27–1.75 / 5.83–6.25 → 1.35..6.20. Roof edge
  v 14.11–14.24 → 14.20. Main-slope returns on the plane (h 7.0–8.2) run back under it to v 13.0, so the face is at
  v 13.05 (1.15 m overhang). On Street View the dormer sits behind the main fascia under a deep boxed eave.
- **Chimney SE:** 20 returns u 6.99–7.60, v 11.32–12.60, h 11.03–11.27. **Chimney NW:** 8 returns u 0.04–0.56,
  v 5.49–6.09, h 10.57–11.38.
- **Front porch:** roof h = 12.105 + 0.021u − 0.399v (52, 0.035) over u 0.33–5.55, v 14.91–16.74. Upper-porch floor
  h = 3.572 + 0.026u (120, 0.033; p50 3.78) over u 0.30–5.35, v 14.33–16.55. These are oblique returns under the
  roof, so the upper porch is open above its parapet.
- **Rear porch:** deck h 6.71 (58, 0.042) over u 1.85–6.19, v −1.22..0.36. Railing returns h 7.5–7.7 (p50 7.56)
  round its edge. Upper floor h 3.86 (24 returns, u 1.9–3.6, v −1.0..0). Stair landing h 3.3 at u 1.8–2.9,
  v −2.45..−1.1 (19 returns).

## Lidar check (`hero.mjs verify`)

roof residual median 0.135 m, p95 0.27 m, bias −0.131 (30 cells). These are within target. The negative bias is the
1 m max-surface DSM on 32° slopes: the plane fits themselves have a median residual of 0.035. `cells_model_only_beyond_1m`
= 0. **iou_lidar_tolerant 0.536 misses the 0.95 gate**, and the export needs `--accept-iou`. None of the 159
lidar-only cells is this house (`src/iou_cells.py`):

- 87 tree canopy: the yard trees SE and S, and the street / yard trees in front.
- 26 are 5216 Forbes (way/544174416). Its side roofs run 1 m past its OSM ring to u −3.0.
- 19 are the SE neighbour way/544174046.
- 12 front-yard hedges and the low crown of the yard tree before the porch.
- 3 a shrub mass in the back yard NW of the rear porch.
- 12 DSM-only cells: the SE neighbour's eave at u 9.3–9.8 and front-yard vegetation.

Masked tolerant IoU 1.000. Suggested waiver text: "Tolerant IoU 0.54: none of the 159 lidar-only cells is this house
(src/iou_cells.py): 87 tree canopy, 26 the side roofs of 5216 Forbes (way/544174416) past its OSM ring, 19 the SE
neighbour way/544174046, 15 front/back-yard hedges and shrubs, 12 DSM-only neighbour eaves / vegetation; masked IoU 1.00".

## Facade pass: what each elevation needs (Street View Nov 2024, Google 3D)

- **Brick:** dark red-brown, running bond, on all four walls and both chimneys. Ground floor h ~0.3–3.3 and second
  floor ~3.3–6.4, from the porch floor at 3.78 and the rear upper floor at 3.86. The attic floor is at about the eave
  / rear-deck level, 6.7. A visible stone / concrete foundation base shows under the front, where grade falls to h −0.9.
- **NE front (Forbes):**
  - The front porch covers u 0.20–5.55. Below is the entry porch: the front door sits at the right (NW) of centre
    behind the top of a long concrete stair with handrails that comes up from the sidewalk through hedges, with
    brick / stone piers. Above is the upper porch: a dark wood-panelled parapet (~1 m) on the 3.78 floor, posts up to
    the shed roof, open above the parapet.
  - The brick strip u 5.55–7.45 has one window per floor.
  - The front dormer face (v 13.05, u 1.35–6.20) is white siding with a row of windows (about 3), under a deep boxed
    eave.
  - The main fascia (white) runs the full width at h ~6.6–6.8.
- **SE side gable wall:** brick to the 11.2 m peak, with windows on both floors. The tall chimney is near the front
  (v 11.2–12.7) and is flush inside the wall line in the massing. Its top is 2.6 m above the slope at that point.
  There are small attic windows in the gable.
- **NW side gable wall:** brick. Windows in 3 rows: ground, second, and two small attic windows in the gable
  (Google 3D). The chimney is behind the ridge (v 5.35–6.20). There is a side door near mid-depth (Google 3D shows a
  white door low on the NW wall toward the front).
- **SW rear:**
  - The rear dormer face (v 1.65, u 1.35–6.25) has white siding with a door out to the roof deck and windows.
  - The two-storey open rear porch (u 1.90–6.20, out to v −1.05) needs posts or brick piers, upper and lower porch
    railings, and a deck railing on top (h 6.71 → 7.6).
  - An outside stair goes down to the yard at u 1.8–2.9, v −2.45..−1.1.
  - The rear wall has brick and windows either side of the porch.
- **Roofs:** brown asphalt shingle on the main slopes and both dormer roofs. Google 3D reads it tan / light brown.
  White boxed fascias and soffits, and white rake boards on the gables. The porch roof and rear deck are dark
  membrane.

## Uncertainties

- The **garage** way/544173882 (32 m², G u −2.0..4.0, v −20.7..−15.3) is not modelled. DSM − DEM is 0.0–0.3 m over
  its whole ring, so there is no roof in the 2024 lidar, and Google 3D shows a parking pad with a car there. It is
  probably demolished. Recommend hiding it in the manifest (`--hide way/544173882`) so the sim does not draw a
  procedural garage that is gone.
- The window counts and the exact entry-porch layout come from one Street View pano at an angle (the 5220 pano)
  and from Google 3D. A street tree partly hides the porch.
- The NW chimney is small (8 returns). Its extent is ±0.15 m.
- Rear porch: whether the lower level is enclosed is not visible. Lidar sees the upper floor under the deck, so at
  least the upper level is open.
- Roof colour: Google 3D tan / orange-brown, possibly sun-washed. Brown shingle is assumed.

## Sources

- USGS 3DEP PA_17County_D24 lidar (Apr–May 2024, QL1) via `ref.json`.
- OSM way/544173747 (footprint), neighbours from `ref.json`.
- Google Street View Nov 2024 (pano at 5220 Forbes Ave, heading 225–239) and Google Maps 3D obliques at 8 headings
  plus top-down. Reference only, not saved.
- Year built (1931), storeys (2.5) and material (brick) are from the building brief for this hero.

## Facades (`src/facades.py`, re-runnable; re-execs massing.py, rebuilds every non-massing child collection, box UVs, lidar check, save)

**It is a duplex, 5218-5220.** Under the front porch there are two doors side by side: **5220** on the SE (dark door
behind a black iron security gate) and **5218** on the NW (dark door, glass upper panel). The numbers are painted
vertically on the lower porch posts. They are modelled as `SIGN_1` ("5220", middle post) and `SIGN_2` ("5218", NW corner
post), with text `5\n2\n2\n0` / `5\n2\n1\n8` so the digits stack as on the posts.

Street View Nov 2024 was used as reference only (nothing saved or traced):
- Pano `8mIFbtbK5kZGCuzsFVlYpA` (Forbes Ave in front, G u 3.0 / v 30.7), headings 236-252. Shows the front head-on.
  `src/svfront.py` fits a pinhole on the two front corners (f 1670 px, heading 233.95, 3 px residual) and maps the
  readings onto the front plane (+-0.15 m across). Heights come from the pitch, with the camera height fitted on the main
  fascia (lidar 6.53). The upper-porch slab reads 0.2 m low, so the low readings were raised by ~0.15 (+-0.25 m).
- Pano `QoQoPqR4WdwwGQJJHDn2sA` (5221 Forbes, SE), heading 266. Shows the SE wall: 5 windows on each floor
  (`src/svmap.py`, centres v 4.77 / 6.68 / 8.28 / 10.22 / 11.78), one attic window under the ridge, the stone base, the
  meter at v 13.73, the front-corner downspout, and the porch and stair from the SE.
- Pano `Kvb2eamxpuOesZNKtoicgg` (5219 Forbes, NW), heading 215. Shows the NW wall: upper windows and two attic windows.
  The ground floor is behind a tall conifer.
- The rear is hidden by trees in every view. The rear porch, deck and stair are from the lidar; their openings and
  details are ASSUMED.

| Element | Value (G u / v, h) | Source |
|---|---|---|
| Levels | ground floor = porch floor = door sills h 1.00. Upper porch floor 3.78 (lidar). Rear grade ~1.0-1.2 | head-on (0.86 raw + bias), DEM |
| Front, SE brick strip | one window per floor, u 5.71-6.57 (0.86 wide). Ground 1.90-3.30, upper 4.85-6.20 | head-on |
| Front, under the porch | ground window u 4.20-4.90 (sill 2.50, behind the rail). Door 5220 u 2.38-3.25 with the iron gate. Door 5218 u 0.86-1.71, heads 3.05. Lamp and mailbox between the doors | head-on |
| Front, upper porch | windows u 4.18-4.92 and 2.52-3.25, 4.85-5.95 (under the porch roof, whose underside is 6.15 at the wall). A door at the NW end, u 0.87-1.69 (ASSUMED from a dark opening) | head-on, heading 252 |
| Front porch | brick base with a concrete floor/cap at 1.00. Dark square posts at u 5.40 / 3.60 / 0.35 (v 16.55) on both levels. Lower slatted rail (0.95). Upper parapet of dark vertical boards 0.14 with 4 cm gaps, 1.0 high, on the front and both ends. Dark beam over the upper-floor edge and a header under the shed roof, with 12 rafter tails | head-on, SE view |
| Front stair | wooden, u 1.15-2.85, 11 risers of 0.182 x 0.26 from 1.00 down to a concrete landing at -1.00 (v 19.30-20.40). Pale skirt boards, rail, balusters and newels. The concrete steps on down through the front yard to the sidewalk (-3.6) are landscaping and are not modelled | head-on, SE view, DEM |
| Front dormer | white siding, a pair of sash windows u 2.96-4.41, 8.10-9.00 | head-on, pitched up |
| SE wall | 5 + 5 windows 0.80 wide (ground 1.90-3.30, upper 4.85-6.20), attic window at the ridge 7.50-8.45. Meter box. Downspouts at the front corner and the rear corner (rear ASSUMED) | SE view |
| NW wall | windows at v 4.60 / 8.30 / 11.60 on both floors (ground floor ASSUMED, behind the conifer). Attic windows at v 4.00 / 10.60 (0.60). White side door at grade at v 12.85 with a concrete stoop. Downspouts at both corners | NW view, Google 3D |
| Stone base | rusticated stone (`MAT_Concrete`) from the base to h 0.30, 2 cm proud of the brick, on every wall. It shows ~1.2 m tall at the front corners where grade falls to -0.9 | SE view |
| Rear (ASSUMED) | a door per floor onto the porch at u 2.60, a window per floor at u 4.80, and a window per floor either side of the porch (u 1.05 and 6.83). Rear dormer: a door onto the roof deck at u 2.95 (7.45-9.10) and two windows | lidar shapes only |
| Rear porch | dark posts at u 1.99 / 4.05 / 6.11 (v -0.96). Slatted railings round the upper porch (3.86, open at the stair) and the roof deck (6.71 -> 7.59, lidar railing 7.56; the side rails stop short of the main-roof eave). Stair: 2 steps down off the upper porch to the lidar landing (3.32, u 1.90-2.90, v -2.45..-1.59), then 9 risers NW (-u) to the yard at u -0.18 (ASSUMED direction) | lidar |
| Roofs | white K-gutters on the front eave, the rear eave (not where the roof deck meets it) and the porch-roof edge. Chimneys get a corbelled top course, a concrete cap and a brick flue. One plumbing vent (ASSUMED) | head-on |

Materials (8, the pack budget): `MAT_BrickRed`, `MAT_RoofShingleBrown`, `MAT_TrimWhite`, `MAT_SidingWhite` and
`MAT_RoofMembraneDark` from massing, plus three shared ones. `MAT_GlassDark` is the sash glass. `MAT_Concrete` covers the
stone base, sills, thresholds, stair treads and chimney caps. `MAT_TrimDark` covers the dark-stained porch wood (posts,
parapet boards, rails, beams), the dark front doors, the iron gate and the rear porch. Windows are 1-over-1 with white
frames and meeting rails, stone sills and brick soldier lintels.

Collections: `FORBES_5218_FACADE_NE / SE / NW / SW` (brick skins 0.06 proud, openings recessed to the glass at 0.01),
`_DORMER`, `_PORCH`, `_REARPORCH` and `_ROOFS` collide. `_TRIM_DETAIL` (frames, slats, balusters, gutters, downspouts,
rafter tails, flues) and `_SIGN_DETAIL` are `cm_collide = 0`.

Result: **5839 triangles** (budget 60k). Shadow proxy 140, collider 3813, 8 materials. The lidar check is unchanged from the
massing pass: tolerant IoU 0.5364 (waiver as above), roof residual median 0.135 m / p95 0.27 m, model-only cells 0.
`model_max_z` is 31.99 against 31.62 because of the chimney flues.

Check renders are in `renders/` (EEVEE, eye 1.6 m above the DEM at each pano): `fac_front.png`, `fac_se.png`,
`fac_nw.png`, `fac_porch.png` and an aerial `fac_rear.png`. The front, SE and NW views match the panos for the bay
layout, the porch and stair, the dormer and the chimney.

Open points for review:
- The upper-porch NW door, the whole rear (openings, porch colour, the direction of the stair) and the NW ground floor
  are assumed.
- The front dormer may have a third window hidden by the street tree. Two are clearly visible.
- The porch-roof edge keeps the massing's white trim. In Street View it reads as a dark beam with rafter tails below a
  white main fascia, so a dark header and tails were added under it.
