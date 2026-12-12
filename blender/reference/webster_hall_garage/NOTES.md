# Webster Hall Parking Garage: massing notes (pass 1)

OSM `way/103686985` (`building=parking`, `parking=multi-storey`, `building:levels=6`, `building:colour=beige`, flat roof),
slug `webster_hall_garage`, collection `WEBSTER_HALL_GARAGE`. Not CMU: the manifest needs `cmu:false`.
It sits behind Webster Hall (its own hero, `data/heroes/webster_hall.json`) between N Bellefield Ave and N Dithridge St,
north of Fifth Ave.

Script: `src/massing.py` (re-runnable, saves the .blend, runs verify against `ref_masked.json`).
Analysis tools: `src/uvgrid.py` (coded height maps in frame G), `src/prof.py` (edge profiles),
`src/neighbors_probe.py` (reads the Webster Hall and Bellefield Towers hero glbs into frame G, never saves),
`src/iou_cells.py` (classifies the lidar-only cells), `src/mask_ref.py` (writes `ref_masked.json`).

## What it is

Imagery checked: Google Maps 3D obliques from 8 headings plus top-down, Street View on N Bellefield Ave (Nov 2024, "135 N
Bellefield Ave") and N Dithridge St (Nov 2020). The OSM outline covers two different structures:

1. **West block**, labelled "Bellefield Professional Building" in Google Maps (135 N Bellefield Ave). It is a 7-storey
   block on N Bellefield Ave.
   - **Garage levels:** the lowest levels are open parking: concrete slabs on round columns, steel rails, and an
     arched metal canopy over the pedestrian entrance with a "MONTHLY PARKING" sign. The vehicle drive is beside it, on
     the south.
   - **Upper storeys:** a pale (off-white / beige) panel or stucco facade with regular punched windows.
   - **End bays:** both ends of the Bellefield face are full-height brown-brick bays (stair towers).
   - **Roof:** coated rust-brown, with rooftop HVAC units and a one-storey penthouse on the NW corner.
2. **East parking deck**, an open-deck garage between the block and Webster Hall's rear block (Kevin's Deli).
   - **Roof deck:** grey concrete with white stall stripes.
   - **Dithridge face:** the vehicle entrance on N Dithridge St is a white roll-up door, with 3 open deck levels above
     it and a pale concrete stair head at the SE corner.

The red-brick building directly north of the deck (flat roof 22.2, square light well, Art Deco stair window on
Dithridge) is **not** part of the garage. It has no OSM way. The same goes for two one-storey roofs (15.5) in the
notch north of the block. All of these are masked out of the lidar check (below), not modelled.

## Frame G

- Origin O = OSM vertex (−524.766, 257.883): the garage's corner at Webster Hall's NW corner.
- u runs along 22.25° (the garage's south line = Webster Hall's rear-block north face).
- v runs along 112.25° (north).
- Conversion: `x = Ox + u cos − v sin`, `y = Oy + u sin + v cos`. The script has `G(u, v)` and `rect(u0, u1, v0, v1)`.

## Objects (`WEBSTER_HALL_GARAGE_MASSING`, 32 objects, 702 tris)

| Object | G-frame extent | World corners | z | Notes |
|---|---|---|---|---|
| `M_Block` | u −26.75..21.95, v 17.7..36.9; north wing to v 42.8 for u < 1.1 | SW (−556.23, 264.14), SE (−511.15, 282.58), NE (−518.42, 300.35), step (−537.72, 292.45)/(−539.95, 297.91), NW (−565.73, 287.37) | ground−1 (9.6) → **33.43** | L plan. The outer faces are the parapet return lines: Bellefield face u −26.75 (OSM −25.8), east face u 21.95, south v 17.7, north v 36.9 / 42.8 |
| `M_BlockPar_*` | 0.45 m ring inside the faces (not under the penthouse) | | 33.23 → **33.70** | edge returns 33.65–33.77 |
| `M_Penthouse_E/N`, `M_PenthousePar_*` | u −26.75..−10.0, v 35.75..42.8 | SE (−547.56, 287.18) | roof **36.95**, parapet 37.22 | flush with the Bellefield and north wing faces |
| `M_PenthouseWell` + `M_PenthouseWall_W/S` | well u −26.3..−21.6, v 36.2..39.8 | | well floor **34.30**, walls 37.22 | sunken roof in the penthouse's SW corner (returns 34.2–34.3), with the 0.45 m Bellefield wall carried up past it |
| `M_RTU_1..4` | (−16..−11, 28..32.2), (−6..3.2, 26.3..30.2), (−9.2..−7, 22.2..24), (−2.4..−0.5, 32..34) | | 35.75 / 35.75 / 34.2 / 34.2 | rooftop units (Google 3D shows 4 grey units, 2 large) |
| `M_Deck_W` | u −0.3..12, v south line..16.45 | SW (−524.76, 257.08), NW (−531.27, 272.99) | ground−1 → heightfield | roof deck |
| `M_Deck_E` | u 12..52.3, v south line..17.45 | SE (−475.99, 276.79), NE (−482.97, 293.84) | ground−1 → heightfield | roof deck, N Dithridge St face at u 52.3 |
| `M_DeckPar_S/NW/NE/W/E/Step` | 0.25 m strips inside the deck faces | | deck + **1.10** | south parapet 21.46 over a 20.38 deck (u 2–12); 22.44–22.6 over 21.5 (u 44–49) |
| `M_Stair_SE` | u 49.0..52.3, v south line..5.3 | NW corner (−481.42, 281.34) | ground−1 → **24.65** | stair head at the Dithridge corner (returns 24.5–24.7) |
| `M_Stair_SE_Low` | u 46.2..49.0, v 1.6..5.4 | | → **23.75** | lower box west of it (23.4–23.8): an elevator or stair landing |
| `M_PassageEnd` | u −4.4..−0.3, from webster_hall's alley-roof edge (v 5.74..5.49) to v 8.4 | | 12.35 → **12.75** | north end of the covered alley from Fifth Ave. A 0.4 m slab: the alley stays open below it |

**Deck heightfield.** The top is sampled at u nodes −0.3, 4, 8 … 48, 52.3 and at v = south / middle / north (p25 of
the deck returns, so the cars are left out):

| u | −0.3 | 4 | 8 | 12 | 16 | 20 | 24 | 28 | 32 | 36 | 40 | 44 | 48 | 52.3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| z | 20.49 | 20.40 | 20.30 | 20.26 | 20.36 | 20.44 | 20.57 | 20.71 | 20.86 | 21.00 | 21.14 | 21.30 | 21.48 | 21.65 |

Across v the deck is flat to ±0.05. It drains to a low line at u ≈ 10, and there is a 1.4 m rise to the Dithridge
entrance.

**North slot.** There is an open slot with no returns along v 16.5–17.6 between the deck and the block, west of u 12.
East of u 12 the deck reaches v 17.4, with a 0.3–1 m gap to the brick building.

## Where it meets the neighbouring heroes

- **Webster Hall.** Its rear block's north face runs from (−0.58, −0.69) to (43.67, −0.88) in G (webster_hall.glb,
  `SHADOW_WEBSTER_HALL`). The deck's south face is that line moved 0.05 m into Webster Hall (`v_south(u)`), so there is
  no crack and no coplanar face.
  - Webster Hall's limestone sills (v −0.51) end up inside the deck.
  - The rear block (roof 25.37, parapet 25.70) rises 3–4 m above the deck parapet, so only its top window row shows,
    which matches webster_hall's export-pass defect 8.
  - East of u 43.67 the deck's south face is exposed over an open yard (no returns, u 44–52, v −7..−1). Webster Hall's
    one-storey north low block is further south (v ≤ −6.8).
- **Webster Hall's west alley roof** (12.75) ends at the line (−4.81, 5.76)..(0.28, 5.46). `M_PassageEnd` continues it
  with the same top from exactly that edge to v 8.4, where the lidar's 12.7 returns stop. Webster Hall's prism reaches
  u 0.28, so 0.6 m of it is hidden inside the deck's west end.
- **Bellefield Towers.** Its low north wing (18.05) has its north face at v 15.58–17.16, and its east face at
  u −3.96..−4.63 is the alley's west side.
  - The block's south face (v 17.7) is 0.5–0.9 m north of the wing, with no overlap.
  - The alley between the tower and the deck is 4 m wide (u −4.4..−0.3).

## Lidar check (`node scripts/hero.mjs verify webster_hall_garage --ref blender/reference/webster_hall_garage/ref_masked.json`)

`ref_masked.json` (from `src/mask_ref.py`) sets the DSM to the DEM inside these outlines:

- Webster Hall (`way/44157445`) and Bellefield Towers (`way/104205387`, grown by 1 m for its wall smear into the
  alley). Both are their own heroes.
- The unmapped brick building north of the deck (G u 22.3..58, v 17.6..53).
- The two unmapped one-storey roofs north of the block (u 1.1..10.5, v 37.2..53; u 17..22.4, v 37.2..43).

The garage's own OSM outline is never masked.

| Metric | Value | Target |
|---|---|---|
| `roof_residual_median_abs` | **0.04** | ≤ 0.15 ✓ |
| `roof_residual_p95_abs` | **1.005** | ≤ 1.0 (missed by 0.005) |
| `roof_bias_median` | −0.02 | |
| `cells_model_only_beyond_1m` | **0** | 0 ✓ |
| `cells_lidar_only_beyond_1m` | 289 | |
| `iou_lidar_tolerant` | **0.883** | ≥ 0.97 (gate 0.95) ✗ |

Explanations:

- **p95 miss: parked cars.** The worst cells are all on the open roof deck, where the DSM is 1.4–1.7 m above the deck
  (cars). For example (−515, 266): model 20.28, DSM 22.0. The deck surface itself fits to ±0.05.
- **IoU miss: trees and the yard north of the block, none of them garage structure.** Results from `src/iou_cells.py`:
  - 198 of the 289 lidar-only cells are rough canopy (p90−p10 > 1 m).
  - The rest are smooth canopy of the same street trees on N Bellefield Ave (u −42..−28, returns 15–29) and
    N Dithridge St (u 53–57, returns 19–26, above the 22.7 deck parapet).
  - Also counted there: low sheds and a tree in the yard north of the north wing (u −18..2, v 44–50, 14.5–20).
  - Only 18 lidar-only cells lie within 2 m of the OSM outline, and all of them are those trees or the yard. Leaving
    out the cells more than 2 m from the outline, the tolerant IoU is **≈ 0.992**.
- The export pass therefore needs this waiver:
  `--accept-iou "street trees on N Bellefield Ave / N Dithridge St and the sheds and tree in the yard north of the block fill verify's 6 m ring (243 of 256 lidar-only cells are more than 2 m outside the outline; the 13 near cells are Dithridge street-tree crowns and the north yard; 0 model-only cells); excluding them iou_lidar_tolerant ≈ 0.994"`
  (updated in the export pass from the review's count after the facade pass; the massing-pass count was 271 of 289).
  The review should confirm it from the same `iou_cells.py` map.

`node scripts/hero.mjs stats webster_hall_garage`: 702 triangles, 6 materials, `SHADOW_WEBSTER_HALL_GARAGE` 430 tris,
`COLLIDER_WEBSTER_HALL_GARAGE` 430 tris, ok.

## For the facade pass

**Ground and levels**

- Ground (DEM):
  - Bellefield Ave front 12.4–12.9.
  - Under the deck it falls from 11.6 (north) to 10.5 (south, along Webster Hall).
  - Dithridge entrance about 11.8–12.0.
- Block: about 21 m from grade to the roof. OSM says 6 levels; the lidar and the obliques give 7 storey bands of
  about 3.0 m (33.43 − 12.5 ≈ 20.9 m), plus the penthouse storey (3.5 m).
- Deck: 3 parking levels plus the roof deck. Grade is about 11.0, the roof deck 20.3–21.65, so the levels are about
  3.1 m apart, with the deck ramping up toward Dithridge.

**N Bellefield Ave face (west, u = −26.75, 25.9 m wide plus the step)**

- Brown-brick end bays (about 4 m) at both ends, full height. The north one rises into the penthouse.
- **Garage levels:** about 2 bottom levels are open: round concrete columns, slab edges and steel guard rails.
  - Pedestrian entrance near the south end: an arched (barrel) metal canopy on posts, a short stair and ramp, and a
    "MONTHLY PARKING" panel, which is too small to read, so give it a `(…)` note.
  - Vehicle drive at the south end, beside Bellefield Towers.
- **Upper storeys:** pale off-white panel or stucco, about 5 rows of punched windows, and a thin coping at 33.7.
- Material names: `MAT_Stucco` (pale), with a new `MAT_BrickBrown` for the end bays.

**North and east faces of the block**

- Same pale facade with window rows. Google 3D shows regular single windows on the north face and the north wing.
- The east face over the deck (u 21.95) rises 12–13 m above the deck, which shows window rows from the south as well.

**South face of the block (v 17.7)**

- Over Bellefield Towers' wing and the deck slot. Window rows above about 21 m; the lower part is hidden by the deck
  and the towers' wing.

**Deck faces**

- Open-deck slab edges (`MAT_Concrete`) with guard rails or cable rails between them, and the deck spandrel / parapet.
- **N Dithridge St face (u 52.3, 18.4 m wide):**
  - A white roll-up door at the centre, about 4.5 m wide and 3 m high, at the vehicle entrance.
  - 3 open levels above it.
  - A small sign above the door, too small to read on Street View.
  - The pale concrete stair head at the south corner, against Webster Hall's beige low block.
- **Roof deck (`MAT_ParkingDeckGrey`):** white stall stripes in two rows along u. Light poles are not in the lidar;
  leave them out unless imagery shows them.

**Penthouse and roof**

- Penthouse: pale walls, a flat membrane roof, and the sunken well at the SW corner. Its walls show from Bellefield
  above the roofline (Street View: brick bay rising through the roof).
- Block roof: rust-brown coating (`MAT_RoofBrownCoat`) and grey HVAC units.

**Signs**

- None legible from the street in the imagery seen.

## Uncertainties

- **Which levels are open parking on the Bellefield face, and how the block's interior splits into garage and
  offices.** OSM calls the whole outline a parking garage; Google labels the block "Bellefield Professional Building".
  The massing is solid either way; the facade pass should set the open / windowed split from Street View.
- **The deck's north slot (v 16.5–17.6, u < 12)** has no returns. It may be an open light slot or a ramp opening;
  the massing leaves it open.
- **The two one-storey roofs north of the block and the brick building north of the deck** are assumed to be other
  owners' buildings. They are masked from verify, not modelled. If the review finds that the 15.5 roof in the notch
  (u 1.1..10.5) is a garage annex, add it as a prism at 15.3–15.9.
- **Dithridge face position (u 52.3).** Street trees overhang it. The deck returns stop at u 52.25 and the OSM line is
  at 52.28.

## Sources

- USGS 3DEP lidar (PA_17County_D24, 2024).
- OSM `way/103686985` tags.
- Google Maps 3D and Street View (reference only, not traced or saved).

# Facades (pass 2)

Script: `src/facades.py` (re-runnable: re-execs `massing.py`, swaps the solid penthouse well walls for an open brick
frame `M_PenthouseWellFrame` in the MASSING collection, rebuilds every other child collection, box UVs, verifies
against `ref_masked.json`, saves). Renders: `renders/facades/` (bell68, bell40, bell110 = the Street View spots on
N Bellefield Ave; dith248 = 125 N Dithridge St; aerial_e, roofdeck, penthouse).

## What the imagery shows (Street View Nov 2024, Google Maps 3D; reference only)

- **N Bellefield Ave face.** A plain white painted wall with **three rows** of tall single-hung windows (a pair next to
  the brick tower, then 6 singles), carried on a **transfer beam whose underside is three shallow segmental arches**
  between two **round concrete columns** and a plain south corner pier. Under it **three open parking levels** (L1 at
  grade, slab edges at 15.3 and 18.3, two dark steel guard rails per level).
  - Middle bay: the **vehicle entrance** (yellow clearance bar, gate posts with raised arms, a ticket column).
  - North bay: the **glass lobby** under a grey **barrel-vaulted canopy** on dark posts, with steps and handrails down
    to the walk.
  - North of it a **brown-brick stair tower** (v 35.75–42.8) rises the full height and ends in a brick frame with a
    large open rectangle (the sunken well of the penthouse; sky shows through).
  - The NOTES "brick bays at both ends" was wrong: the tan wall at the south end is Bellefield Towers' low wing.
    The pedestrian entrance is at the **north** end, the vehicle entrance in the **middle** bay.
- **N Dithridge St face.** Cream glazed-brick stair tower at the south (Webster Hall) corner with a blue
  "LEASES ONLY" plate; a **white roll-up door** under a cream board "WEBSTER HALL • PARKING GARAGE •" and a small
  "PERMIT PARKING ONLY" plate; two open deck levels above (concrete slab edges, pipe rails); L1 north of the door is open
  (columns, equipment behind).
- **Google 3D.** Rust-brown roof, grey units, white parapet coping; the east face is plain white with two small windows
  and a brown-brick bay at its north end; the roof deck is grey with white stall lines along both long sides.

## Model (`WEBSTER_HALL_GARAGE_*`)

| Collection | Contents |
|---|---|
| `_FACADE_W` | Bellefield: brick tower skin, arches + beam + columns + pier, open-level voids and slab edges, lobby storefront, canopy, landing + steps, gate posts, signs 4–5 |
| `_FACADE_O` | other block faces (north brick, east brick bay, south L3 opening), penthouse door + louvres, roof door of the stair, alley and yard sides of the deck |
| `_FACADE_E` | Dithridge: roll-up door, head band, slab edges, columns, cream stair-tower skin, apron, signs 1–3 |
| `_ROOFS` | white copings (block parapet, brick tower, stair head), door pad |
| `_WINDOW_DETAIL` | 3 rows of windows on every block face (glass, white frame, meeting rail, reveal, sill), `cm_collide = 0` |
| `_RAIL_DETAIL` | guard rails, handrails, gate arms, door pulls, roll-up door ribs, `cm_collide = 0` |
| `_ROOF_DETAIL` | white stall lines on the roof deck (36), louvre bands on the rooftop units, `cm_collide = 0` |

Levels used: Bellefield grade 12.57–12.9, L2 15.3, L3 18.3, arch springing 21.0 / crown 21.75, beam top 22.4, window
sills 23.30 / 26.75 / 30.20 (1.75 m tall). Deck levels on Dithridge = roof − 3.15 k (roof 21.63, L3 18.48, L2 15.33);
on the alley side roof 20.48 (L3 17.33, L2 14.18).

## Entrances

| Entrance | Faces | World (x, y) | Sill / grade | Modelled |
|---|---|---|---|---|
| Pedestrian lobby (glass double door) | N Bellefield Ave sidewalk | door (−562.51, 279.50), canopy end (−567.11, 277.94) | landing 12.93 (DEM 12.86 at the face) | storefront, double glass door, barrel canopy on 4 posts, landing under the canopy, 3 treads (4 risers of 0.133 m) to the walk at 12.4 (−568.22, 277.49), handrails |
| Vehicle entrance (Bellefield) | N Bellefield Ave | (−559.65, 272.51) | grade 12.57 | dark L1 opening in the middle bay, clearance bar, gate posts with raised arms, ticket column |
| Vehicle entrance (Dithridge) | N Dithridge St | door centre (−479.41, 285.14) | 11.76 | white roll-up door 4.7 m × 2.35 m, coil box, jambs, concrete apron, sign board |
| Open L1 bay north of the Dithridge door | N Dithridge St | (−481.62, 290.55) | ~11.9 | dark opening with a rail; whether it is a pedestrian way is not visible (equipment behind) |
| Roof-deck stair door | the roof deck | (−482.75, 280.90) | 21.45 | steel door on the north face of the lower stair box |
| Penthouse roof door | the block roof | (−552.28, 285.25) | 33.43 | steel door + pad |

The player stops at the massing faces (open levels are dark panels on the solid massing, like East Campus Garage).
The landing and treads are in the collider; every riser is ≤ 0.35 m.

## Landscape hand-off

- **Bellefield driveway apron** in front of the middle bay, from the face (−559.65, 272.51) to the curb (about
  (−566.4, 269.8)), concrete, falling 12.57 → 12.1; the yellow centre line and the white arrow painted on it.
- **The walk from the foot of the lobby steps** (−568.22, 277.49) to the N Bellefield Ave sidewalk, and the planting
  beds either side of the steps; the "130" address monument at the sidewalk just north of the steps (position not measured).
- The planting strips along the Dithridge face (hedges either side of the door) and the street trees on both streets.

## Signs

| Node | Text | Where |
|---|---|---|
| `SIGN_1` | `WEBSTER HALL • PARKING GARAGE •` | cream board over the Dithridge door |
| `SIGN_2` | `PERMIT PARKING ONLY` | small cream plate between the board and the door |
| `SIGN_3` | `LEASES\nONLY` | blue plate on the cream stair tower |
| `SIGN_4` | note (clearance bar, illegible) | Bellefield vehicle entrance |
| `SIGN_5` | note (blue monthly-parking plate, too small to read) | Bellefield column |

**Hand-off for the integrate step (`data/signs.json`, shared file, not edited by this lane):** `SIGN_1` and `SIGN_2`
are dark brown letters on the cream board (Street View), so they need
`{"style": {"font": "sans-bold", "colour": "#4a2a1c", "background": "none"}}`. With the hero default (light letters)
they would not read on the cream panel.

## Verify after the facade pass

`node scripts/hero.mjs verify webster_hall_garage --ref blender/reference/webster_hall_garage/ref_masked.json`:
`iou_lidar_tolerant` **0.8968** (massing 0.8833, so no regression: the canopy and the beam fill a few Bellefield cells),
`roof_residual_median_abs` 0.04, `roof_residual_p95_abs` 1.005 (parked cars, unchanged), `cells_model_only_beyond_1m`
0, `iou_osm` 0.9255 (the canopy and steps stand outside the outline). The gate still needs the massing pass's
`--accept-iou` waiver.

`node scripts/hero.mjs stats webster_hall_garage`: **12,980 triangles**, 45 objects, 20 materials, SHADOW 502 tris,
COLLIDER 9,140 tris, ok.

## Open questions for the review

- **Brick extent on the Bellefield face.** Modelled over the whole north wing (v 35.75–42.8) and 7 m round the NW corner.
  Street View at heading 68 shows the brick frame at v ≈ 35–40 and trees in front of the rest; the Google 3D oblique from
  the SW supports a ~6–7 m brick strip. The penthouse's north part (v 39.8–42.8, 36.95) could not be seen from the street.
- **North face of the block** (yard side): not visible in any imagery; given the same three window rows as the other
  faces. Whether its lower levels are open parking is unknown, so they are left solid.
- **Dithridge parapet.** Street View reads the top edge as a slab edge with a pipe rail. The massing keeps the 1.1 m
  solid parapet that the lidar fit gives.
- **Roof-deck stall lines.** Laid out at 2.75 m along both long sides (Google 3D shows two rows). They are not measured
  stall by stall.
