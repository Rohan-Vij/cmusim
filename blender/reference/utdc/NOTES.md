# University Technology Development Center (UTDC): massing notes

OSM `way/29094259` (`building=university`, `short_name=UTDC`), 4516 Henry St, Pittsburgh 15213; CMU map code UT.
Slug `utdc`, collection `UTDC`, file `blender/utdc.blend`. Massing script `src/massing.py` (re-runnable, saves).

## What it is

A plain five-storey loft / light-industrial block (painted masonry over what reads as a concrete frame) in the
block bounded by Winthrop St (S), Henry St (N), Utica Way (W alley) and S Craig St (E, beyond Craig Hall).
CMU uses it as the University Technology Development Center (offices / labs). The CMU custodial schedule lists
rooms 1xx-3xx and a 523C, so five floors (consistent with five window rows over the ground floor seen on the S
face; see Uncertainties). No published architect or date found; the window and pilaster pattern says early/mid
20th century.

## Frame

- World W: X east, Y north, Z = NAVD88 - 272.
- Grid G (all numbers below): rotated +5.49 deg CCW from world (the Oakland grid, same angle as `fifth_4721`):
  `u = x cos + y sin`, `v = -x sin + y cos`; back: `x = u cos - v sin`, `y = u sin + v cos`.
  u runs east (towards S Craig St), v runs north (Winthrop St -> Henry St).
- `G(u, v)` in `src/massing.py` converts. `src/fit.py` / `src/an.py` are the lidar tools
  (`python src/an.py "st('name', sel(u0,u1,v0,v1,z0,z1))"`), `src/iou_cells.py` prints the verify cell map.

## Massing (lidar, USGS 3DEP 2024)

| Object | Extent (G) | z (bottom..top) | Notes |
|---|---|---|---|
| `M_Body` | u -341.05..-325.20, v 123.68..173.05 (15.85 x 49.37 m) | 6.10..26.58 | one box, no setbacks |
| `M_RoofFallW` | u -341.05..-335.0, full length | 26.48..26.95 -> 26.58 | planar wedge: the roof falls W -> E (26.90 at the W wall, 26.66 at u -337, flat 26.55-26.58 E of -335) |
| `M_CopingS` | v 123.68..124.08, full width | ..27.00 | low upstand / coping on the Winthrop St edge (returns 26.96-27.01) |
| `M_ParapetN` | v 172.50..173.05, full width | ..27.40 | Henry St parapet, 0.8 m over the roof (returns 27.37-27.42) |
| `M_RoofUnit` | u -334.4..-330.4, v 150.6..160.4 | ..28.80 | packaged HVAC unit (grey metal) |
| `M_DuctS` | u -339.5..-331.0, v 147.05..148.95 | ..28.50 | duct U round a small roof court (court u -337.75..-334.4, v 148.95..155.5 at roof level) |
| `M_DuctW` | u -339.5..-337.75, v 148.95..155.5 | ..28.50 | |
| `M_DuctNW` | u -340.6..-339.5, v 154.0..155.5 | ..28.30 | ducts turning down at the NW corner of the U |
| `M_DuctN` | u -340.6..-334.5, v 155.5..157.0 | ..28.55 | |
| `M_RoofUnit2` | u -337.2..-334.6, v 160.25..162.33 | ..27.45 | small unit / curb N of the main unit |
| `M_RoofPipe` | u -340.7..-337.5, v 159.5..159.8 | ..27.80 | pipe run on sleepers |

132 triangles, all closed opaque prisms (the shadow proxy source). Materials: `MAT_PaintedMasonry`,
`MAT_RoofMembrane` (rust-brown), `MAT_MetalPanel`.

Wall planes from edge p50 of per-1 m slice extremes of roof returns (p10..p90): W -340.93 [-341.05..-340.74]
(rim returns reach -341.15, so the face is taken at -341.05); E -325.35 [-325.52..-325.21] (returns to -325.09);
S 123.81 [123.63..123.95]; N 172.97 [172.92..173.04]. The OSM outline (u -340.72..-324.92, v 123.80..172.83)
sits ~0.3 m east of the lidar building.

Edges: no parapet on the W and E sides. The W "rise" is the roof fall itself (26.95 at the rim, decreasing
inward); the E rim is 26.30-26.60 (gutter / edge flashing a little below the membrane).

## Ground and floors

Ground (DEM) along the faces: S (Winthrop St) 7.1-7.3; N (Henry St) 8.4-8.9; W (Utica Way) 7.5 at the S end
rising to 8.9 at the N end; E (gap to Craig Hall) 7.2 -> 8.2. The street falls ~1.5 m from Henry St to Winthrop St,
so the ground floor is a full storey at Winthrop St and sits ~1.5 m higher relative to Henry St (a few steps or a
half-level entrance on Henry St).
Roof 26.58 = 19.3 m above Winthrop St, 17.8 m above Henry St. With five floors from a Winthrop St ground floor at
~7.5: floor-to-floor ~3.65 m (estimate: 7.5 + 5 x 3.65 = 25.75, plus ~0.8 m roof structure / build-up to 26.58).
Use 3.65 m storeys starting at 7.5 unless closer imagery says otherwise; the window heads should line up with
those levels.

## Elevations (Google Maps 3D obliques from 8 headings + top-down, Street View from S Craig St / Winthrop St)

- **S, Winthrop St (15.9 m):** painted off-white / light-grey masonry. Shallow full-height pilasters divide the face
  into 4 bays; each bay has a pair of tall punched windows per floor (8 per floor), five rows above the ground floor
  band. Cobalt-blue painted sashes (the export pass corrected "dark" from the photo sphere and pano). Ground floor: two blue-painted doors (one near the W third, one near the
  centre) and a few small windows. A plain projecting cornice / coping band at the roof line in the same white.
- **E, gap to Craig Hall (49.4 m):** painted cream / off-white masonry (reads slightly buffer towards the N end),
  irregular punched windows, roughly 10-12 per floor on the upper floors, fewer and irregular near the S end;
  blue sashes. Faces a 3 m public walkway to Craig Hall (seen from Henry St) (low objects at z 10-12 in the gap: dumpster / utility).
- **N, Henry St (15.9 m):** painted white, punched windows in a regular grid (about 5-6 per floor), same coping.
  Main CMU entrance probably here (Henry St address); not confirmed in imagery.
- **W, a 1.2 m slot to 4517's E wing (49.4 m; Utica Way itself runs W of 4517):** dark charcoal / weathered brick party-style wall, no openings visible in the obliques.
  The neighbour at 4517 Utica Way stands 1.2 m off it with a low (roof 14.6, ~6.3 m high) wing along v 134-162,
  so the lower W wall is hidden from most viewpoints.
- **Roof:** rust-brown weathered membrane with a white coping on the S and N edges; grey HVAC unit and light-grey
  ducts round the roof court (centre-north of the roof, v 147-162); two small dark squares in the S half
  (top-down, approx. u -337, v 135 and u -330, v 129: hatches / vents; not in the lidar, so under ~0.3 m high).

## Not modelled (outside the building)

- Lidar returns 2.5 m above Henry St at v 175-180 (parked vans / trucks).
- Tree crowns (z 16-20) at the Winthrop St / Utica Way corner, S of the building.
- The neighbour at 4517 Utica Way (`way/543159676`, still procedural; the SEI hero's IoU waiver cites it too) and its low E wing,
  which is partly outside its OSM outline. Craig Hall E of the 3 m gap (u >= -322).
- Low objects in the E gap (u -324, v 151, h 3.7; u -320, v 137, h 2.7).

## Lidar check (`node scripts/hero.mjs verify utdc`)

`roof_residual_median_abs` 0.035 m, `roof_residual_p95_abs` 0.12 m, `cells_model_only_beyond_1m` 0,
`iou_lidar_tolerant` 0.834 (target 0.97, waived with `--accept-iou`). Every lidar-only cell is outside the
building. Massing pass: 112 of the 174 sit on or beside the OSM neighbours, and the other 62 are the 4517 Utica Way low wing
(u -344..-342, h 6-8 m), the corner trees (u -343..-340, v 119-122, h 10-13), vans on Henry St (h 2.7) and the E-gap
objects. After the facade and export passes the count is 168 lidar-only cells, 49 of them inside 4517's OSM outline
and none inside the footprint (review classification). With the neighbour cells removed the building has 0 model-only cells (`src/iou_cells.py` prints both
maps). The worst roof cell (1.0 m) is the 0.3 m pipe run at v 159.5, narrower than one DSM cell.

## Sources

- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024), via `ref.json`.
- OSM `way/29094259` (name, address, short name).
- CMU FMS custodial schedule for UTDC (room numbers by floor): https://www.cmu.edu/fms/services/custodial-schedules/utdcofficeschedule.pdf
- Google Maps 3D / Street View (reference only, not saved or traced).

## Uncertainties

- Floor count (5) and floor-to-floor height (3.65 m) are inferred from window rows, room numbers and the lidar
  roof height, not from drawings.
- The exact S-face window count (8 per floor in 4 pilaster bays) and the N and E window grids come from
  mesh-quality obliques; the facade pass should confirm them with Street View on Winthrop St and Henry St
  (Google's car has not driven Utica Way, Winthrop St or Henry St close to the building; the S Craig St panoramas
  at 299 and 201 S Craig St show the S and N ends at a distance).
- The W wall's material (dark brick vs dark paint) is not certain.

## Facades (facade pass, `src/facades.py`)

`src/facades.py` re-runs `massing.py` (no verify / save), rebuilds every other child collection of `UTDC`, adds box
UVs (1 unit = 1 m), runs the lidar check and saves. A backup of the pre-facade file is `src/_pre_facades.blend.bak`.

**Evidence:** Google Maps 3D mesh, Dec 2026, viewed inside a render-lock burst. The views were from the S (heading
358, square-on), SE (318), E (268 / 275), N (178), NE (205) and W (85). Street View does not reach the side streets
(see the massing notes). Nothing was saved or traced.

**Method:** as `fifth_4721`. Each wall gets a painted skin 0.18 m proud of the massing wall, with punched openings and
0.15 m reveals back to the glass. The massing stays the shadow and collider source. Small parts (sashes, rails,
louvre slats, archivolt, fans, duct flanges) sit in `UTDC_TRIM_DETAIL` with `cm_collide = 0`.

### Levels

| Item | z | Basis |
|---|---|---|
| Floor 1 (inferred) | ~9.15 | ~0.5 m over Henry St (8.4-8.9) |
| Storey height | 3.35 m | |
| Window sills / heads, floors 1-4 | 9.95/11.80, 13.30/15.15, 16.65/18.50, 20.00/21.85 | sills measured 9.9, 13.3, 16.5, 20.0, 23.3 on the heading-358 S view (21-22 px/m) |
| Floor 5 short windows | 23.35/24.45 | the top row is about 1.1 m tall on every face |
| Openings | 0.95 m wide, dark glass, black frame and meeting rail | |

The ground storey on Winthrop St (grade 7.1-7.4) is a half storey below Henry St.

### By face

- **S, Winthrop St (`F_S_*`):** this has **three** pilaster bays, not four as the massing notes guessed. Each bay has
  one pair of windows centred in it, so six per floor. The windows are at s 1.59 / 3.69 | 6.87 / 8.97 | 12.15 / 14.25
  from the SW corner. Measured positions sit ~0.35 m further E, which is edge-detection bias.
  - Corner piers are 0.60 m wide and the bay pilasters 0.50 m (at s 5.28 / 10.57), all 0.10 proud.
  - Continuous sill courses run across each bay. A plain projecting cornice band is at 26.58-26.98 under the coping.
  - Ground storey:
    - a narrow blue door under window 1;
    - a wider blue double door under window 2;
    - a dark door under window 4;
    - a 2.9 m dark louvre band 0.75-1.45 m above grade in the E bay.
- **E, gap to Craig Hall (`F_E_*`):**
  - The S ~6.5 m are blank: no openings, probably a stair.
  - Window pairs follow at v-offsets 8.6 + 8.3k ± 1.3 (k = 0..4), and a single column sits 2.5 m short of the NE
    corner. That makes 11 per floor on floors 1-5, with painted sills.
  - Craig Hall's roof and penthouse hide the lower storeys from every view, so the lower floors repeat the upper grid.
- **N, Henry St (`F_N_*`):**
  - There are no pilasters. Seven window columns, 2.2 m apart and symmetric, run on floors 2-5.
  - Floor 1 has windows only in the two W columns.
  - *Superseded by the export pass (see "Export pass" below):* the facade pass modelled a round-arched entrance with
    steps near the NE corner and a roll-up loading door in the middle. The Nov 2024 pano shows a keyhole relief (round
    window, panel, tall round-headed window, no door) and a recessed main-entrance portal.
- **W, Utica Way (`F_W_*`):** blank. It is painted dark charcoal (`MAT_PaintedMasonryDark`) over all but the S 6.3 m,
  which is white like the S face. It has a white coping along the roof wedge.
- **Copings:** a white cap on every skin top: S 27.00, N 27.40, W 26.95, E 26.58.
- **Roof (`F_Roof*`):**
  - The main HVAC unit has louvre slats on its long sides, three condenser fans on top and a lid lip.
  - The ducts have flanges every 1.5 m, and the pipe run sits on sleepers.
  - There are two small dark hatches (u -337, v 135; u -330, v 129; 0.9 m square, 0.25 m high) and three scuppers on
    the low E rim.

### Materials

(Facade pass; the export pass adds `MAT_StonePanelGrey` for the base, making 8 of 8, and moves the sashes to
`MAT_DoorBlue`.) There are 7 (8 allowed): `MAT_PaintedMasonry`, `MAT_RoofMembrane`, `MAT_MetalPanel` (from the massing),
`MAT_GlassDark`, `MAT_DarkBronze` (sashes, doors, louvres, hatches), `MAT_PaintedMasonryDark` (new, the W wall) and
`MAT_DoorBlue` (new, the Winthrop St doors).

### Results

- **Size:** 5916 visual triangles and 22 objects; `SHADOW_UTDC` 132 and `COLLIDER_UTDC` 4238 triangles; stats ok.
- **Verify** (`--accept-iou`, same waiver as the massing pass):
  - `iou_lidar_tolerant` 0.8398, up from 0.8338;
  - `roof_residual_median_abs` 0.039 m and `roof_residual_p95_abs` 0.12 m;
  - 0 model-only cells and 168 lidar-only cells;
  - `model_max_z` 28.92 (fan tops) against `dsm_max_in_footprint` 28.88;
  - `gate_missed` [], ok.

### Renders

Renders are in `renders/fac_*.png` (EEVEE and WORKBENCH):
- `fac_s`: Winthrop St, eye 1.6 m over the terrain, square-on;
- `fac_se`, `fac_se_wb`: Winthrop St SE oblique;
- `fac_ne`: Henry St from the NE;
- `fac_air`: an aerial from the SE.

They match the Google 3D views in bay and window counts, door positions and roof layout.

### Uncertainties (facades)

- Door and opening sizes are read from the mesh only, so they carry about ±0.3 m.
- The E face's lower storeys and the ground storey in the E gap are not visible. Its blank S stretch is real (seen at
  floors 3-5), but there may be a service door at grade there.
- (Resolved by the export pass: the "loading door" is the recessed main entrance and the panel is the building name.)
- Sash type is assumed to be double-hung (one meeting rail).
- The arch's detailing (archivolt and keystone) is assumed. The mesh shows only a round-headed opening with a lighter
  surround.

## Export pass (fixes after review)

Evidence added: **Google Street View, Nov 2024, pano `tY6oKs02jD4d7P-8bgMm5A`** on Henry St NE of the building
(camera about u -315.8, v 179.6), which sees the E half of the N face and the N ~20 m of the E face; and the Apr 2024
user photo sphere on Winthrop St (whole S face). Reference only, nothing saved or traced. Details and the defect table
are in REVIEW.md ("Fixes after review").

- **N, Henry St:** main entrance = a square recessed portal at u -334.5..-330.3, 1.8 m deep, from street grade (8.64)
  to 11.20, cut into `M_Body` (`PORTAL` / `PORTAL_ZF` in `src/massing.py`), with a glazed entry wall at the back.
  Over it the building name in blue applied letters (`SIGN_1`, z 11.40-13.20). Blue `4516` numerals at its E jamb
  (`SIGN_3`). Near the NE corner (u -328.0) a vertical keyhole relief: a round window (r 0.70, centre z 9.85), a
  projecting panel (z 10.70-12.50) and a tall round-headed window (2.2 m wide, z 13.00 to a 16.50 crown); the two E
  window columns lose their floor-2/3 windows there. A red CMU banner flush on the wall just W of the NE corner pier
  (`SIGN_2`, z 12.70-14.50).
- **All faces:** cobalt-blue sashes and frames (`MAT_DoorBlue`); a grey rock-faced stone base (`MAT_StonePanelGrey`)
  to about grade + 1.0 on the S, E and N faces.
- **E face:** full-height piers between the window pairs and at the corners, segmental-arched window heads, the NE
  single column with windows on floors 1 and 4 only, and the N window of the last pair on floors 4-5 only; a downpipe.
- **S face E bay:** a low wide blue-framed basement window in the base with a flush infill panel above (was a louvre).
- **Roof:** the condenser fans are a 2 x 2 cluster at the unit's N end; two conduit runs (u -329.3 and v 145).
- **Paint:** the E and N walls read warmer cream / beige (about 0.80/0.74/0.62) than the S face's off-white. Kept as
  one `MAT_PaintedMasonry`, since the stone base uses the 8th material.
- **Not changed:** the N windows' extra reveal depth (review 7) and the S-face standpipe.
- **Uncertainties:** keyhole, portal and sign sizes are scaled from one pano (about ±0.5 m); the portal depth (1.8 m)
  and the entry-wall layout inside it are assumed; the base's exact height on the N face away from the corner.
