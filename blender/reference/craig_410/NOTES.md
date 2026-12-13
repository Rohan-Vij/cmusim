# S Craig St storefront, Caliban Book Shop (`craig_410`, OSM way/324870284): massing notes

This is a one-storey shop on the **west side of S Craig St**, in the block between Fifth Ave and Forbes Ave. It is
private retail, **not CMU** (`cmu:false`). OSM tags say only `building=retail`. Tenants: **Caliban Book Shop** (the
navy storefront; Google pins it at the middle of the front) and **Karen's Book Row** (Google pins it on the rear half
of the same roof, so the shop runs deep). The door in the next bay north (Mario Czonstkowsky DMD / LiveWell Dentistry
of Oakland) is numbered "410". That bay sits under the white two-storey building, so it belongs to the north
neighbour, not to this hero.

Neighbours (from ref.json and Google 3D):

- **North:** way/324870286. `#auto1` is the white-painted two-storey building with a dark hipped roof (Phantom of
  the Attic Games; h 8-10 m over 6.05). Its south eave overhangs our roof edge from v 13.3. `#auto0` is its low rear
  ell (roof at our level, u 0..6) behind an open areaway (see the NW notch). Never hide or model it.
- **South:** way/324870282, a slightly taller one-storey block (roof h 3.2-3.8, parapet h 3.7-4.1 at v -1.0..-0.6).
  Its front has the A2 Tacos y Tequila sign, with a grey sloped awning / mansard band. Rose Tea Cafe is further south.
- **West (rear):** an open car park ~1.1 m above the S Craig sidewalk (DEM 6.25-6.65 along the rear wall).
- **East (front):** the S Craig St sidewalk with two street trees, a cast-iron lamp post and a parking sign, then
  angle / parallel parking.

Sources: the lidar (USGS 3DEP 2024 QL1, in ref.json); Google Maps 3D at headings 0, 90 (twice), 180 and 270; Street
View Sep 2026 from the east kerb of S Craig St (in front of 411 S Craig), headings 262-270. I found no architect, date
or published drawing. The building is a plain early/mid-20th-century commercial one-storey with a later storefront.

## Frames

- Grid G: origin O = (-312.031, -17.05) (the OSM SW corner), rotated TH = 4.7 deg.
  u = dx cos + dy sin (+u = east, toward S Craig St); v = -dx sin + dy cos (+v = north).
  **The front (S Craig St) is the EAST face, at u = 29.50.** Heights: h = Z - 6.05 (Z = NAVD88 - 272).
- The model follows the lidar: **u 0.95..29.50, v -0.40..14.45** (28.55 x 14.85 m) less the NW notch
  (u 0.95..6.05, v 13.40..14.45). The OSM outline (u 0..29.5, v 0..14.6) is ~0.9 m long at the rear and ~0.4 m north
  of the real south wall.
- World corners: SW (-311.05, -17.37), SE (-282.60, -15.03), NE (-283.81, -0.23), notch (-307.19, -2.15) /
  (-307.10, -3.20), NW (-312.18, -3.62).
- Ground: the S Craig St sidewalk (DEM 1 m outside the E face) rises from 5.13 at the south end to 5.50 at the
  north. The rear car park is 6.25-6.35 (6.64 at the NW corner). The south passage / neighbour side falls from 6.3 (W)
  to 5.4 (E). Model base Z 4.82 (lowest ring cell 5.12 - 0.3).

## Massing (src/massing.py, collection CRAIG_410_MASSING)

| Object | Extent (G) | Heights (Z) | Notes |
|---|---|---|---|
| `M_Main` | u 0.95..29.50, v -0.40..14.45, NW notch cut | base 4.82, coping **8.73** (h 2.68), roof 8.64 | walls straight to the coping; 0.25 m coping ring; roof plane h = 2.589 + 0.00035 u - 0.00017 v (median abs res 0.031 m over 3,875 returns): flat at Z 8.64 |
| `M_FrontBox` | u 27.00..29.48, v 3.50..9.80 | top **9.97** (h 3.92) | raised box flush with the front, over the middle storefront bay. In Street View it is the grey rendered wall that rises behind the navy fascia. Lidar u p1 26.93 / p99 29.42, v p1 3.34 / p99 9.90, h p50 3.89 / p90 3.96 |
| `M_RTU_1` | u 3.55..4.80, v 0.10..1.95 | top 10.12 (h 4.07) | grey rooftop unit on the S edge |
| `M_RTU_2` | u 10.90..12.10, v 0.35..2.05 | 10.12 | ditto |
| `M_RTU_3` | u 21.50..22.75, v 0.45..2.30 | 10.12 | ditto |
| `M_Vent_1` | u 5.20..5.70, v 5.55..6.00 | 9.90 (h 3.85) | vent stub (5 returns, h 3.72-3.86) |
| `M_Vent_2` | u 8.55..9.00, v 8.30..8.70 | 9.95 (h 3.90) | vent stub (2 returns, h 3.90-3.93) |

Triangles: 116 (shadow 116, collider 116). Materials: `MAT_PaintedMasonry` (walls, placeholder grey),
`MAT_RoofMembraneDark`, `MAT_MetalGrey`.

## Elevations (for the facade pass)

The building is **one storey**: about 3.5 m from the sidewalk to the coping at the front (5.13-5.50 to 8.73), and only
2.1-2.5 m above the raised rear car park.

- **East, the S Craig St front (u 29.50, 14.85 m wide).** From south (left, seen from the street) to north
  (Street View Sep 2026):
  - **South bay, v ~-0.4..3.5.** A big shop-window bay of tall square-paned display glazing (book shelves behind) in a
    thin dark frame on a low dark base, under a **navy-blue fascia band** (~0.8 m) with a light grey coping cap at the
    top. The raised box does not reach this bay.
  - **Middle bay, v 3.5..9.8, under `M_FrontBox`.** The main **Caliban storefront**, painted navy: navy pilasters,
    tall glazed panels with a navy frame and transom, and a **red door** (single leaf, about mid-bay, v ~6-7) with a
    glazed upper half. Above it is a navy sign fascia. The wording is not legible in the imagery, so use a `(...)`
    note instead of inventing it. Above the fascia is the **grey rendered face of `M_FrontBox`**, rising to Z 9.97.
  - **North part, v 9.8..14.45.** The navy storefront continues (more display glazing; book carts stand outside), up
    to a **dark brick pier** at the party line with the dentist bay of the white building. The coping here is at
    the main level (8.73). The street tree hides most of it, so check Street View again before you detail it.
  - Sidewalk props in front (lamp post, P sign, blue book carts) are not part of the building.
- **North (v 14.45 / notch).** A party wall with the two-storey neighbour for u 6.05..29.5, which is hidden. The notch
  faces (u 6.05 and v 13.40, over u 0.95..6.05) look into a narrow open areaway; paint them as plain grey block.
- **South (v -0.40).** A party wall with way/324870282, whose roof is ~0.7-1.2 m higher. Nothing of ours shows.
- **West (rear, u 0.95).** Faces the car park and is only ~2.3 m tall above it. Google 3D shows a plain grey/dark
  painted block or brick wall with a light coping. No openings could be made out (the trees at the SW corner hide
  part of it). A rear service door is likely but not confirmed.
- **Roof.** A **dark grey membrane** with **white-sealed seams** that outline a grid of about 8-10 rectangular
  flush skylight / hatch curbs (about 2 x 3 m each, two rows along the middle of the roof). Their height is below the
  lidar noise, so model them as thin (<= 0.15 m) curbs or flat lighter panels. Three grey RTUs sit on the S edge and
  two vent stubs as listed, plus a light coping all round.

## Lidar check (hero/verify.json)

- `roof_residual_median_abs` **0.057**, `roof_residual_p95_abs` **0.228** (163 cells): both targets met.
- `iou_lidar_tolerant` **0.557**, `cells_lidar_only_beyond_1m` 338, `cells_model_only_beyond_1m` **28**.
  An **`--accept-iou` waiver is needed.** `src/audit.py` writes `src/_audit.json` (re-run it after any change). It
  shows:
  - **Lidar-only (338): none inside our outline.** 135 are the north neighbour way/324870286 (two-storey + rear ell),
    101 are way/324870282 to the south, and 102 are open ground. Of those, 63 are the S Craig street-tree crowns and
    poles east of the front (u > 29.5) and 39 are trees at the SW / rear corner (u < 1.9, v < -2).
  - **Model-only (28): all are real roof.** Every one of the 28 cells has raw returns whose median sits on the modelled
    roof (Z 8.61-8.67). They fail the verify mask (DSM - DEM > 2.5 m) only because this one-storey roof stands just
    2.0-2.46 m above the raised rear ground (DEM 6.2-6.6). They are the rear third of the roof (u 1..10). Lowering the
    roof or pulling in the wall would make the model wrong.
  - Suggested waiver text: "lidar-only cells are the N and S party-wall neighbours (way/324870286, way/324870282) and
    S Craig / rear street trees, none inside the outline; the 28 model-only cells are the real rear roof (raw returns
    on Z 8.64) that the DSM-DEM > 2.5 m mask misses because the one-storey roof is only 2.0-2.5 m above the raised rear
    car park (src/_audit.json)".

## Uncertainties

- The tenant split between Caliban and Karen's Book Row, and the exact bay widths, are estimates from one Street View
  position at an angle, with a tree in front. Re-check from a closer pano before you place mullions.
- The north line at u 6..29.5 (v 14.45) runs under the neighbour's eave, so the lidar can only see up to v ~14.3-14.4.
  The OSM line is v 14.62. The 0.2 m difference is invisible (party wall).
- The rear wall material is uncertain (Google 3D is blurred there).
- The front coping heights of the south and north bays may differ by ~0.1-0.2 m from the main coping (fascia caps).
  The lidar does not resolve this.

## Facades (src/facades.py)

`src/facades.py` is re-runnable. It re-execs `massing.py`, rebuilds `M_Main` with a NE notch, rebuilds every other
child collection of `CRAIG_410`, adds box UVs, runs the lidar check and saves. Triangles: **1,348** (shadow 132,
collider 1,092). 16 materials, all shared names.

### Evidence
- Street View, Sep 2026, east kerb of S Craig St:
  - the 411 S Craig pano, frontal, headings 262 / 290 / 300 at fov 20-32 (the camera was fitted at u 39.9, v 5.6;
    see below);
  - the pano just south of it, heading 300 (the S pier and its return, and the raised box's grey-blue S side);
  - the 404 S Craig pano, headings 228-245 (the sign, the goosenecks, the dentist bay and the box's N side).
- Google satellite / 3D top-down for the roof.
- Positions along the front come from a camera fit: vertical-fov focal length (f = 1114 px at fov 32), fitted to the
  S edge, the box corners and the dentist bay's piers, residual ~8 px. The 404 pano gives the same dentist-bay
  positions to ~0.1 m. Heights are Z = 7.61 + (320 - y) / 107 px. The camera Z comes from the coping (8.73) and
  checks against the sidewalk (5.3) and the box top (9.97).

### Corrections to the massing notes
- **The "410" dentist bay is part of this building**, not the north neighbour's. It is one storey under our coping.
  The white two-storey building's south wall rises *behind* it: it is the graffiti wall seen above our roof from the
  SE. From the NE there is sky above the dentist bay. The bay's north pier ends at v ~13.3-13.75. North of it is the
  white building's red exterior stair.
- **NE notch, u 27.90..29.50, v 13.75..14.45.** At the front the roof returns stop at v 13.7-13.8 (u 28-29.5,
  `_pts.npy`). Returns at h 1.4-2.1 just north of that are the neighbour's stair. `M_Main` is rebuilt with this
  notch. West of u 27.9 the neighbour's eave hides the line, so 14.45 is kept there. The verify metrics did not move
  (see below).

### East: the S Craig St front (`CRAIG_410_FACADE_E`), south to north
| v | What | Heights (Z) |
|---|---|---|
| -0.40..0.05 | dark brick pier (`MAT_DarkBrick`), 1.2 m south return | to 8.55, metal coping cap 8.55-8.78 |
| 0.05..3.50 | display bay: two-lite plate glass in a light aluminium frame (`MAT_MullionSilver`), mullion v 1.68, low transom bar 6.04; dark brick base; plain navy fascia | base to 5.46, glass 5.46-7.87, fascia 7.87-8.55, cap 8.55-8.78 |
| 3.50..3.90 | raised box S corner pier, dark brick | to the box top 9.97 |
| 3.90..4.29 | narrow recessed brown wood door (half hidden by the lamp post in every pano) | sill 5.35, leaf to 7.60 |
| 4.29..9.42 | **Caliban storefront**, navy (`MAT_PaintNavy`): pilasters 4.29-4.57 / 5.87-6.20 / 7.05-7.50 / 8.70-8.80 with capitals; windows 4.57-5.87 and 7.50-8.70 (mullions 5.25 / 8.10, transom 7.27) over navy kick panels; **red door** 6.20-7.05 (`MAT_DoorRed`, glazed upper half, glazed transom); light-framed glass door with a brown kick panel 8.80-9.36; grey jamb strip to 9.42 | kick to 5.76, glass 5.76-7.84, sign fascia 7.91-8.74, navy cornice 8.74-8.93 (0.24 m deep) |
| 3.90..9.42 above the cornice | light grey render face of the box (`MAT_Stucco`), projecting top band 9.55-9.91 (0.30 m) under the box coping, four gooseneck sign lamps (v 4.75 / 5.95 / 7.40 / 8.65) | 8.93-9.97 |
| 9.42..9.82 | raised box N corner pier, dark brick | to 9.97 |
| 9.82..13.30 | **"410" dentist bay**: dark brick jamb and base; brown wood-framed shop window 9.88-11.35 (sill 5.95, transom 7.60); dark-framed glass door 11.40-12.25; aluminium "410" door 12.30-13.25; black sign over a white sign; white cornice cap | glass to 7.88, white panel 7.97-8.24, black panel 8.24-8.58, cap 8.58-8.79 (0.30 m deep) |
| 13.30..13.75 | dark brick north pier; the NE notch faces (dark brick) behind it | to 8.58 |

Sidewalk (DEM 0.5 m out): 5.22 at the S end, 5.37 mid-front, 5.56 at the N end. Every door sill is the higher
sidewalk level at its jambs + 0.02, with a dark threshold. No steps.

### Signs (`CRAIG_410_SIGN_DETAIL`)
- `SIGN_1`, navy panel on the Caliban fascia: "CALIBAN BOOK SHOP\n^Used & Rare Books Bought & Sold". Gold serif
  letters, read in pieces through the street tree:
  - 411 pano: "CALI...", then "US.. & RA.. ..OKS" on the second line;
  - 404 pano at fov 15: "BOOK SHOP" and "...BOUGHT & SOLD".
  
  Suggested style for the integrator (`data/signs.json`, shared, not edited here): `serif`, colour ~#c9a85a,
  background `#171c38`.
- `SIGN_2`, black panel: "410 Mario Czonstkowsky, DMD\n^^PRACTICE LIMITED TO ENDODONTICS" (cream serif letters,
  legible from the 411 and 404 panos).
- `SIGN_3`, white panel: "LiveWell DENTISTRY of Oakland" (blue-grey sans letters).

### Other faces
- South: the front pier's 1.2 m return is dark brick (it shows from the SE). The rest is a party wall. Its exposed
  west end (u < 6) is plain painted block, left as the massing face.
- West (rear, car park) and the NW-notch faces: plain painted block (`MAT_PaintedMasonry`) with a flush light
  coping and faint control joints. No openings could be seen; a rear service door is likely but was not invented.
  These faces get **no proud skin and no coping overhang**: a 0.12-0.16 m skin pushed 1-2 more real-roof edge cells
  into the verify's model-only count.
- North: party wall under the neighbour's eave (massing face).

### Roofs (`CRAIG_410_ROOFS`, `CRAIG_410_TRIM_DETAIL`)
- Light metal coping on the parapet ring. It is flush on the party and rear walls and overhangs on the NE-notch faces.
  The coping on the raised box covers its projecting front band.
- Six flush skylight / hatch curbs plus one small hatch, from the top-down imagery. Each is a white-sealed curb
  0.15 m above the membrane with a light grey panel (`MAT_RoofMembraneLight`). Positions:
  - u 5.7-8.4, v 8.0-12.4;
  - u 11.9-14.4, v 9.5-12.6;
  - u 17.4-19.9, v 8.7-13.2;
  - u 6.5-9.3, v 0.9-5.3;
  - u 12.5-15.5, v 1.4-5.6;
  - u 18.2-20.6, v 2.2-6.4;
  - hatch: u 10.0-11.3, v 10.2-11.4.
- White sealant seams on the membrane: E-W at v 13.3 and v 7.0; N-S at u 22.4, 25.3 and 16.6.
- RTU louvres and fan grilles; rain caps on the two vents.

### Entrances (all from the S Craig St sidewalk, at grade, no steps)
| Door | v (u 29.5) | World (x, y) | Sill Z |
|---|---|---|---|
| Caliban red door (main) | 6.20-7.05 | (-283.17, -8.03) | 5.39 |
| Glass door, N end of the Caliban front (probably Karen's Book Row / the rear shop) | 8.80-9.36 | (-283.37, -5.58) | 5.39 |
| Recessed brown wood door, S end of the Caliban front (purpose unknown) | 3.90-4.29 | (-282.97, -10.55) | 5.35 |
| Dentist, aluminium "410" door | 12.30-13.25 | (-283.68, -1.90) | 5.56 |
| Dentist, dark-framed glass door (FOR LEASE / OFFICE SPACE notice behind it) | 11.40-12.25 | (-283.60, -2.85) | 5.53 |

### Landscape hand-off
Nothing below is modelled.
- The cast-iron lamp post in front of the box S pier (about u 30.6, v 3.7).
- The P (pay parking) sign post (about u 30.4, v 5.0).
- The two street trees (about u 31, v 7.5 and v 10.5).
- The blue book carts that stand out on the sidewalk in business hours.
- A black iron gate in the gap between the S pier and the A2 Tacos building (about v -0.5..-1.0 at the front).
- The white neighbour's red exterior stair (north of v 13.75 at the front). It belongs to way/324870286.

### Street-level renders
In `renders/`, EEVEE, eye 1.6 m above `REF_terrain`, matching the panos:
- `fac_front.png`: u 39.9, v 5.6;
- `fac_se.png`: u 40.0, v -4.6;
- `fac_ne.png`: u 39.0, v 15.8;
- `fac_door.png`: near kerb at the red door.

They read like the panos: dark brick piers framing the navy front, the box rising between its piers with the
goosenecks, and the dentist bay's black-over-white sign band.

### Lidar check after the facades
| Metric | Value |
|---|---|
| `roof_residual_median_abs` | 0.057 (unchanged) |
| `roof_residual_p95_abs` | 0.228 (unchanged) |
| `iou_lidar_tolerant` | **0.5617** (massing 0.557) |
| `iou_lidar` | 0.4165 |
| `iou_osm` | 0.9044 |
| `cells_lidar_only_beyond_1m` | 334 (massing 338) |
| `cells_model_only_beyond_1m` | **28** (unchanged) |

All 28 model-only cells are still real roof: raw returns p50 8.61-8.71 (`src/audit.py`, re-run). The waiver text
above still applies, so the export needs `--accept-iou`.

### Uncertainties
- The second line of `SIGN_1` was assembled from fragments seen through the tree. The first line is certain.
- The exact width of the dentist bay's north pier (v 13.30-13.75). The street views put it at about 13.0-13.4, the
  roof returns at 13.75.
- The recessed wood door at v 3.90-4.29 is half hidden by the lamp post.
- The dentist window sill (5.95) is hidden behind the book carts.
- The skylight curb outlines are approximate (top-down imagery with parallax).
- The rear wall was not seen from the ground.
