# First Baptist Church: massing notes (pass 1)

OSM way/121051838, 159 N Bellefield Ave at Bayard St (Oakland). Not a CMU building (`cmu:false`).
Bertram Grosvenor Goodhue, New York office of Cram, Goodhue & Ferguson; designed about 1909-10 and dedicated
28 April 1912. Perpendicular Gothic in pale (beige) limestone, with a grey-brown slate roof and a slender
green-patina copper flèche over the crossing. Stained glass is by Charles J. Connick.
Sources: PHLF "Architectural Glass in Pittsburgh" (phlf.org/?p=2956), Father Pitt (fatherpitt.com/tag/bertram-goodhue/),
American Architects and Buildings database (americanbuildings.org, project 108763). OSM tags: architect, building:colour=beige.
None of these sources gives a published spire height. The lidar tip is 69.5, which is 54.5 m (179 ft) above the 15.0 grade.

## Frame

`src/massing.py` uses the plan frame **TH = 43.5 deg** CCW from east (x = u cos TH - v sin TH, y = u sin TH + v cos TH).
The two nave slate planes, fitted at 43.5 deg, show no u gradient (`src/planes.py`). The OSM outline runs at about 43 deg.

- **+u** runs NE along the nave. The NE gable faces the lawn and the Bellefield Ave side. The SW chancel end sits about
  8 m from Schenley Place's NE wall (u -288.2).
- **+v** runs NW across the nave, toward Bayard St (the street centreline is at v 690.5).
- Grade is 14.2-14.8 on the south (Schenley Place / ISB side), about 15.2 at the NE end, and 16.0-16.5 on the north-west
  (Bayard St). All volumes start at G = 13.29 (lowest DEM minus 1 m).

Helpers in `src/`: `prep.py <deg>` writes `_pts.npy` / `_uvz.npy` and the footprint in u,v (`_fp_uv.txt`). `grid.py u0 u1 v0 v1 step [zmin]`
prints a max-z grid; its column labels drop the minus sign and are the cells' low edges. `planes.py` fits the roof planes.
`iou_cells.py` and `resid.py` (headless Blender) list the lidar-only cells and the per-cell roof residuals. `point_check.py` compares
the raw points with the model per part.

## Massing objects (FIRST_BAPTIST_CHURCH_MASSING, 34 objects, 454 tris)

| object | plan (u, v) | heights | notes |
|---|---|---|---|
| M_Nave, M_NaveRoof | u -276.3..-232.75, v 643.3..657.3 | eave/gutter 33.7, ridge **41.46** at v 650.4 | slate planes at 53.8 deg (1.364). The roof starts about 1.3 m inside the wall line, leaving a 33.7 gutter / parapet band |
| M_GableNE | u -233.65..-232.75 | coping apex 41.9 | NE (Bellefield-side) gable wall with the big Perpendicular window (Google 3D) |
| M_Chancel, M_ChancelRoof | u -279.6..-276.3, v 645.4..654.9 | same planes, **hipped** SW end (eave 35.1 on the end wall) | narrower than the nave by about 2 m. The lidar side eaves are about 33.3; the massing wall top is 34.98, so the facade pass can lower it |
| M_Transept, M_TransRoof | u -267.5..-256.3, v 638.7..661.9 | eave 33.7, ridge **39.5** along v at u -261.88 | ridge 2 m below the nave ridge. Both ends are gable walls (M_TransGable_S / _N), each with a big traceried window |
| M_Lantern | octagon apothem 1.6 at (u -261.75, v 650.4) | 38.0 -> 52.0 | copper lantern stage of the flèche (lidar is 3.2 m wide from 42 to 52) |
| M_Spire | apothem 1.3 -> 0 | 52.0 -> **69.6** | needle spire with crockets and a finial. The highest lidar return is 69.48 at (-261.96, 650.35); the cross or finial is thin and may stand a little higher |
| M_Stack | u -268.9..-266.4, v 639.8..643.4 | top **39.5** | tall square limestone chimney with a flue opening at the top, in the SW angle of nave and south transept (Google 3D) |
| M_AisleS | u -250.3..-233.9, v 641.4..643.3 | lean-to 20.6 -> 21.7 | low aisle under the four big south windows. Its green copper lean-to roofs sit between the buttresses |
| M_AisleN | u -256.3..-233.9, v 657.3..658.6 | lean-to 21.0 -> 22.2 | same on the north side |
| M_VestibuleSE | u -256.3..-250.3, v 638.7..643.3 | flat 21.35 | east of the south transept |
| M_LeanToSW | u -274.5..-267.5, v 641.9..643.3 | 21.0 -> 22.0 | strip on the south side west of the transept |
| M_PorchNE | u -232.95..-230.9, v 645.3..655.5 | flat 22.3 | shallow entrance porch / narthex across the NE gable foot (probable main entrance from the lawn walk) |
| M_PorchN, M_PorchN_Roof | u -239.5..-234.6, v 658.6..665.8 | eave 19.3, ridge 21.55 along v at u -237.05 | gabled north porch off the north aisle near the NE end. The lidar shows a clean symmetric gable |
| M_PorchS | u -255.0..-251.0, v 635.4..638.7 | flat 18.0 | low flat structure in front of the SE vestibule, about 3 m above grade (canopy, porch or stair cheeks; check Street View) |
| M_LowSW | u -283.6..-279.3, v 639.2..645.4 | flat 18.0 | low flat structure at the south-west, about 3 m above grade (same question) |
| M_AnnexSW (+ _Roof) | u -288.0..-279.6, v 645.1..655.4 | eave 21.9, ridge 23.4 | low one-storey block between the chancel end and Schenley Place. It is outside the OSM outline but exactly the width of the chancel. Lidar 21-24.5 (cell std 0.6, rougher than the roofs) |
| M_WingCore | u -267.6..-256.3, v 661.9..670.4 | flat **23.17** | parish-house wing on the Bayard St side, dark flat roof |
| M_WingW (+ _Roof) | u -274.0..-267.6, v 657.3..675.5 | eaves 22.2 (W) / 23.17 (E), ridge **26.07** along v at u -270.62 | gable end faces Bayard St at v 675.5 |
| M_WingN (+ _Roof) | u -267.6..-250.3, v 670.4..675.5 | eaves 21.9 (N) / 23.17 (S), ridge **25.17** along u at v 672.5 | front range on Bayard St |
| M_WingE (+ _Roof) | u -256.3..-250.3, v 658.6..672.5 | eaves 23.17 / 22.75, ridge 25.0 along v at u -253.3 | |
| M_WingCentre | u -264.3..-260.3, v 663.5..667.8 | 24.6 | raised block on the flat core (skylight or lantern) |
| M_Chimney_W / _E | (-269.1..-267.4, 669.0..671.3) / (-257.4..-255.6, 668.9..670.8) | 27.1 / 26.3 | |
| M_BayW | u -275.9..-274.0, v 663.8..667.3 | flat 20.6 | small bay on the wing's west wall |

Key points in world x/y (Blender X east, Y north): spire (-637.6, 291.6); NE porch (-615.9, 312.2); N porch (-630.3, 319.8);
S porch (-620.9, 286.8); S transept gable (-629.6, 283.0); N transept gable (-645.6, 299.9); chancel end (-650.4, 279.1);
stack (-635.8, 281.2); Bayard St wing gable (-661.3, 303.7).

## Elevations (for the facade pass)

From Google 3D obliques at 8 headings plus top-down, and one Street View photosphere on the Bayard side.

- **NE gable (Bellefield / lawn side, +u):** limestone gable with one very large Perpendicular window (multi-light, panel
  tracery) over the flat-roofed porch M_PorchNE. Slim pinnacled corner buttresses rise past the eave. The lawn and a curved walk
  lie in front of it.
- **SE side (nave, -v):** four tall Perpendicular windows in the bays u ≈ -256..-234. The buttresses step out between them (lidar
  pinnacle tops at 33.6, about 4.9 m apart). Small green copper lean-tos (M_AisleS) sit at the window sills. Further west are the
  south transept gable (one big traceried window), the square stack and the lower chancel / SW block.
- **NW side (nave, +v):** the same four bays over the north aisle. North buttress pinnacles sit at about u -257.6, -252.5, -247.6
  and -243.3 (top 33.6). The north transept gable rises above the parish-house wing.
- **Parish-house wing (Bayard St):** one-to-two-storey limestone with flat parapet walls, plain rectangular multi-pane
  windows (photosphere) and copper downpipes. The slate ranges have copper edges and ridges. The west range shows a gable end to Bayard St.
- **SW end:** hipped chancel roof. The low annex sits against Schenley Place.
- **Crossing:** the copper flèche has a lantern stage with corner pinnacles and tall louvred openings up to about 52, then an
  octagonal crocketed needle. Roof ridges carry copper (verdigris) ridge caps.
- Windows read as leaded glass in stone tracery; no glazed curtain walls.

## Materials (shared names)

`MAT_Limestone` (walls, gables, stack), `MAT_SlateBrown` (grey-brown slate, same name and value as st_paul_cathedral),
`MAT_CopperRoof` (flèche, aisle lean-tos, ridge caps), `MAT_RoofMembraneDark` (flat wing core, porches, vestibule).
Glass for the facade pass: use a `*Glass*` name (for example `MAT_GlassLeaded`) for the tracery windows.

## Lidar fit (hero.mjs verify)

`iou_lidar_tolerant` 0.970, `roof_residual_median_abs` 0.082, `roof_residual_p95_abs` 0.376, `cells_model_only_beyond_1m` 0
(all targets met). Only 42 cells are compared, all on the flat or low-pitch wing and porch roofs, because the 54 deg slate
planes fail the flat-cell filter. `src/point_check.py` checks the steep roofs against the raw points instead: nave median
-0.02 m, transepts -0.09 / -0.13, wing -0.03..-0.10, stack -0.04.

There are 46 lidar-only cells, and none of them is building:
- 36 are a tree off the NE end's south corner (u -233..-227, v 636..643, z 22-27, point spread 2-8 m);
- 9 are vegetation along Bayard St (u -275..-270, v 679-681, 3 m, spread 1.5-3), 4-5 m outside the outline;
- 1 is Schenley Place's wall (u -287.1).

## Uncertainties

- **M_AnnexSW, M_PorchS, M_LowSW** are modelled from the lidar only: flat or regular returns 3-8 m above grade, with edges
  that line up with the church. Street View should confirm whether they are porches, canopies or garden walls. If one turns out to
  be vegetation, removing it costs about 16-25 lidar cells (IoU drops to about 0.955).
- The chancel side eave is about 33.3 in the lidar, but the massing wall reaches 34.98, the height where the shared nave planes
  cross the narrower chancel walls.
- The spire tip is taken from a single lidar return (69.48). The cross or finial may add 0.5-1 m.
- Entrances are inferred from the massing and Google 3D. Check door positions and steps in Street View: NE porch, N porch,
  S porch, and the wing on Bayard St.

## Facades (pass 2)

Built by `src/facades.py` (re-runnable: it re-runs `massing.py` in-process, rebuilds the child collections, knifes every
window pane into the massing face it lies on and saves). Collections: `FIRST_BAPTIST_CHURCH_FACADE_{NE,SE,NW,SW}` (walls,
buttresses, porches, doors, steps: in the collider), `_ROOFS` (copper ridge rolls), and `_WINDOW_DETAIL`, `_TRIM_DETAIL`,
`_SPIRE_DETAIL`, `_RAIL_DETAIL` (collection property `cm_collide = 0`).

Survey: Google Street View, Nov 2024, from N Bellefield Ave in front of the NE gable (two panos) and at the SE corner, and
from Bayard St at three points. Google 3D obliques from the massing pass. Reference only: nothing was saved or traced.

Massing changes made in this pass (`src/massing.py`; the old file is `src/massing_prefacades.py.bak`):
- `M_GableNE` now runs from the ground, and `M_Nave` stops at u -233.65. The whole NE wall is one face, so the great window
  can be knifed into it. The outer shape is unchanged.
- `M_PorchS` is the small **white gabled shed** in front of the SE vestibule (Street View). Its walls reach 17.55 under a
  slate gable `M_PorchS_Roof` (ridge 18.25 along v at u -253.0), matching the lidar eaves 17.6 and ridge 18.2.

What is modelled:
- **NE gable (Bellefield):** clasping corner buttresses with octagonal pinnacles to 36.6 (lidar 35.6). The 6-light great
  window has two transoms, panel tracery and a hood mould, at z 23.3..35.9. Above it are a string course, a band of seven
  small lancets, plain coping and a cross.
- **NE entrance porch:** polygonal corner turrets with slit lights and shields, and a three-order portal with oak double
  doors, ring handles and a hanging lantern. Over the portal is a carved frieze of eight canopied panels with figures.
  Six steps with two handrails lead down to the landing.
- **Nave sides:** 5 buttresses a side at u -255.3, -249.75, -244.75, -239.75 and -235.0, taken from the lidar 33.6
  buttress tops on the NW side and mirrored on the SE side, which is under trees. The buttresses run from the ground
  through the lean-to and stop with gabled caps at the eave.
  - **Windows:** four 4-light Perpendicular windows a side at z 22.75..32.55. The NW bay next to the transept starts
    at 25.5, over the wing's east range. One more window a side sits west of the transept.
  - **Aisles:** one slit light per bay in the aisle wall.
  - **Eave:** a stone cornice and a copper gutter.
- **Transepts:** a 5-light window in each gable (the NW one sits over the wing roof), a gable lancet, coping, a cross and
  corner pinnacles. On the SE gable there are two lancets low down, clasping buttresses and a water table. Each transept
  arm has a lancet on its side walls.
- **Chancel:** a 2-light window on each side and a 4-light window over the annex at the SW end. The annex has 2-light
  windows. The low SW block has a coping and a small window.
- **Stack:** cap bands, a flue opening and a blind lancet panel.
- **Parish-house wing (Bayard St):**
  - **Front range:** four mullioned windows on the upper floor. The ground floor has one rectangular window and three
    pointed 2-light windows.
  - **West range gable:** a corbelled 3-sided oriel with merlons and a 3-light window under it.
  - **West face:** windows on the west face and in the one-storey bay.
  - **East face:** windows and a side door.
  - **Roofs and chimneys:** copper gutters, chimney caps.
- **Flèche:** louvred lancets with copper blades and gablets on the 8 lantern faces, copper corner pinnacles to 54.2, and
  bands and crockets on the needle. A ball and cross reach **70.57**, 1.1 m over the single 69.48 lidar return (NOTES open
  question: the finial is too thin for the lidar).
- **Roofs:** copper ridge rolls on the nave, the transept, the three wing ranges, the north porch and the annex.

### Entrances

Floor level Z_FL = **16.05**. On the NE front it is six risers over the 15.05 landing, and every church door sits at it.

| entrance | faces | world (x, y) | sill | approach (modelled) |
|---|---|---|---|---|
| Main portal, NE porch | NE: lawn landing / N Bellefield Ave | (-615.2, 312.8) | 16.05 | recess floor 0.6 m deep, then six equal risers of 0.165 (foot at u -228.65, ground 15.06) with two iron handrails |
| NW porch, Bayard door | NW: Bayard St lawn walk | (-630.3, 319.8) | 16.05 | landing 1.2 m, one riser to ground 15.74 (the DEM edge is here; the ground is taken from the clamped DEM edge) |
| NW porch, open arch | NE: north lawn | (-626.2, 319.1) | 15.75 | one step to ground 15.40. The arch is a dark recess; the porch is not walkable inside (no interiors) |
| SE porch, pointed oak door | SE: south lawn | (-612.3, 300.7) | 16.05 | landing 1.25 m deep with a parapet at its NE end, then five risers running down along the aisle wall to the SW (foot about (-614.7, 297.6), ground 15.07), cheek wall and handrail on the outer side |
| SE vestibule door | NE, along the SE aisle wall | (-622.1, 292.0) | 16.05 | landing 1.0 m, five risers going NE along the aisle wall (foot ground 15.12), cheek wall on the outer side (lidar about 17.1 there) |
| Wing side door (inferred) | NE: the garden between the wing and the N porch | (-638.4, 309.1) | about 15.76 (ground + 0.34) | landing 0.9 m and two risers |

The loading or service entrance and the Bayard St doors of the wing were not seen. The wing door above is inferred from
a dark arch in the Bayard NE pano and should be checked in review.

### Landscape hand-off

- **N Bellefield Ave front:** the broad stone flight from the Bellefield sidewalk (about 13.4-13.8) up through the lawn's
  stone retaining wall to the paved landing (15.05) in front of the porch steps. Centre about (-607, 320), about 10-12 m
  wide, with handrails. The landing itself is paved from u -228.65 out to the flight head, about (-611.6, 316.2).
- **Lawns:** the raised lawns NE and SE of the church behind the coursed limestone retaining wall along Bellefield, with
  clipped hedges about 2.3 m high either side of the porch (lidar 17.3-17.4) and a lamp post on the landing.
- **Paths:** the walk along the SE side from the Bellefield corner to the SE porch and vestibule steps, and on to the
  south-west. A lawn walk from Bayard St to the NW porch door.
- **Bayard St front:** lawn, red shrubs and a row of columnar evergreens along the wing front.

### Open points for review

- The SW annex and the low SW block could not be seen from any public pano; they are still lidar-only (left as in pass 1).
  The white shed (`M_PorchS`) is confirmed.
- The chancel walls still reach 34.98 against a lidar side eave of about 33.3 (left as massing).
- The SE porch is not in the lidar mask: there were no returns there under the tree, and it is seen only in Street View.
  It adds no model-only cells.
- Six-light / five-light tracery counts are from Street View at the available resolution.

### Facade check

- **Renders:** `renders/facades/{ne_front, ne_portal, bayard_ne, bayard_mid, se_side}.png` are EEVEE renders from the
  Street View pano positions, at eye height about 1.6 m over the street.
- **verify:** ok, all targets met:
  - iou_lidar_tolerant **0.971** (0.970 before the pass)
  - roof_residual_median_abs 0.089, p95 0.376
  - cells_model_only_beyond_1m 0, lidar-only 45
  - model_max_z 70.57
- **stats:** 28,418 triangles and 7 materials, with glass in `MAT_StainedGlass`. SHADOW is 482 tris; COLLIDER is 15,342
  tris, within the 16k budget but close to it.
