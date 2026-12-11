# 4638 Winthrop St. (`winthrop_4638`, OSM way/543159706): massing notes for the facade pass

CMU-owned three-family house (1915, brick, ~125 m2 footprint) on the S side of Winthrop St, between Spring Way (W)
and S Neville St (E). A community garden (fenced, ~13 m wide) is to its W; to its E the ground drops ~3 m into a
lower parking lot. It is **grey-painted brick on every face**, with three parts:

1. a **two-storey front section** on Winthrop St, dark flat roof falling 13 deg toward the street behind a white
   cornice. It is wider than the house behind (0.5 m W, 0.85 m E). Its E bay is a lower **side-entry vestibule**
   with a shed roof falling E; the house door is on the vestibule's E face (Street View Nov 2024);
2. the **three-storey main block**, set back 3.65 m behind the front wall. Red-brown low gable (27 deg) with the
   ridge parallel to the street, gable ends W and E, and one **chimney on the ridge at each gable end**;
3. a **three-storey rear section** with a white flat roof (4 deg, falling S). It is narrower than the main block,
   leaving a SE notch (u 7.6..10.25, v < 3.9) where the main block's back eave overhangs.

Street View labels the pano in front "4638 Winthrop St"; the "4638" plaque is on the front face near the E corner.
The neighbour W of the garden is 4634 (OSM way/543159699, u -21.6..-14.5).

## Frames

- World: X east, Y north, Z = NAVD88 - 272 m.
- Grid G (all numbers below): origin O = (-147.47, 86.06) (OSM SW corner), rotated +5.85 deg:
  `x = OX + u cos - v sin`, `y = OY + u sin + v cos`. +u = ENE (toward S Neville St), +v = NNW (toward Winthrop St).
- h = Z - (-1.11) (ground median). The DEM falls W to E: +0.3 at the W side, -0.5..-0.6 at the front-W corner,
  -1.6 at the front-E corner, -1.3..-2.0 along the E side. It then drops to -4.6 at u > 13, v < 2 (the lower lot).
  Winthrop St centreline v ~19.5, S sidewalk edge v ~15.2. Model base Z -2.93 (0.4 m under the lowest nearby ground).

## Massing objects (`WINTHROP_4638_MASSING`, src/massing.py, 120 tris)

| Object | Extent (G) | Heights (h; Z = h - 1.11) | Notes |
|---|---|---|---|
| `M_Main_Walls` | u 0.00..10.25, v 3.90..8.40 | gable top under the roof | W and E gable walls |
| `M_Main_Roof` | u -0.05..10.28, v 3.43..8.86 | back eave 8.04, ridge v 6.167 / 9.42 (Z 8.31), front eave 8.02 | 26.9 deg back, 27.5 deg front, 0.22 m slab; slots shingle / trim |
| `M_Chimney_W` | u 0.30..0.95, v 5.70..6.50 | top 10.70 (Z 9.59) | on the ridge, just inside the W gable |
| `M_Chimney_E` | u 9.40..10.30, v 5.62..6.68 | top 10.08 (Z 8.97) | on the ridge at the E gable, flush with the E wall |
| `M_Rear` | u 0.00..7.60, v -0.55..3.96 | roof 7.92 (S) -> 8.27 (meets the back slope at v 3.89) | white membrane top |
| `M_Front_Walls` / `M_Front_Roof` | walls u -0.50..10.25, v 8.10..12.05; roof u -0.75..10.25, v 8.10..12.35 | roof h = 7.917 - 0.006u - 0.2423v: 5.9 at the main wall, 4.9..5.0 at the front eave | dark membrane top; 0.30 m deep cornice slab (trim) |
| `M_Vestibule_Walls` / `M_Vestibule_Roof` | walls u 10.00..11.10, v 8.05..12.05; roof u 10.25..11.42, v 8.05..12.25 | h = 5.10 - 0.19 (u - 10.25): 5.10 -> 4.88 at the E eave | shed falling E; door on its E face |

World corners: main SW (-147.87, 89.94), SE (-137.67, 90.98), NE (-138.13, 95.46), NW (-148.33, 94.42);
rear SW (-147.41, 85.51), SE (-139.85, 86.29); front NW (-149.20, 98.00), NE (-138.50, 99.09);
vestibule NE (-137.66, 99.18), SE (-137.25, 95.20); E door centre ~(-137.51, 97.74); front-wall middle (-143.72, 98.56).
A good street viewpoint is (-144.48, 105.97) looking S.

## Lidar fits (src/fit.py; robust LSQ, inliers / median |res|)

- main front slope h = 12.626 - 0.0080u - 0.5197v (182, 0.015); back slope h = 6.297 - 0.0064u + 0.5066v (120, 0.018).
  Ridge band returns p50 9.25 / p98 9.33 (the plane intersection, 9.42, is a sharp ridge; the real one is capped).
- rear roof h = 7.966 - 0.0043u + 0.0773v (215, 0.013)
- front section h = 7.917 - 0.0060u - 0.2423v (230, 0.034). The W strip u -0.75..0 reads +0.17 above the plane:
  a cornice lip or parapet at the W end (Street View shows the W bay's cornice sitting higher).
- vestibule: 48 returns at h 5.03-5.13 (u 10.3..10.9) and 4.85-4.92 (u 11.0..11.4), flat along v 8.05..12.22.
- edges: W p0 u -0.05; main E p98 10.19 / p100 10.31; rear E p98 7.58; rear S p0 -0.71 / p2 -0.55; main front eave
  p100 v 8.89, with front-section roof returns running in under it to v 8.4 (front wall 8.40). Back eave over the
  notch p2 v 3.44; back wall where the back slope meets the rear roof (v 3.89). Front-section eave p98 v 12.33-12.35;
  W eave p0 u -0.77; vestibule E eave p100 u 11.42.

## Verify (hero/verify.json)

roof median 0.088 m, p95 0.192 m, bias -0.077 (DSM max-per-cell on the 27 deg slopes reads 0.1-0.2 m high, while the
point-plane residuals are 0.015), 0 model-only cells, gate ok.

`iou_lidar_tolerant` is 0.951, which misses the 0.97 target. The cause is not the house. src/iou_cells.py labels all
8 lidar-only cells as the **wooden utility pole** at the front-E corner (u 9.9, v 14.2 = world (-139.07, 101.20),
returns stacked h 0.5..12.4) and the **overhead wires** along Winthrop St (thin returns at h 4.5-4.9, 7.4-7.7 and
10.2-10.5 over the sidewalk). With those masked, the tolerant IoU is 1.000. No `--accept-iou` is needed because the
gate (0.95) holds. The review should cite this.

## Elevations for the facade pass (Street View Nov 2024; Google top-down)

Material: painted brick, a light blue-grey (`MAT_PaintedMasonry`, ~(0.60, 0.62, 0.64)) on all faces; white
cornices / fascia; dark-framed (brown / bronze) 1-over-1 double-hung windows with thin white sills.

- **N / front (Winthrop St), v 12.05, u -0.5..11.1, two storeys.**
  - Ground floor (raised ~0.3-0.5 m; the sidewalk falls 1 m W to E): **glass-block windows**. There are two tall
    narrow ones near the E end (about u 7..8.5) and one wider, shorter one further W (about u 3..4).
  - The "4638" plaque is beside the E corner, about u 9.5.
  - Upper floor: a pair of windows at the W end (u ~0.5..2.5), then single windows at about u 4.5 and 6.5, then a
    pair at u ~8..10.
  - A deep **white cornice** with a fascia at the roof edge (v 12.35, h ~4.9). The W bay's cornice sits ~0.2 m
    higher (lidar +0.17) than the rest.
- **Main block N face above the front roof (v 8.40, h ~5.9..8.0):** a short third-floor wall with two windows, at
  about u 3.5 and 6.5. White frieze / fascia under the 0.45 m eave (h 8.0); red-brown roof above.
- **E face (u 11.1 vestibule / 10.25 main / 7.6 rear; faces the lower lot and S Neville St):**
  - Vestibule: a door near the front (v ~10..11) up a few steps from the falling sidewalk. A downspout at the front
    corner, a wall-mounted mailbox, and a "no parking" sign on the pole (not part of the house).
  - Main and rear E walls: three storeys of single windows, a tall glass-block strip at the ground floor, and
    gutters at the eaves.
  - The E gable (u 10.25) carries the E chimney on its ridge.
- **W face (u -0.5 front / 0.0 main and rear; faces the community garden):**
  - Front section: two storeys, one window each floor.
  - Main / rear: three storeys of single windows. The W gable rises to the ridge (h 9.4) with the W chimney just
    inside it.
  - A low element runs along the wall at u -0.9..-0.2, v 1.2..5.5, h 2.3..2.9 (about 1.7 m above grade): a fence,
    hood or AC units at a side door. In Street View it reads as a small canopy near the rear-W corner. It is not in
    the massing; add it as detail if it is confirmed.
- **S (rear, v -0.55):** a white flat-roof edge (coping, h ~7.9) and three storeys of windows; hardly visible
  (yard and the lower lot). 3 returns at u 5.4..6.2, v -1.2..-1.8, h 5.6..6.0 suggest a small rear landing or stair
  roof. It is not modelled; keep it simple.
- **Roofs:** main gable red-brown shingle (`MAT_RoofShingleBrown`), rear white membrane (`MAT_RoofMembraneLight`),
  front and vestibule dark membrane (`MAT_RoofMembraneDark`).

## Uncertainties

- Window counts and positions above come from oblique Street View; confirm them in the facade pass.
- Whether the vestibule is enclosed (modelled closed) or an open porch under a roof: Street View shows a solid
  painted E wall with a door, so it is treated as enclosed.
- OSM puts the front wall at v 12.93; the lidar eave is at 12.35, so the model follows the lidar (wall 12.05).
- OSM's E edge (u 10.47) leaves out the vestibule, which the lidar shows to u 11.42.

## Sources

- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024), via ref.json.
- Google Street View, Winthrop St, Nov 2024 (reference only); Google Maps top-down (reference only).

## Facades (src/facades.py, 2026-12-11)

Re-runnable: re-execs massing.py, rebuilds every child collection of `WINTHROP_4638` except the massing
(`FACADE_N/E/S/W`, `ENTRY`, `ROOFS`, `TRIM_DETAIL`, `ESCAPE_DETAIL`, `SIGN_DETAIL`), box UVs (1 unit = 1 m), runs the lidar
check and saves. Each wall gets a painted-brick skin 0.06 m proud of its massing face. The openings are recessed back to
the glass at 0.015, so the massing stays the shadow and collider source. Sashes, sills, glass-block joints, gutters,
rake boards, downspouts, the W canopy, the entry rail and the fire escape are `cm_collide = 0` detail.

**Evidence.** Street View panos, reference only; each camera fitted on known corners with vertical fov 90, f = 347.5 px:
- `-q_HChadnj2jXe5L1HS8Gg` (Nov 2024, from the ENE, heading 174) and `eQg4klWy_lVQ7pQDbZE5ag` (Nov 2024, from the WNW,
  heading 165): the front. The two fits agree to about 0.15 m, and the u values below are their mean. The front face
  fits only with its E corner at u 11.1, so **the vestibule is flush with the front wall and is a full two-storey bay**
  (window pair over the door on its E face), not a lower porch.
- `juFnjUGe-UvMgHKC3HtX0w` (Nov 2024, Winthrop St E, heading 215): the E faces. The E chimney fit lands on v 5.75..6.75,
  matching the lidar 5.62..6.68.
- `dobDNl0xhUhdmGmfeLL7KQ` (Nov 2024, Winthrop St W, heading 140): the W faces.
- `WiO3k0NBJ5hVk0b99D_W_Q` (Mar 2025, S Neville St, heading 265): the rear section's E wall and the fire escape.

**Corrections to the massing notes.**
- The front's second floor has **5 windows**: an E pair (u 9.33 / 8.23, 0.72 wide), one in the middle (5.55, 0.78) and a
  W pair (2.73 / 1.37, 0.88 wide). The glass is at h 3.00..4.50.
- The front's ground floor has two tall **glass-block** windows from grade + 0.15 to h 1.75: one at E u 8.85..9.75 and one
  in the middle at u 3.45..4.45. The earlier "two narrow + one short" reading was a parked car hiding the lower part.
- The "4638" plaque (`SIGN_1`) is at u 10.13..10.47, h 0.50..0.76. Three gas meters sit at the wall foot at u 2.65..3.13.
- The **W bay's raised cornice** spans u -0.77..3.85 (the step falls between the middle window and the W pair). It is
  modelled as a white parapet box 0.17 above the roof (matching the lidar W strip) and returns along the W face.
- The main block's front third floor has two windows at u 8.15 / 5.25, h 6.20..7.60, under a white frieze.

**Elevations.**
- **E face of the vestibule** (u 11.1): door v 9.85..10.75, sill h -0.30 (white leaf with a glazed upper half).
  - A window pair over it at v 9.75 / 10.85, a mailbox, and a downspout at the front corner.
  - The concrete landing (v 9.60..10.95) and 4 risers of 0.18 come down N to the walk (h -1.02), with a pipe rail on the
    open side.
- **E gable** (u 10.25): blank above. A glass-block strip on the ground floor at v 5.60..6.20 (per the massing notes) and
  a pipe at the back corner.
- **Rear E wall** (u 7.6): a window pair on the second floor (v 1.00 / 2.30), one on the third (v 1.65) and one on the
  ground floor (ASSUMED).
- **W faces:**
  - Front bay (u -0.5): a second-floor window at v 10.5 with a white AC sleeve under the sill, and a grey meter panel.
  - Main / rear (u 0): second-floor windows at v 4.00 / 0.75; the third floor is blank.
  - The low element is a white shed **canopy** (u -0.9..-0.06, v 1.2..5.5, h 2.62..2.97 falling outward) on two brackets,
    over a side door at v 3.3 (the door is ASSUMED).
- **Rear S face, all ASSUMED (not visible):**
  - Two windows per floor at u 2.0 / 3.9.
  - Doors at u 6.4 on the ground floor and onto the two fire-escape landings.
  - A black steel **fire escape**:
    - Landings at h 2.80 (u 3.0..7.6) and 5.65 (u 4.6..7.6), 1.2 m deep. The lidar landing returns are at u 5.4..6.2,
      h 5.6..6.0.
    - A flight between the landings, and a drop flight from the lower landing's E end down to the yard at u 9.4.
  - The notch S face (v 3.90) has one window per floor at u 8.95.
- **Roofs:**
  - White rake boards on both gables (0.07 m, covering the skin's top edge) and white box gutters on the front eave and
    over the notch.
  - A white metal coping around the rear flat roof (+0.06).
  - Concrete chimney caps (+0.05).
  - A thin white crown lip on the rest of the front cornice and the vestibule eaves.
  - The roof surfaces are the massing slabs.

**Materials (10):** `MAT_PaintedMasonry`, `MAT_TrimWhite`, `MAT_RoofShingleBrown`, `MAT_RoofMembraneLight`,
`MAT_RoofMembraneDark`, `MAT_Glass`, `MAT_GlassBlock` (new; the name contains "Glass" so night lighting treats it as
glazing), `MAT_DarkBronze` (sashes), `MAT_Concrete` (steps, caps) and `MAT_RailSteel` (fire escape, rails, meters).

**Renders** (`renders/facades/`, EEVEE, eye 1.6 m over the DEM at the fitted pano spots, lens 14): `front_wnw`,
`front_ene`, `east` and `west`. They match the Street View frames in window count and order, glass-block positions,
the cornice step, the vestibule door, window pair and steps, the chimneys, the W canopy and the fire escape.

**Stats / verify.**
- 2705 triangles, 35 objects, 10 materials. SHADOW 120 tris and COLLIDER 2022 tris, both ok.
- Verify does not regress:
  - roof median 0.088, p95 0.192, bias -0.077
  - `iou_lidar_tolerant` 0.9521 (was 0.9509), `iou_lidar` 0.8204
  - model-only cells beyond 1 m: 0; lidar-only cells: 8, still the utility pole and wires
  - gate ok; the only missed target is the tolerant IoU

**Open.** The rear S face, the notch, and the ground floors of the W and E walls were not visible (ASSUMED, above). The
exact form of the fire escape is assumed. Window heights come from scaling on oblique panos (about ±0.15 m).

## Export-pass changes (2026-12-11)

The massing table above predates the review fixes. The front wall is now at v 11.85, the vestibule bay starts at
u 9.45, the W bay has a false front (`M_Front_Parapet` + crown, h 5.65), the ridge is capped at h 9.32, and the
vestibule's E door sits in a 0.30 m niche. See REVIEW.md "Fixes after review".
