# Morewood Gardens: massing notes (PASS 1, for the facade pass)

OSM way/544174675 (`building=dormitory`, 1060 Morewood Ave), slug `morewood_gardens`, collection
`MOREWOOD_GARDENS` > `MOREWOOD_GARDENS_MASSING` (27 closed volumes, 592 tris).
Script: `src/massing.py` (re-runnable, saves the .blend). Helpers (plain Python, run with `uv run python` from
`pipeline/`): `src/lidar_probe.py` (box / multi / prof / hist / img in the building frame), `src/charmap.py`
(1 m character map of lidar p90 z), `src/dsm_map.py` (DSM PNG + footprints). `src/classify_cells.py` (headless
Blender, read-only) splits the verify's lidar-only cells into neighbour / tree / solid.

## Frame

The building grid is rotated: TH = -24.3 deg. In the frame G, **u** runs along the wings toward Morewood Ave
(bearing about 114 deg, ESE) and **v** along the main slab (bearing about 24 deg, NNE):
`x = u cos TH - v sin TH`, `y = u sin TH + v cos TH` (the `W(u, v)` helper in `massing.py`). All plan numbers
below are G coordinates. In this note "west" = -u (the parking-lot / Tepper side), "east" = +u (Morewood Ave),
"south" = -v (Morewood E-Tower and Forbes), "north" = +v (Stever House side).

## Published facts

- Designed by Victor C. Farrar with Marks & Kann; bought from the Morewood Corporation by Carnegie Tech in
  summer 1946 for a little over $1M (the building's estimated cost was $3M); students moved in in fall 1948 (historicpittsburgh.org, MSP33 photo record).
  Originally a women's dormitory. Morewood E-Tower (way/1002531075, its own hero) was added on the south in 1961.
- CMU's largest residence hall today; houses upper-class students (cmu.edu/housing).
- No published storey count found. From the lidar: the main slab roof is 24.5 m above the median grade
  (11.35), which fits **8 storeys at about 3.0 m** plus a raised ground floor; the mansard wings have their
  eave at 21 m (7 storeys) with an attic storey inside the slate mansard. Confirm the window rows in Street View.

## Imagery survey: NOT DONE in the massing pass (done in the facades pass: see "Facades" below)

Google Maps would not render in this session: 3D Earth view showed "not available", satellite and Street View
tiles stayed blank (machine under load from other lanes). Material calls below come from the earlier lane's
notes in `massing.py` (dark red-brown brick, limestone trim, grey slate mansards, light flat roofs) and from
the lidar shapes. **The facade pass must do the 8-heading oblique + Street View survey** before detailing,
especially for window modules, entrances and the west-facade object (see Uncertainties).

## Massing (2024 USGS 3DEP QL1 lidar; G frame; z = NAVD88 - 272)

Grade: DEM 10.1-13.3, median 11.35. Every volume's base is 1 m below the lowest DEM cell under or around it
(z_base about 9.1-9.9), so walls run into the terrain.

| Object | G extent | Levels (z) | Notes |
|---|---|---|---|
| `M_MainTower` | 16-gon, u 142.2-162.8, v 124.2-179.2 (stepped west and east faces) | roof 35.85, crenellated brick parapet to 36.90 (0.45 thick, limestone band) | 8-storey west slab; world centre (201.2, 74.9) |
| `M_PH_Spine1..5`, `*Low` | boxes along u 147-157, v 137-168.6 | 38.3-39.84 | stair / elevator / mechanical penthouses on the slab spine |
| `M_Chimney_Roof1..3` | 1.5 x 1-2 m | 38.4-39.6 | chimneys on the slab roof |
| `M_Chimney_West` | u 141.9-144.4, v 151.5-154.0 | grade to 41.95 | tall brick stack on the west facade (the building's highest point) |
| `M_SE_Wing` | u 159.8-187.0, v 119.3-134.3 | eave 32.30, ridge 35.00 at 2.5 m in (0.8 m flat), down to a flat well 32.45 at 3.5 m in | slate mansard ring; world centre (210.2, 44.2) |
| `M_N_Wing` | u 159.8-186.4, v 170.3-190.8 (notched at the NW: u < 170.8 stops at v 185.0) | eave 32.30, ridge 35.00, well 32.55 | slate mansard; world centre (232.4, 91.1) |
| `M_SE_CrossGable`, `M_N_CrossGable` | u 165.6-170.6 / 164.2-168.8 | ridge 35.0 along v | cross gables inside the mansard wells |
| `M_SE_PH_Elevator`, `M_SE_PH_Stair`, `M_N_PH_Elevator`, `M_N_Chimney` | u 172-176 | 35.0-37.2 | penthouses / chimney in the wing wells |
| `M_Podium_West` | L: u 137.2-152.3, v 89.2-117.0, minus u < 143 above v 111.5 | roof 14.86, parapet 15.25 | 1-2 storey podium on the south-west (fixed in this pass: the roof continues north to the link at v 117.0, 762 pts p50 14.87) |
| `M_Podium_NW` | u 137.2-143.0, v 111.5-118.6 | 16.40 | lidar mixes 14.9 and 16.1-16.5 here: maybe rooftop plant on a 14.9 roof |
| `M_Podium_South` | u 152.3-157.0, v 89.2-118.6 | 17.63 | |
| `M_Podium_Link` | u 142.2-163.0, v 117.0-124.2 (+ u 157-163 down to v 107.4) | 17.08 (parapet about 17.6 on its south edge at v 117) | joins the podium to the slab |
| `M_Porch` | u 137.2-142.2, v 118.6-124.2 | 13.80 | low porch west of the link |
| `M_EntrancePavilion` | u 134.4-140.6, v 124.2-135.2 | eaves 14.0 (W) / 16.1 (E), ridge 17.1 along v | gabled front-door pavilion on the west (Google pin "Morewood Gardens Front Door" sits here); metal roof |
| `M_Podium_SE` | u 163.0-179.2, v 107.6-119.3 | 14.23 | 1-storey block south of the SE wing |

The courtyard (u 160-187, v 134-170) is open to Morewood Ave on the east and holds two large trees. The E-Tower
abuts the podium at v 88.7; nothing here crosses v 89.2.

Materials in the massing: `MAT_Brick`, `MAT_Limestone` (parapet bands / caps), `MAT_Slate` (mansards, gables),
`MAT_RoofMembrane` (flat roofs), `MAT_MetalPanel` (pavilion roof).

## Lidar check (`hero/verify.json`)

- roof median |r| 0.05 m, p95 0.38 m, bias -0.05, 0 model-only cells, max z 41.95 vs DSM 41.97.
- iou_lidar_tolerant 0.8875 (gate waived with `--accept-iou`; the reason is in verify.json). The 390
  lidar-only cells: 88 are Morewood E-Tower; 204 are rough tree crowns; about 88 more are courtyard and
  east-side crowns with few returns, whose top jumps 17-21 m from cell to cell; about 10 are the west-facade
  object below. Neighbour+tree-masked tolerant IoU is 0.969, about 0.997 with the courtyard crowns removed too.
- The largest roof residuals are on the mansard ridges (DSM 35.2 against the model's 32.5 well, a one-cell smear)
  and on the NW podium (u 142-143: DSM 16.0-16.5 vs 14.86, so the 16.4 block may reach about u 144).

## Uncertainties for the facade pass

1. **West-facade object** at u 138.3-140.8, v 148.8-155.4 (world about (190, 80)): flat top at 13.15
   (2.6 m above grade), 2.5 x 6.6 m. That is a 20 ft container, a trash compactor or a parked box truck.
   It is not modelled. Check it in imagery; if it is permanent it belongs with landscape/props, not the hero.
2. The north wing's east edge: points stop at u 185.8 with the ridge height, while the SE wing shows its eave
   at u 187.2. The north wing is set to u 186.4 as a compromise.
3. Window module, storey lines, entrance locations on the Morewood Ave ends of the wings, and the
   courtyard-side facades are all unsurveyed (see Imagery survey).
4. No architect drawings found; the cmu.edu/housing "Reimagine Morewood Gardens" (2015) and "Morewood
   memories" (2020) pages and CMU digital collections nodes 91465 / 91468 (exterior, lounge) are the best
   published photo sources for the manifest `sources`.

## Sources

- historicpittsburgh.org, pitt:MSP33.B010.F08.I05 (architects, 1946 purchase, 1948 occupancy)
- cmu.edu/housing/about-us/news/2020/morewood-gardens.html, cmu.edu/housing/about-us/news/2015/reimagine-morewood-gardens.html
- digitalcollections.library.cmu.edu/node/91465 (exterior photo)
- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024) via ref.json

## Facades (pass 2, resumed after a reboot, 2026-12-01)

Script: `src/facades.py` (re-runnable; it clears and rebuilds its own collections, reads every plan ring and level
from `massing.py`'s constant block, never edits `_MASSING`, and saves). Run it after `massing.py`:

    blender -b blender/morewood_gardens.blend --python blender/reference/morewood_gardens/src/facades.py

The first facade attempt built most of the skin before the reboot. This pass did the imagery survey the massing
pass could not, corrected the model to match it, and added the entrance, signage and service doors.

Collections under `MOREWOOD_GARDENS`: `_FACADE_S/_N/_W/_E` (brick / rubble-stone skin 0.18 m proud of the massing,
with recessed openings, limestone water tables, string courses, wing eave cornices, podium copings, gable fronts and
dormers; these collide), `_WINDOW_DETAIL` (sashes, glass, sills, limestone surrounds, half-timbering, door leaves,
pavilion mullions and sunshade, porch canopy; `cm_collide = 0`) and `_ROOFS` (`ROOF_Merlons_*` crenellated parapet
with limestone coping, `ROOF_Caps` on penthouses and chimneys). `SIGN_1` sits in `_FACADE_W`.

### Imagery survey (reference only, nothing saved)

Google Maps 3D obliques (headings 45 and 270, 2026 imagery) and Street View: Morewood Ave at the courtyard mouth
(Apr 2023, pano at local (247, 51)), Morewood Ave south (Apr 2023), the parking lot (Nov 2017, and Sep 2023 at
(154, 66)), the west service yard (Sep 2023, (181, 80)), the front entrance (Sep 2023, (171, 61)) and the north
drive (Sep 2023, (241, 108)).

- **Style**: Tudor-Gothic. Dark red-brown brick, limestone trim, white / cream double-hung sashes (singles and
  pairs) with limestone sills. The main slab has a crenellated parapet. The wings have slate mansards with small
  gabled dormers.
- **Wing ends on Morewood Ave**: 1 rubble-stone storey under a limestone water table, then 5 brick storeys to the
  32.3 eave. On each end a steep brick front gable (limestone coping and diamond) sits over a stack of
  limestone-framed windows: on the south part of the SE wing's end and on the courtyard side of the N wing's end.
  The rest of the end has a half-timbered top storey. This matches the model.
- **North faces** (N wing, main slab north end): where the grade drops, the rubble base is two storeys high, with a
  limestone course at the upper stone storey's sill and limestone surrounds round the stone-storey windows (added).
- **Main slab west (parking-lot) faces**: brick down to the grade, with no rubble base (corrected; the model had
  stone). Limestone courses run at 16.1 (over the ground-floor windows), at the 5th floor line (about 25.6, added)
  and over the top storey. The tall west stack rises from the grade.
- **West-facade object** (massing uncertainty 1): a **rust-red roll-off trash compactor** in a service yard by the
  west stack, with blue dumpsters, a steel door and a double service door at the lower-ground level. It is seen in
  Nov 2017, Sep 2023 and the 2026 3D imagery, so it is permanent. It is a prop (landscape), **not modelled in the
  hero**. The two doors are modelled at local 21.3 / 23.8 of wall `MAIN_13`, about v 148.0 / 145.5; the positions
  are about ±1 m. The verify waiver text now says "trash compactor" instead of "box truck".
- **Entrance**: the glazed pavilion (`M_EntrancePavilion`) is a lounge, not a vestibule. It has two tiers of
  cream-framed glazing, a louvred sunshade on raking brackets and a cream fascia, and **no door** (the old pavilion
  door was removed). The entrance is the glazed double door in the brick **porch** (`M_Porch`, west face) south of
  it, with a window to its right, under a white steel canopy with a corrugated roof (about 2.8-3.05 m, 2.05 m deep).
  The canopy also shows in the lidar: DSM 13.5-14.1 at u 136, v 119-123. A bronze plaque left of the door is
  `SIGN_1`.
- **NW podium block** (`M_Podium_NW`, 16.4; massing open point 3): a **cream vertical-louvre mechanical
  enclosure**, with no windows (modelled with `MAT_WhiteSteel` skin and fins). This explains the lidar's mix of
  16.1-16.5 (the enclosure) and 14.9 (the podium roof).
- **North wing east edge** (massing open point 2): the imagery cannot resolve it below 1 m. In the Morewood Ave pano
  both wing ends read as roughly in line, so u 186.4 stays as it is.

### Signs

| Object | Text | Where |
|---|---|---|
| `SIGN_1` | `Carnegie Mellon` / `^^The Margaret Cyert Center` / `^^for Early Education` / `^^and Program for Collaborative Learning` | bronze plaque, 0.6 x 0.8 m, left of the entrance door on the porch's west face. Read from the Sep 2023 pano. One word between "Margaret" and "Cyert" is illegible and left out. |

No building-name sign was seen on Morewood Ave or at the entrance.

### Doors (sill = local grade)

Courtyard door in the middle of the main slab's east face (`MAIN_05`, unverified: the large courtyard tree hides it).
Main entrance on the porch's west face (`M_Porch_03`). Two service doors in the west service yard (`MAIN_13`).

### Comparison renders

EEVEE, eye 1.6 m above the DEM, at the Street View pano spots: `sv_morewood`, `sv_lot`, `sv_yard`, `sv_north`,
`sv_door`. They are scratch renders and are not kept. They match the panos for the storey count, bands, rubble
base, gable bays, crenellations, the west stack, the pavilion, the porch canopy and the louvred block.

### Lidar check after facades (`hero/verify.json`)

- iou_lidar_tolerant 0.8993 (0.8987 before; waived, target 0.97 missed for the reasons in "Lidar check").
- roof median |r| 0.05 m, p95 0.38 m, 0 model-only cells, max z 41.97: no regression.
- Stats: 33,115 visual tris / 60k, 9 materials, `SIGN_1` ok, SHADOW 592, COLLIDER 1372.

### Open points for review / export

1. **Pavilion height**: the DSM over the pavilion's west half (u 135-136, v 125-131) reads 16.0-16.5. That fits
   taller glass walls (about 15.3) under a low-pitch hipped metal roof better than the massing's 14.0 eave and 45°
   roof. The lounge in the pano also reads two tiers tall. This is a massing fix; the facade glazing is squeezed
   into the current 14.0 eave.
2. **Louvre enclosure extent**: the worst roof cells at u 142-144, v 106-110 (DSM 16.0-16.5 against the podium's
   14.86) suggest the louvred enclosure reaches south to about v 106. This is a massing fix.
3. Half-timbering infill colour on the wing ends: the model uses limestone (cream) infill. The pano is
   low-resolution and could also be read as red-brown infill.
4. The service-yard trash compactor (u 138.3-140.8, v 148.8-155.4, top 13.15) belongs in the landscape props.
