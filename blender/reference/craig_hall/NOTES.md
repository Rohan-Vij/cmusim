# Craig Hall (University of Pittsburgh): massing notes for the facade pass

OSM way/154387896, 200 S Craig St (west side of S Craig St, at the corner of Henry St). Slug `craig_hall`, collection
`CRAIG_HALL`. **Not CMU: the manifest needs `cmu:false`.** OSM tags: `building=university`, `building:levels=5`,
`operator=University of Pittsburgh`. It is a Pitt office building that houses HR (employment, payroll, benefits) and
University Communications. Pitt acquired it in **1988**, and Wikipedia's list of Pitt buildings gives its style as "Modern".
No architect or construction year is published. The Pitt EH&S occupant handbook lists it as open on weekdays.

Script: `src/massing.py` is re-runnable and rebuilds `CRAIG_HALL_MASSING`. Helpers: `src/_q.py` (rotated-frame point
grid, writes `src/_pts.npy` = (u, v, z)) and `src/lidar_only.py` (an offline replica of verify's lidar-only cells,
classified by side, neighbour and tree; it writes `src/_lidar_only.json`).

## Frame

TH = 6.2249 deg CCW from east (the OSM outline's long edges; the lidar roof edges are straight in this frame). Origin is
world (0, 0): `x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`. Use `W(u, v)` from massing.py.
- +u = east = **S Craig St front** (the long street face, main entrance at the NE corner).
- +v = north = **Henry St front** (garage ramp and the north lobby). Henry St runs west from Craig St, then turns
  south-west past UTDC toward the SEI skybridge.
- -u = west = a surface parking lot / service yard, about 6.6 m wide, between Craig Hall and UTDC (way/29094259, east
  wall at u -322.7).
- -v = south = a 3-4 m service gap, then the neighbouring 2-3 storey brick building (way/543159675, u -316..-306) and
  a stone house (way/543159677, u -297..-283). Tall trees overhang the SE.

The OSM outline sits about 0.9 m south and 0.4 m east of the lidar roof. The model uses the lidar.

## Plan lines (lidar)

| line | u west .. east | v south .. north | what |
|---|---|---|---|
| WALL | -316.10 .. -281.65 | 144.20 .. 174.75 | roof edge = face of the four office floors (34.45 x 30.55 m) |
| base (EST) | -316.10 .. -284.65 | 144.20 .. 171.75 | ground floor, 3.0 m behind the N and E faces, flush on W and S |

## Levels (z = NAVD88 - 272)

- Ground: the S Craig St sidewalk falls from **6.9** at Henry St (v 172) to **6.1** at the south end (v 144). Along Henry St
  it is 7.1 (east end) to 8.1 (west end). The west lot is flat at **8.1**, and the south gap is 8.2 (west) to 6.2 (east).
- Main roof **26.00** (points p5 25.93 / median 25.98 / p95 26.04). It is flat with **no raised parapet** (the edge returns are also 26.0).
  The top-down imagery shows a light grey/white membrane with brownish walkway-pad lines near the west plant.
- Soffit of the cantilevered office floors **11.45 (EST)**, about 4.5 m above the Craig St sidewalk at the NE corner
  (Street View proportions; the lidar can't see under the overhang). Four office floors at about **3.6 m** fill
  11.45..26.0, and the top precast band runs above the top window row.
- Floors: 1 = ground (recessed lobby / garage entrance; there is a basement garage reached by a ramp down from Henry St),
  2-5 = offices. That matches OSM's 5 levels.

## Elevations (Street View Sep 2026 east, Nov 2024 north, Nov 2020 west)

- **East (S Craig St) and North (Henry St)**: the office floors are clad in horizontal bands of **light grey precast
  spandrel panels** alternating with **continuous ribbon windows** (dark/reflective glass, thin **red/maroon frame lines**
  at the head and sill of each ribbon and on the panel joints). The panels show faint vertical joints. The top band is
  a solid grey spandrel up to the roof edge. On the north face the ribbons read as individual white-framed windows
  in a few bays (interior blinds). Count 4 ribbon rows above the soffit.
- The NE corner is a sharp 90-degree corner. The upper floors **cantilever over the ground floor** on both the N and E
  sides: a dark soffit band with the lobby behind.
- **Ground floor, east**: at the NE corner there is a glazed lobby with the main doors ("200" / Craig Hall), recessed
  under the overhang and reached by steps plus a switchback ramp with metal pipe rails from the sidewalk (the lobby
  floor is about 1 m above the Craig St sidewalk). South of the lobby, along the rest of the Craig St face, there is a
  **grey/brown brick plinth wall (~1.0-1.2 m) with a white metal picket railing** at about the face line. It fronts a
  terrace/areaway, with the recessed ground-floor glazing behind it. Street trees stand in the sidewalk in front.
- **Ground floor, north (Henry St)**: open under the overhang, with square columns about 0.8 m inside the face. From east
  to west: the lobby glazing near the NE corner, then a **garage ramp down** into the basement between low grey-brick
  walls with a "CLEARANCE" header, then service doors and brick walls toward the west end. There are yellow bollards.
- **West (parking lot)**: a plain **orange-red brick** wall up to the roof (`MAT_BrickRed`), with a few small punched
  windows in irregular positions, **aluminium louvres** high up, a low **dark ribbon window** at ground level, and a
  small round "CC"-style plaque near the door. It looks like an older brick structure that was reclad on the two street
  faces.
- **South (service gap)**: not seen clearly. Assume the same brick as the west, with few openings. At the SW corner there is
  a **blue emergency generator** (about 3 x 1.5 x 2.5 m) with exhaust pipes running up the corner, and the neighbour's
  low lean-to roof (lidar 11-12 m at v 139.5-140.5) stops about 3.5 m short of Craig Hall's south wall.

## Roof elements (lidar; objects in CRAIG_HALL_MASSING)

| object | u | v | top | notes |
|---|---|---|---|---|
| M_Pent_SW | -315.70 .. -303.90 | 145.85 .. 151.75 | 27.62 | low plant / screened equipment (the top-down shows rooftop units with fans); dips to 27.4 between units |
| M_Pent_W | -316.10 .. -307.30 | 151.90 .. 160.10 | 29.43 | west mechanical penthouse, flush with the west wall; equipment on top to 30.5-31.5 |
| M_Stack | -315.95 .. -314.30 | 151.95 .. 153.55 | 34.00 | exhaust stack / flue on M_Pent_W at the west wall (points 32.0-34.1) |
| M_Pent_WN | -314.50 .. -308.75 | 160.10 .. 163.10 | 28.62 | low penthouse north of M_Pent_W |
| M_Pent_M_W | -301.15 .. -299.55 | 160.65 .. 165.70 | 28.53 | low strip on the west side of the middle penthouse |
| M_Pent_M | -299.60 .. -293.60 | 160.35 .. 166.05 | 29.96 | middle penthouse (elevator overrun / stair); light-coloured box in the top-down |
| M_Pent_M_N | -298.55 .. -293.65 | 166.00 .. 167.30 | 29.96 | its northern step (the penthouse is L-shaped) |
| M_Vent | -305.05 .. -303.90 | 162.45 .. 163.75 | 27.57 | small vent box |

There is also a tiny unit at u -292.2, v 158.3 (27.0; 3 points). It is not modelled, so add it as detail if wanted.

## Materials (massing placeholders, re-material in the facade pass)

- `MAT_Concrete`: grey precast bands (E and N office floors). Use a light warm grey, about (0.68, 0.67, 0.64).
- `MAT_BrickRed`: west and probably south walls (orange-red brick). The ground-floor plinths and garage walls are grey-brown brick.
- `MAT_RoofMembrane`: light grey/white roof. Use `MAT_MetalPanel` / `MAT_MetalGrey` for the penthouses and stack.
- Glass: dark reflective ribbons (`MAT_Glass...`), with thin red/maroon trim lines (a small `MAT_TrimRed` strip material).

## Uncertainties

- Soffit height 11.45 and the 3.0 m ground-floor setback on N and E are EST (Street View). The columns, the lobby/ramp
  geometry and the terrace railing belong to the facade pass, and the collider follows the massing, so keep the
  undercroft walkable.
- Whether the ground floor is also recessed along the south part of the Craig St face, or only fronted by the terrace.
  The Sep 2026 view suggests the glazing sits under the overhang behind the terrace, so the massing recesses the whole E side.
- The south wall was not seen.

## Lidar verify (massing)

`iou_lidar_tolerant` **0.837**, `roof_residual_median_abs` **0.02**, `p95` **0.08**, `cells_model_only_beyond_1m` **0**.
The IoU miss is outside the building. All 219 lidar-only cells lie outside the WALL line (src/lidar_only.py):
136 are **trees** (the large trees over the SE / south gap reach 28-29 m, and there are street trees on S Craig St),
43 are the **south neighbours** way/543159675 and way/543159677, and about 30 are the neighbour's low lean-to plus the
generator / shed at the SW corner. 8 E-side cells are low street-tree crowns, and 2 N-side cells (v 179.5, 2.5 m) are a
vehicle or sign on Henry St. Model-only cells are 0. The roof edges match within 0.1 m on all four sides. Use
`--accept-iou "trees over the south gap and S Craig St plus the south neighbours (way/543159675, way/543159677) lie
within verify's 6 m band; 0 model-only cells, roof edges within 0.1 m"` at export.

## Sources

- Wikipedia, List of University of Pittsburgh buildings (Craig Hall: acquired 1988, Modern, office).
- Pitt calendar listing "Craig Hall" (200 S Craig St; HR, payroll, benefits, University Communications).
- Pitt EH&S Craig Hall occupant handbook (ehs.pitt.edu, OccHandBooks/CraigHall.pdf).
- Google Street View (Sep 2026 S Craig St, Nov 2024 Henry St, Nov 2020 west lot) and the Google Maps top-down, as
  reference only.

## Facades (pass 2)

Script: `src/facades.py`. It is re-runnable: it re-execs massing.py, rebuilds every other child collection of `CRAIG_HALL`, adds box UVs, prints the stats and the lidar check, and saves. Every elevation is a skin proud of its massing face: glass at w 0.02, the field or brick plane at w 0.10 and the precast panels at w 0.10-0.24. The massing stays the shadow and collider source, and the roof fit is unchanged. The result is 5,988 triangles in 29 objects.

Street View survey on 2026-12-11. It was reference only: nothing was saved or traced. Chrome was used only while holding the render lock.
- Sep 2026, pano 5UmyRvj9aM2WVCXVyCvElA (Craig St, NE of the building, heading 235)
- Sep 2026, pano B6uiMNLp1wo66XhBBuBy5g (the E face square on, heading 275)
- Sep 2026, pano fLDdWgq9vNOkQ5aN8HYKsg (the Craig / Henry corner, heading 215)
- Nov 2024, panos bsnNcrM6up8RYOsW1ENk9g and k_4HxBdPKciz_LMbGfjiJw (Henry St, headings 165 and 150)
- An Apr 2024 user photo from Henry St at UTDC (heading 95), showing the NW corner and the W wall

Comparison renders are in `renders/facades/sv_{E,NE,N,NW}.png`, made from the same spots with the eye 1.6 m above REF_terrain.

### Office floors, E (S Craig St) and N (Henry St)
- The background is a mid-grey precast field (`MAT_PrecastGrey`). Raised light beige precast panels (`MAT_PrecastLight`) sit on it, and the 4 continuous ribbon windows (`MAT_Glass`) run between them. Each ribbon has thin red head and sill lines (`MAT_TrimRed`) and dark mullions about every 1.36 m (about 23 panes on the E face).
- Levels, from the bottom: soffit 11.45 (EST), dark fascia to 11.85, bottom panel band P0 11.85-13.35, then ribbons R 1.70 m and panels P 1.50 m alternating (R1 13.35, R2 16.55, R3 19.75, R4 22.95-24.65), the top panel to 25.85, and a dark metal coping to 26.06. The proportions come from Street View, scaled between the lidar roof and the EST soffit.
- Panels in the main runs are full height, with staggered vertical joints (0.10 m wide, field showing).
- At the NE corner, a dark vertical strip about 1.1 m wide (E face v 167.6-168.7, N face u -287.7 to -288.8) splits off a corner bay about 6 m wide on each face. Its panels are inset 0.25 m top and bottom, and the field shows round them. The P0 band runs continuously round the corner. The ribbons turn the NE corner with a corner mullion.
- The N face ends at the W in a 0.8 m grey corner pier with no panels, and the W face shows a 0.6 m grey strip above the soffit before the brick starts (user photo).
- The precast, panels and ribbons return 3 m onto the S face under the cantilever. That part was not seen; the corner wrap is the most likely reading.

### W (parking lot) and S (service gap) walls
- Both are orange-red brick (`MAT_BrickOrange`), from the ground to the coping.
- W wall:
  - a steel door at v 163.55
  - a low dark ribbon window (v 147-157, z 9.0-10.0)
  - a louvre at grade (v 171.15)
  - two columns of small punched windows (v 150 on floors 2-4, v 166 on floors 3 and 5)
  - louvres at v 170.9 (z 17) and v 157.5 (z 23.4)
  - Under the N cantilever, the wall stops at the soffit, so the service bay is open to the lot.
- S wall (only partly seen, EST):
  - a steel door at u -308.6
  - a louvre at u -299.8
  - a column of small windows at u -297.5
  - a high louvre at u -311
- Blue generator at the SW corner (u -319.0 to -315.4, v 141.2-143.0, 2.6 m tall, on a pad), with an exhaust pipe and a flue up the corner to 13.0. Its lidar cells (2.6-3.8 m) now match, so it is in the model.

### Entrances
| entrance | where | sill | what was modelled |
|---|---|---|---|
| Main lobby, S Craig St | E base face u -284.65, doors v 167.2-169.0 | 7.90 | Glass lobby wall from the landing to 10.90 with a transom bar at 10.2. Glazed double doors with a head bar at 10.30 and push bars. A sign panel above (SIGN_1, a note: wording not legible). Reached by 6 risers of 0.175 m with 0.30 m treads from the Craig St sidewalk (6.85). The flight spans v 165.0-170.4, with its bottom riser 0.6 m outside the face line (u -281.05) and a landing behind (u -284.65 to -282.55). There are 4 white pipe handrails (2 at the ends, 2 dividing the flight). |
| Henry St stair, NE corner (pass 4) | u -286.4..-282.4, from v 174.8 (sidewalk 7.12) S to v 173.6 | 7.12 to 7.90 | 5 risers of 0.156 m, 0.30 m treads, descending N to the Henry sidewalk just W of the corner column, with 3 white pipe handrails (E, middle, W). The N landing (7.90) runs W of it to u -300 behind the grey-brick plinth and picket railing. Its W end is only ~0.15 m above the Henry sidewalk. It replaces the pass-2 1:12 ramp: Street View shows no ramp here. |
| N lobby doors, Henry St | N base face v 171.75, doors u -289.8 to -291.6 | 7.90 | Glass lobby wall u -284.65 to -300, wrapping round from the E lobby, with a transom. In front: the N landing behind a grey-brick plinth with a concrete cap and a white picket railing. |
| Garage ramp, Henry St | N base face, u -303.2 to -309.4 | 7.82 at the portal (pass 4) | Concrete apron following the DEM +3 cm (7.78-8.18) into a dark portal (sill 7.82, head 10.15), between grey-brick cheek walls with dark copings. A yellow clearance bar hangs in front, with a sign panel (SIGN_2, a note). |
| Service door, Henry St bay | N base face u -312.25 to -313.25 | 8.15 | Steel door. Beside it: a louvre at u -314.2 to -315.6 and 2 columns with yellow guards (u -310.3, -315.3). |
| Service doors, lot and gap | W wall v 163.55; S wall u -308.6 | ground (about 8.1 / 7.7) | Steel doors. |

Other parts under the cantilever:
- Dark grey columns, 0.5 m square: on the N landing at v 172.55 (u -282.55, -289.0, -296.0), and at v 173.7 (u -302.6, -310.3, -315.3).
- The soffit lining.
- The E terrace (u -284.65 to -281.9, v 144.2-165.0, at 7.90): behind a grey-brick plinth wall (outer face u -281.55) with a concrete cap at 8.0-8.08 and a white picket railing 1.0 m high. A short plinth section with railing continues N of the steps (v 170.65-173.1). The ground-floor glazing behind the terrace is dark storefront (sill 8.50, head 10.90) over a grey-brick sill wall.

### Roofs
- Dark metal coping round the main roof.
- Penthouses:
  - M_Pent_W: a louvre bank and a steel door on its E face
  - M_Pent_M: a door and a louvre bank
  - Cap flashing on M_Pent_W, M_Pent_M, M_Pent_M_N and M_Pent_WN
- Three rooftop-unit fan shrouds on the SW plant, and a cap ring on the stack.
- The small unit at u -291.8, v 158.5 (26.85), and brownish walkway pads (detail, no collide).

### Landscape hand-off
- The S Craig St sidewalk (6.1 at the S end to 6.9 at Henry St), street trees and the street light in front of the E terrace (v 150-165, u about -279).
- The Henry St sidewalk and the NE corner apron (u -286.5 to -281, v 174.8-176), where the Henry St stair lands (foot 7.12). Yellow bollards and the dumpsters in the W service bay under the N cantilever (u -316 to -309, v 172-175).
- The W surface lot (u -322.7 to -316.1) and the S service gap (v 140.5-144.2) paving. The neighbour's lean-to (way/543159675) is not part of Craig Hall.

### Collision
- The landings, terrace, steps (risers ≤ 0.175 m), ramp, plinths, curbs, cheek walls and columns are in the collider. The railings, handrails, ribbon details, louvre slats and flues are not (detail collections or `cm_collide = 0`).
- The lobby glass is the stop at the door, and the undercroft is open and walkable to it.
- `hero.mjs stats`: 5,988 triangles, shadow proxy 120/3,000, collider 4,228/16,000. All ok.

### Lidar verify after the facades
`iou_lidar_tolerant` is 0.8472, up from 0.837 because the generator now covers its cells. `roof_residual_median_abs` is 0.02, `p95` 0.09 and `cells_model_only_beyond_1m` 0. The remaining 207 lidar-only cells are the trees and south neighbours listed above. Use the same `--accept-iou` waiver at export.

### Uncertainties (facades)
- The soffit at 11.45 and the 3.0 m setback are still EST. The ribbon and panel heights are scaled between them.
- The wording on the lobby sign and the garage clearance bar is not legible: both panels are `(...)` notes.
- The S wall openings and the S return of the precast were not seen.
- The ramp layout at the NE corner is a best reading of two Street View angles: a single 1:12 run along Henry St, rails on both sides.

## Export pass (pass 4)

The review fixes are listed in REVIEW.md under "Fixes after review". RIB_H / PAN_H are now 1.30 / 1.90. The NE
corner now has a Henry St stair instead of the ramp. The garage apron sits above the DEM. M_Pent_W has rooftop
equipment. The glass is lighter, and MAT_RoofPad was merged into MAT_MetalPanelDark. Manifest:
`data/heroes/craig_hall.json` (cmu:false, no hideProcedural).
