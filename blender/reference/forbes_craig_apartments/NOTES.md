# Forbes-Craig Apartments (`forbes_craig_apartments`, OSM way/810153981)

Massing pass notes for the facade pass. Script: `src/massing.py` (re-runnable, rebuilds
`FORBES_CRAIG_APARTMENTS_MASSING`, runs the lidar check, saves). Analysis helpers in `src/`: `grid.py` (coded height
grid in the building frame: `python grid.py 18.7 u0 u1 v0 v1 cell base step`), `fit.py edge` (per-slice edge
extremes), `zstat.py` / `prof.py` (z percentiles / profiles; TH from env, default 18.7), `iou_cells.py` (runs verify
in Blender, maps and classifies the disagreement cells). `_pts.npy` is the ref.json point cloud.

## Ownership: not CMU

University of Pittsburgh housing. OSM: `building=dormitory`, `operator=University of Pittsburgh`,
`building:levels=6`, `building:colour=brown`, `roof:shape=flat`, 4531 Forbes Avenue. Pitt Panther Central lists it as
University-owned apartment housing for upper-class students (Honors College), 39 furnished apartments for 102
students; Pitt HR says the University acquired the building in 1964. **The manifest must set `"cmu": false`.**

Sources (manifest `sources`):
- https://www.pc.pitt.edu/housing-services/university-owned-housing/forbes-craig-apartments (Pitt Panther Central)
- https://safety.pitt.edu/sites/default/files/OccHandBooks/ForbesCraigApts.pdf (Pitt EH&S occupant handbook, Nov 2023:
  6 floors; stair A exits into the back alley on the east side of the building, stair B into the back patio; floor 1
  main entrance/exit onto Forbes Ave; elevator; security desk at the entry)
- https://www.hr.pitt.edu/node/1546 (Pitt HR walking route stop 4: acquired 1964)

Architect and construction year not found (a pre-war-looking brick apartment block; treat the date as unknown).

## Lidar vs reality

USGS 3DEP Apr-May 2024. Google 3D obliques (Dec 2026, 8 headings + top-down) match the lidar massing exactly:
one flat-roofed brick slab, a brick stair bulkhead on the W wall, a brick elevator penthouse at the N wall with a
full-height brick chimney stack projecting from the N face, seven pairs of tan mushroom vent hoods on a black roof.
Nothing was built from imagery alone.

The lidar puts the building ~1.8 m south and ~1-1.5 m east of the OSM outline (OSM S edge v 42.0-42.5 vs lidar
40.15; OSM E edge u -293.4 vs lidar -291.9). The model follows the lidar; the OSM way is only used for `hideProcedural`.

## Frame

- World W: X east, Y north, Z = NAVD88 - 272 m.
- Building grid G, rotated +18.7 deg (CCW) from world (the OSM N/S edges): `u = x cos + y sin`, `v = -x sin + y cos`;
  `x = u cos - v sin`, `y = u sin + v cos` with TH = 18.7. u runs ENE along Forbes Ave, v NNW.
- Compass: +v points to bearing 341.3; the Forbes face (low v) looks to bearing 161.3 (SSE), toward the Carnegie
  Museum of Art across Forbes. All coordinates below are G (u, v) unless marked world.

## Volumes (`FORBES_CRAIG_APARTMENTS_MASSING`, 13 objects, 232 tris)

| Object | Extent (G) | z | Material |
|---|---|---|---|
| `M_Main` | ring (-328.15, 40.15) (-291.90, 40.15) (-291.90, 59.20) (-316.40, 59.20) (-316.40, 58.35) (-317.05, 58.35) (-328.15, 54.80) | 2.80 (ground min - 1) .. roof 21.85 | `MAT_BrickRed`, top `MAT_RoofMembraneDark` |
| `M_Parapet` | ring wall on the M_Main ring, 0.45 m wide | 21.75 .. 22.35 | `MAT_BrickRed` |
| `M_StairBulkhead` | u -328.15 .. -325.00, v 46.35 .. 52.25 (flush with the W face) | 21.75 .. 24.47 - 0.10 (u + 326.6) (24.62 W, 24.31 E) | brick, dark roof |
| `M_Penthouse` | u -310.45 .. -307.05, v 52.95 .. 59.20 (flush with the N face) | 21.75 .. 27.10 | brick, dark roof |
| `M_PenthouseRim` | 0.25 m coping ring on the penthouse | 27.00 .. 27.60 | brick |
| `M_Chimney` | u -310.90 .. -309.15, v 58.55 .. 59.95 (projects 0.75 m from the N face) | ground .. 28.35 | brick |
| `M_Vent1..7` | 1.0-1.8 x 0.7-1.1 m hoods (see `VENTS` in massing.py) | 21.80 .. 22.80 | `MAT_MetalGrey` |

- E face (u -291.90) is a party wall: 420 S Craig St (Chase, OSM way/853372508, procedural) abuts it from v 38.9 to
  ~60, its parapet at z ~13.8 starts right at u -292. Above z ~14 the E wall of Forbes-Craig is exposed (4 floors
  of brick visible above the Chase roof in the 270h oblique); below it is hidden.
- NW corner is chamfered (16.3 deg off the W face line, slope dv/du 0.29 to 0.30), with a 0.65 x 0.85 m notch where
  the chamfer meets the N face at u -317.05 .. -316.40.

## Ground and floors

- Ground (DEM): Forbes sidewalk 3.8 (W end) .. 4.4 (E end, toward Craig St); N side (rear patio) 5.1-5.4; W side
  3.8-4.9 (rising north). Forbes falls ~0.6 m westward along the face.
- Roof 21.85, so the slab stands ~17.5-18.0 m above the Forbes sidewalk, parapet top 22.35 (~18.3 m).
- 6 floors (Pitt EH&S). Suggested levels: floor 1 at ~4.4 (one or two steps up from Forbes at the entrance),
  ~3.4 m storey; floors 2-6 at ~2.85 m (7.8, 10.65, 13.5, 16.35, 19.2); roof 21.85. Check sills against Street View.

## Elevations (from Google 3D obliques; the facade pass must confirm in Street View)

- All four walls: red-brown brick (`MAT_BrickRed`), punched single windows in regular stacks, six rows; light
  (stone or concrete) sills / lintels likely; light grey metal coping on the parapet (visible as a pale line in every
  oblique and the top-down).
- S (Forbes Ave, main) face, 36.25 m: about 13-14 window bays across, six rows. Main entrance on Forbes (Pitt EH&S);
  a row of street trees stands 1.5-3.5 m in front of the face (lidar z 11-13), so the entrance location must come
  from Street View. The first oblique hints at a slightly different ground floor (darker band) - check.
- W face, 14.65 m + the 11.7 m NW chamfer: brick with fewer, irregular windows; the stair bulkhead (stair B) sits on
  this wall at v 46.35 .. 52.25, so a vertical strip of stair windows at that position is likely. Faces the Lutheran
  University Center (pink house) and its lot.
- N (rear) face, 24.8 m (u -316.4 .. -291.9): window stacks; the chimney stack projects at u -310.9 .. -309.15 full
  height (lidar wall returns at v 59.7-59.9 from z 6.9 to 21.9) and continues up the N side of the elevator
  penthouse to 28.35 (a 29.2 flue spike on top). Rear patio (stair B exit) north of the W part; a parking lot north.
- E face: party wall, plain brick above the Chase roof, maybe a few windows near the N end above z 14.

## Roof

- Black / dark grey membrane, flat at 21.85 (field p10/50/90 21.81/21.85/21.92).
- Thin cables / conduit run across the roof between the vents and the penthouse (top-down); not modelled.
- Seven vent hoods (pairs of tan mushroom vents on a curb, z 22.65-22.95). A 0.4 m vent pipe at (-312, 57.2) z 23.8
  is not modelled.
- Elevator penthouse: brick box with a raised coping rim (27.6), roof 27.10.

## Verify (massing)

`node scripts/hero.mjs verify forbes_craig_apartments`: roof_residual_median_abs 0.04, p95 0.43 (vent hoods and
parapet edges), 0 model-only cells, **iou_lidar_tolerant 0.6715**: the 6 m verify buffer round the OSM ring is full of
other things. `src/iou_cells.py` classes all 382 lidar-only cells: 60 inside 420 S Craig St (Chase), 15 inside Subway,
24 inside the Lutheran University Center (OSM neighbour rings); 181 rough (multi-return tree crowns: rear patio and
lot trees N and NW, Forbes street trees S); 83 flat with few returns = the Forbes street-tree canopy (z 11-13 over a
3.9 m sidewalk, v 36.5-38.7) and, N of the NE corner (u -300 .. -292, v 60-64), a flat roof at z 17.0-17.6 that is the
rear of the mansard-roofed 420 S Craig St block (dark roof with dormers in the 135h / 225h obliques), outside its OSM
ring; 19 cells without returns. Only 2 lidar-only cells lie within 1 m of the model walls, both at the NW chamfer
(DSM 8-9 m: tree). Neighbour- and tree-masked tolerant IoU 0.8845 (the remaining gap is the street-tree canopy and
the neighbour's rear roof). The export pass needs `--accept-iou` with that reason.

## For integrate

- `"cmu": false` (Pitt housing).
- The rear roof at u -300 .. -292, v 60-64 (z ~17.3) belongs to the 420 S Craig St block but lies outside its OSM
  ring; if the procedural neighbour leaves a gap there, it is a procedural / overrides issue, not this hero.
- Tree clash check: the Forbes street trees stand 1.5-3.5 m in front of the S face; trees NW of the chamfer and in
  the rear patio come close to the W and N walls.

## Facades

Script: `src/facades.py` (re-runnable). It re-execs `massing.py`, notches `M_Main` for the entrance recess
(`M_EntryLintel` fills the volume above it, so the roof and the lidar fit don't change), rebuilds every other child
collection, adds box UVs, runs the lidar check and saves. Every exposed face of `M_Main` gets a brick skin 0.12 m
proud of the massing, with the openings cut out. Glass sits 0.02 m proud of the massing, which gives a 0.10 m reveal.

Collections: `_FACADE_S` / `_FACADE_E` / `_FACADE_N` (N face, notch, NW chamfer) / `_FACADE_W` (with the bulkhead
window), `_ROOFS` (parapet coping, penthouse coping, bulkhead coping, chimney cap), `_WINDOW_DETAIL` (frames, meeting
rails, AC units, vents, lamps, door joints, downpipe; `cm_collide = 0`), `_RAIL_DETAIL` (entrance handrail).
`SIGN_1` = "4531" (the metal numerals over the portal). It is a brick-coloured panel, so only the drawn letters show.

### Evidence (Street View, reference only, nothing saved)
- **Forbes pano `XkT5645eNJPRT-E7wUwUew`** (Sep 2026, 40.4443567 / -79.9490285, about G (-305.5, 26.5), 13.6 m in
  front of the S face). Headings 337 and 341, fov 25 to 100, pitch 0 / 5 / 22. The Maps URL `y` value is the
  *vertical* fov. Horizontal positions come from the face scale: 12 bays across the 36.25 m lidar face, pitch
  **3.00 m**, first bay centre 1.50 m from the W corner, last 1.75 m from the E. Heights come from a pitch /
  eye-height fit (eye about 6.3) that reproduces the floor-1 row and the top row.
- **Forbes pano `h-lfrfTpN2-L6zvVWGezWA`** (Sep 2026, 40.4442591 / -79.9493863), heading 10. W face and SW corner.
- **Rear alley pano `MSayeFhRKL_DCG2T1BjB8Q`** (Nov 2020, 40.4447631 / -79.949308), heading 161. N face and NW chamfer.
- A user photosphere at SE Forbes / Craig (Apr 2024) confirms the S face from the east. **The E face could not be
  seen**: Chase hides it from Craig St.

### Elevations
- **S (Forbes Ave)**: red-brown brick, **12 bays x 6 rows** of punched windows (1.40 x 1.29, off-white double-hung
  frames with a meeting rail, cast-stone sills). Row centres are 6.80 + 2.71 k (floor-1 sill 6.155, top-row head
  21.0). A small dark vent grille sits under the parapet above each top-row bay (centre z ~21.45). Pale metal coping
  on the parapet. Floor 1 has through-window AC units in bays k = 2 and 4 (seen in 2 of 3 frames). Bay k = 6 holds
  the entrance and k = 0 the service door; both bays have windows on rows 2-6.
- **W**: plain brick except **one column of narrow stair windows** (0.55 x 1.10) at v 49.3 (stair B). Rows 1-6 are at
  the same levels as the S rows, and a 7th (centre 23.06) is in the stair bulkhead's W face. In the oblique the top
  one sits ~1.6 m below the bulkhead top.
- **N (rear)**: **8 window columns** at u -293.3, -296.3, -299.3, -302.3, -305.3, -308.0, -312.0, -315.0. The pitch is
  3.0 m, and the lidar chimney stack (u -310.9..-309.15) falls between columns 6 and 7, as in the pano. 6 rows. There
  is a downpipe at u -316.05.
- **NW chamfer**: **3 columns** at 1.75, 4.90 and 10.10 m from the notch end, 6 rows. The irregular spacing is as
  seen, and there is no column behind the bare tree at ~7.5 m.
- **E**: party wall, plain brick (unverified above the Chase roof, see above).

## Entrances

| Entrance | Faces | Position (G) | Sill | Model |
|---|---|---|---|---|
| **Main** (security desk, Pitt EH&S) | Forbes Ave sidewalk | bay k = 6, u -308.65, recess u -309.57..-307.73, v 40.15..43.15 | sidewalk 3.99 (DEM), landing / door **5.40** | White cast-stone portal 2.80 wide x 3.89 tall (jambs 0.48), 0.15 m proud of the skin. Open recess 1.84 x 3.41, 3.0 m deep, with light concrete lining and a ceiling light panel. **8 risers x 0.176** and 0.28 treads inside the portal, then a 1.24 m landing. A single glazed aluminium door (0.95) with a dark sidelight (0.28) on its W, frame to 7.30. Wall-mounted handrail on the W recess wall. Low white planters either side of the portal (1.75 m W, 1.30 m E, 0.47 tall). "4531" numerals above (`SIGN_1`, z 8.25-8.49). The recess is walkable to the closed door: the massing is notched, and the stair is in the collider with all risers <= 0.35. |
| **Service door** (basement) | Forbes Ave sidewalk, low W end | bay k = 0, u -326.65, 2.5 wide | sidewalk ~3.85 (DEM at the face) | Light-grey panelled overhead-type door 2.5 x 2.2 with 4 joints, concrete lintel, wall lamp above. No window above it on floor 1. |
| **Rear exit** (stair to the back, Pitt EH&S) | rear alley / patio (N) | N column 8, u -315.0 | 5.40 (ground 5.15-5.20) | Grey metal door 0.96 x 2.10 with a push handle, concrete stoop 1.6 x 1.1 (one 0.22 riser), wall lamp. |

Stair A "into the back alley on the east side" (Pitt EH&S) was not seen. Its door is probably in the 0.6 m gap or at
the NE corner, behind Chase, so it is not modelled.

## Landscape hand-off
- Forbes Ave front (v 37.5..40.0, the whole face): a clipped **hedge** along the facade on both sides of the entrance
  (about 1.2 m tall) and the street trees with their pits (already lidar trees).
- In front of the planters, about G (-311.5, 39.0): a **blue USPS mailbox**. About G (-307.0, 38.9): a black
  **emergency call post** (blue light).
- About G (-305.0, 38.6): the free-standing **University of Pittsburgh "Forbes Craig / 4531 Forbes Ave." sign**
  (blue header, white panel, two posts).
- A bike hoop near the E end, about G (-296, 38.5). A no-parking sign post near the W planter.
- Rear (N): red wood board **fences** and a gate enclose the patio / dumpster pad north of the W half
  (v 60..66). There are dumpsters in the alley, and a wood-rail **parking lot** NE.
- W: the Lutheran University Center lot and the low concrete ramp / wall at the SW corner.

### Facade verify
`node scripts/hero.mjs verify forbes_craig_apartments`: roof_residual_median_abs 0.04, p95 0.43, 0 model-only
cells, **iou_lidar_tolerant 0.681** (it was 0.6715 at massing, so the skin did not make it worse). The gate still
needs the massing waiver at export. `hero.mjs stats`: 8610 tris, 13 materials, shadow 260 / 3000,
collider 6400 / 16000. Renders: `renders/fac_front.png` (the Forbes pano spot, eye 1.6 m), `fac_door.png`,
`fac_w.png` (the W pano spot), `fac_n.png` (the alley pano spot).

### Uncertainties (facades)
- The E face above the Chase roof (z > 14) is modelled plain because it was never seen.
- Heights rest on an assumed camera eye of ~6.3 m: rows ±0.15 m, landing 5.40 ±0.1 (8 risers counted).
- The N-face and chamfer column positions have ±0.5 to 1 m errors (pano position from lat/lon, a 2020 capture).
- The N-face windows carry the S-face window type. The 2020 pano shows the same type, with some through-wall AC
  sleeves under the windows (not modelled).
- The 0.12 m skin leaves a small coping ledge where the W bulkhead and the elevator penthouse rise flush from the W
  and N walls.
- The roof vent hoods are still the massing boxes. Google 3D shows pairs of tan mushroom vents on curbs.
