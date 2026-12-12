# Courtyard Pittsburgh University Center (`courtyard_marriott_oakland`, OSM way/543156474)

Massing pass notes for the facade pass. Not a CMU building (`cmu:false`). 100 Lytton Ave, between Lytton Ave (SW),
Tennyson Ave (NE) and Bigelow Blvd (NW), with Pitt's Alumni Hall to the SE.

## What the OSM outline covers

The one OSM way covers three things. There are no `building:part` ways; the "4 parts" are the procedural pipeline's
lidar levels (`#auto0..5`).

1. **The hotel slab**: 9 storeys, long axis NW-SE, light beige precast, dark grey gable roof.
2. **Two podium decks**, one on each long side: 2 storeys with flat dark roofs at 17.30.
3. **The NW wing**, labelled "UPMC University Center Medical Building" on Google Maps: 4 storeys, tan walls, a
   flat 27.50 roof ring with a dark gable in the middle. It joins the slab through a low link.

## History and sources

- Opened in 1988 (Travel Weekly / Successful Meetings list "Year Built: 1988"). It was the Holiday Inn University
  Center, then the Wyndham University Center, and has been a Courtyard by Marriott since the 2024 renovation.
- OSM says 251 rooms, `building:levels=4`, which is wrong (counted from the uphill side). Listings give 8, 9 or 10
  floors.
- Architect: not found.
- Sources for the manifest:
  - https://www.marriott.com/en-us/hotels/pityu-courtyard-pittsburgh-university-center/overview/
  - https://www.travelweekly.com/Hotels/Pittsburgh/Courtyard-Pittsburgh-University-Center-p59624578
- Google Maps 3D obliques (8 headings plus top-down, 2026-12-12) were used as reference only: nothing was saved or
  traced.

## Frame

All numbers are in grid G:

- Origin O = (-776, 132) world, rotated +43.43 deg (CCW) from world.
- `x = -776 + u*cos - v*sin`, `y = 132 + u*sin + v*cos` (cos 0.72617, sin 0.68753).
- u runs SW (Lytton Ave) to NE (Tennyson Ave parking). v runs SE (Alumni Hall end) to NW (medical wing).
- Every OSM edge is within 0.05 deg of this grid.
- `src/massing.py` defines `G(u, v)` and holds every measured line with its lidar evidence. Reuse its constants
  in `facades.py`.

## Ground

Real grade falls from NW to SE (the export DEM is interpolated flat at ~11.2 under the buildings):

| Where | Grade |
|---|---|
| Upper grade north of the retaining wall, at the wing's south face | 14.06 |
| Drive between the slab's NW face and the wing (cars at 13.1) | ~11.4 |
| Lytton Ave side, mid-slab | ~11.2 |
| SE end of the slab and the NE deck | 8.4-9.0 |

Volume bases are `ground_min - 1 m`.

## Massing objects (collection `COURTYARD_MARRIOTT_OAKLAND_MASSING`, 40 objects, 556 tris)

### Hotel slab

| Object | Extent (grid G) | Z |
|---|---|---|
| `T_Slab` | Plan is a long bar. Middle: u -16.50..2.35, v -49.6..2.5. End pavilions (0.35-0.4 m proud on both long sides): u -16.85..2.75 for v -58.25..-49.6 and for v 2.5..10.95 | flat deck at 38.45 |
| `T_ParapetSE_*`, `T_ParapetNW_*` | 0.3 m rim round the end pavilions' outer sides | 38.80 |
| `T_Gable` (+ `T_GableRim`, `T_GableWellSW/NE`) | v -49.6..2.5; ridge along v at u -7.075 | ridge 42.30, slope 0.38 (21 deg), eaves ~38.73 on the wall lines |
| SE plant well (no object; the gaps between `T_GableWellSW/NE`) | u -10.1..-4.0, v -49.0..-42.0, split by `T_WellWall` (u -8..-6) | floor 38.4, wall 40.6 |
| `T_Penthouse` | u -17.0..-6.05, v -27.0..-19.7, on the SW slope, flush with the SW wall | 44.10 |
| `T_UnitSE` / `T_UnitSE_Fan` | u -9.5..-5.5, v -57.9..-53.4 (fan part u -9.2..-6.0, v -55.0..-53.4) | 39.8 / 41.1 |
| `T_UnitNW` / `T_UnitNW_Fan` | u -9.5..-5.5, v 4.7..9.25 (fan part u -9.2..-6.0, v 4.7..7.0) | 39.8 / 41.1 |
| `T_BayNE_N` | NE face, u 2.35..3.80 (1.45 m proud), v -12.0..-0.2 | flat top 33.40 |
| `T_BayNE_S` | NE face, u ..3.95, v -58.25..-49.1, at the SE corner | flat top 33.40 |

The gable ends at v -49.6 and v 2.5 are vertical faces above the end decks.

The NE bays: lidar sees only their tops. Whether they run down to grade or start on the podium is unconfirmed, so
both are modelled from grade. The facade pass should check Street View (Tennyson Ave side).

### Podiums

| Object | Extent (grid G) | Z |
|---|---|---|
| `P_DeckNE` | u 2.35..16.65, v -57.75..-7.1; its NW end steps out to v -3.3 for u > 6.8 | flat 17.30 |
| `P_DeckSW` | u -29.05..-19.30, v -49.35..-9.80 | flat 17.30 |
| `P_Unit*` | rooftop units on the decks | 18.5-18.8 |
| `P_Canopy` | u -34.2..-29.05, v -35.0..-11.2 (outside the OSM line) | sloped top 15.55 (outer) to 16.89 (deck edge); 0.6 m thick |

- `P_DeckNE` stops at v -3.3 on the lidar, about 4 m NW of the OSM line.
- `P_DeckSW` is **not joined to the slab**. A 2.5 m slot open to the ground (u -19.3..-16.85) runs between them,
  probably a service drive or light well. Keep it open.
- `P_Canopy` is the porte-cochere roof on the Lytton Ave side. It has no posts in the massing; the facade pass
  should add posts and soffit from imagery.

### Link

| Object | Extent (grid G) | Z |
|---|---|---|
| `L_Link` | u -13.3..1.8, v 10.95..18.25 | 19.90 |
| `L_Court` | u -14.3..-0.3, v 18.25..25.4 (fills the wing's court notch) | 20.40 |
| `L_Unit` | small rooftop unit | 21.35 |

### NW wing (UPMC University Center Medical Building)

| Object | Extent (grid G) | Z |
|---|---|---|
| `W_Wing` | u -29.15..29.35, v 18.25..45.90, minus the court notch u -14.3..-0.3, v 18.25..25.4 | flat roof ring 27.50 |
| `W_Gable_*` | from u -20.47 to 20.47; ridge along u at v 32.05 | ridge 32.38, slope 0.371; eaves at v 21.12 / 42.90, z 28.32 |
| `W_Gable_Court` | the gable stops at v 30.0 over the court (u -15.5..-0.3) | |
| `W_PlantRoom` | u -8.0..0.5, v 25.8..31.5 (flat block running into the ridge) | 32.30 |
| `W_Strip` | flat strip cut into the W slope, u -18.45..-15.5, v 26.1..35.3 | 30.65 |
| `W_UnitW` / `W_UnitE` | plant enclosures on the flat ring at both gable ends. Lidar shows a hollow centre (screen walls); the massing is solid | 29.80 |
| `W_RetainingWall` | u -33.2..33.4, v 13.4..14.8 | top 15.30 |

- The wing's south face is at v 18.25, 4 m north of the OSM line (v 14.33). The 0.8 m kneewall between the 27.5
  ring and the 28.32 gable eaves is part of the gable objects.
- `W_RetainingWall`: OSM draws the building's south line on it. Grade is ~11.4 on the drive side and 14.06 behind
  it. It sits in the hero because lidar sees it and OSM includes it. **The landscape pass must not add a second
  wall here.** If the facade pass prefers, it can become a parapeted wall with a rail on top.

## Elevations and materials (from the Google 3D obliques; confirm with Street View)

- **Hotel slab** (`MAT_Concrete`, light beige precast):
  - Long faces (SW to Lytton Ave, NE to the Tennyson Ave lot): regular vertical columns of paired guest-room
    windows, about 8 rows above a 2-storey base.
  - A darker recessed vertical strip near the middle of the SW face: stair/elevator core under the penthouse at
    v -27..-20. Check whether it is glazing or dark panel.
  - End pavilions read as lighter, slightly projecting towers.
  - SE end face: narrow, with window columns.
  - Roof: dark standing-seam gable (`MAT_MetalRoof`), flat end decks with plant.
- **Storeys**: the deck is at 38.45. The real grade at the SW face is about 11.2, so about 27 m of building, which
  is lobby/podium plus 8 guest floors at roughly 2.9-3.0 m. Count the window rows from imagery before fixing a
  module. Guest-room windows are most likely about 3.6-4.0 m on centre along v (two windows per room bay).
- **Podiums**: 2 storeys of beige precast, dark flat roofs, with garage / service openings at grade. Reviews
  mention an on-site paid garage; the decks are the likely garage or function-room levels.
- **Main entrance**: on Lytton Ave under `P_Canopy` (porte-cochere), around v -23 on the SW side. Confirm with
  Street View; the hotel's address is 100 Lytton Ave.
- **NW wing** (`MAT_BuffBrick`, tan): 4 storeys over ~13.4 m (14.06 to 27.5), about 3.3 m per floor. Bands of
  punched windows. Dark gable roof (`MAT_MetalRoof`) set inside a flat membrane ring.
- **Signs**: a COURTYARD / Marriott wordmark is probably on the slab top or the porte-cochere. Use `SIGN_<n>` panels
  only if legible in imagery; otherwise give the panel a `(...)` note.

## Lidar fit (`node scripts/hero.mjs verify courtyard_marriott_oakland`)

| Metric | Value | Target / gate |
|---|---|---|
| roof_residual_median_abs | 0.03 m | <= 0.15 m target |
| roof_residual_p95_abs | 0.30 m | <= 1.0 m target |
| cells_model_only_beyond_1m | 0 | 0 |
| iou_lidar_tolerant | 0.9199 | **misses** the 0.95 gate and the 0.97 target |

`src/iou_cells.py` classifies all ~404 remaining lidar-only cells as not building:

- Street trees: the row along the wing's W side (u -36..-29.3, z 17-25 with a 5-7 m spread across cells).
- Trees N of the wing (v > 46) and E of the wing (u > 29.5).
- Trees on the Lytton Ave and Tennyson Ave sides.
- Two small objects at grade, about 3-4 m tall: around (u 19, v -56.5) and (u -30, v -50).

The export pass should use `--accept-iou "street trees within 6 m of the outline on all four sides (src/iou_cells.py:
~280 tree cells plus tree crowns with flat per-cell returns); no building cells missed"`, unless the review finds a
real gap.

## Uncertainties

- Whether the NE bays (33.4 tops) reach grade.
- What the 2.5 m slot between `P_DeckSW` and the slab is.
- What is under the porte-cochere.
- The NW wing's name and use: Google's label; it is inside this OSM way.
- The colour of the NW wing's walls (tan brick vs precast).
- The `W_Strip` (30.65) recess in the wing's W slope: a roof deck or skylight?
- The 0.35-0.4 m projection of the end pavilions is from roof edges only; there are few wall returns on the SW face.

## Scripts

| Script | Purpose |
|---|---|
| `src/massing.py` | builds the massing, runs the inline verify, saves |
| `src/lidar_probe.py` | raster / box / hist / prof, using env TH=43.43 OX=-776 OY=132 |
| `src/edges.py` | per-slice edge percentiles in grid G |
| `src/dem_prof.py` | DEM / DSM profiles |
| `src/iou_cells.py` | lidar-only cell classifier |

Run the Python helpers from `pipeline/` with `uv run python ../blender/reference/courtyard_marriott_oakland/src/<x>.py`.
`edges.py` runs from `src/`. Renders are in `renders/` (rasterG, towerroof, nwroof, podium, massing_sw, massing_ne).

## Facades (pass 2, 2026-12-12)

Script: `src/facades.py` (re-runnable; keeps `_MASSING`, rebuilds every other child collection, saves). Helpers added:
`src/ll.py` (grid G to lat/lon for Street View, run from `pipeline/` with `PYTHONPATH=.`), `src/dsm_grid.py` (DSM raster
in grid G), `src/views.py` (eye/target pairs for the comparison renders). `src/massing_prefacades.py.bak` is the
massing script before this pass.

### What Street View changed

- **The walls are tan / buff brick, not beige precast.** White precast is used for the window frames, the top-floor
  band, the drive-through beams and columns, sills and copings. `massing.py` now builds every hotel, podium and link
  volume in `MAT_BuffBrick`. `MAT_Concrete` is the standard shared grey (retaining wall, curbs, sidewalks, stoops).
- **The main entrance is a drive-through under the NW end pavilion, not under the Lytton Ave canopy.** Street View
  (Sep 2022 / Nov 2020) shows the pavilion standing on round white columns over two drive lanes. There are
  "11' Clearance" signs on the beam, and the centre column stands on a yellow island. The hotel lobby glass and a
  sidewalk with a bench are on its SE side, and the medical building's glass is on its NW side. The drive runs
  straight through from Lytton Ave to the Tennyson Ave lot. Lidar sees ground right up to the slab at both ends. In
  `massing.py` the pavilion is now `T_SlabNW` with its base at the 15.10 passage ceiling, and `T_Slab` stops at
  v 2.5. The roof is unchanged, so verify is unchanged.
- **The Lytton canopy** is a dark blue-grey metal canopy (`MAT_MetalRoof`) on thin posts over a railed restaurant
  patio and the glazed restaurant front (2022: "Bridges Restaurant & Lounge").
- **The NE podium** is one tall brick storey with seven large segmental-arched windows under white arch heads.
- **The sloped skylight**: lidar shows a glass lean-to on the SW podium's NW end (15.5 at the wall falling to 12.4,
  u -29..-20, v -9.8..-5.9). Three flagpoles stand beside it (lidar 17.4).
- **Signage** is Wyndham-era in all the imagery: "WYNDHAM" letters on the NE podium and a blue "100" pylon at the
  drive. Lidar (2024) does not see the pylon. The hotel became a Courtyard in 2024 and no imagery shows the new
  letters, so no hotel lettering is modelled. The UPMC signs are.

### Elevations

Grid-G v positions of the window columns. A pair column is two 1.8 m windows in a 4.4 m white precast frame with
white spandrels. A single is one 1.6 m punched window. The top floor (36.2-38.85) is a white band with the floor-9
windows cut through it. Floors are lobby 11.3, then 2.9 m guest floors from floor 2 at 15.6 to floor 9 at 35.9.

| Face | Columns |
|---|---|
| SW (Lytton) | pavilion pair 4.75 (circle window, 3.3 m, on the plain NW half at v 8.95, z 18.6); single -2.0; pair -9.0; single -15.5; brick shaft v -27..-20 (0.5 m proud, ground to the penthouse); pairs -31.0, -38.5, -45.6; SE pavilion pair -53.9. Rows start at floor 2, or at floor 3 behind the podium. |
| SW ground storey | lobby storefront v -9.8..2.5 with a white band at 14.9-15.6 |
| NE (Tennyson lot) | pavilion pair 4.75 and a second circle window; bay N (u 3.80) pairs at -3.1 and -9.1 to floor 7, floor 8 on the main face; single -15.5; pairs -21, -32, -43; singles -26.5, -37.5, -47.2; bay S (u 3.95) pair -53.7. Bays get white copings at 33.4. |
| SE end (alley) | pairs at u -12.0 and -1.2 from floor 2; two lobby-level windows; two steel service doors at the alley grade 8.4 with stoops |
| NW end over the link | pairs at u -11.6 and -1.4, floors 4-8 |
| Roofs | standing seams every 2.2 m and a ridge cap on the gable; four vent stacks and a white coping on the penthouse; louvres on the end-deck units; roof hatches on the podium decks |
| SW podium (u -29.05) | brick plinth, restaurant storefront 11.6-14.9 (1.6 m mullions, transom), white band, white coping; double glass doors at v -22 |
| NE podium (u 16.65) | arched windows (3.2 m wide, sill 12.3, spring 14.9, rise 0.7) at v -51.8 to -12.8 every 6.5 m; white band at 16.4-16.7 (the old letter line); white coping |
| NE podium ends | SE (v -57.75): roll-up loading door at u 9 and a steel door at u 13.5. NW (v -3.3): glazed side door at u 11.8 under a flat white canopy, plus two windows. |
| Link (u -13.3 / 1.8) | green-grey glass curtain wall 15.6-19.45 on a white band; white coping at 19.9 |
| Medical wing | 4 floors (14.35, 17.65, 20.95, 24.25). 2.6 m windows at a 4.1 m pitch. S and E faces have continuous white sill and head bands; N (Bigelow) and W (Lytton) faces have punched windows on white sills. The W face also has a door with a glass-block stair window above it (v 31) and a big louvre at the S end (v 19.2-23.8). The court faces have floors 3-4. White coping at 27.5. |

### Entrances

| Entrance | Where (grid G) | Faces | Sill / floor | Model |
|---|---|---|---|---|
| Hotel main lobby | under the NW pavilion, glass wall at v 2.5, doors at u -9.7..-7.3 | NW, onto the drive-through sidewalk | 11.42 (sidewalk 0.17 above the 11.25 drive) | glass wall with 1.55 m mullions, sliding double doors in a dark frame |
| Drive-through (porte-cochere) | u -16.85..2.75, v 2.5..10.95, from Lytton Ave to the Tennyson lot | SW and NE | drive 11.25; clear height 3.3 m (beam soffit 14.55) | 9 white columns on lines v 4.75 / 7.75 / 10.6; fascia beams on both faces; downstand beams; white soffit; SE sidewalk (v 2.5..4.45), centre island (v 7.35..8.15), NW sidewalk (v 10.3..10.95), all with 0.15-0.17 curbs; two clearance signs |
| Medical building (UPMC) | link SW face u -13.3, v 10.95..13.4 | SW, onto the drive by Lytton Ave | 11.40 | glass front with a single glazed door, curved glass canopy (eaves 14.6, 2.6 m deep) on two posts, purple fascia sign |
| Restaurant | SW podium u -29.05, v -22 | SW, onto the patio and Lytton Ave | patio 11.30 | glazed double doors; the patio railing has a gap at v -23.1..-20.9, where the patio edge is about 0.13 above grade |
| Hotel side door (lot) | NE podium NW face v -3.3, u 11.8 | NW, onto the drive exit | grade (~11.9) | glazed double door under a flat canopy |
| Loading / service | NE podium SE face v -57.75 (roll-up door u 9, steel door u 13.5); slab SE end v -58.25 (steel doors u -7 and -3.6); SW podium SE face v -49.35 (steel door u -21.5) | SE, onto the alley beside Alumni Hall | alley grade 8.4-9.4 | doors with 0.15 concrete stoops |
| Medical wing, Lytton side | W face u -29.15, v 31 | SW, onto the Lytton lawn | grade ~14.0 + 0.15 | glazed door, white hood, 1.4 m landing |

All entrance steps are 0.15-0.17 risers. Railings, mullions, rafters and flagpoles are in `_MULLION_DETAIL` or carry
`cm_collide = 0`.

### Landscape hand-off

- **Lytton Ave drive entrance**, from Lytton Ave to the drive-through (u -36..-17, v 2.5..11): asphalt drive, curbs,
  planting islands, flower beds. The blue "100" pylon from 2020-22 is gone in the 2024 lidar; do not add it.
- **Concrete stairs with handrails** from the Lytton sidewalk up to the upper grade (14.06) along the retaining
  wall's W end (about u -35..-30, v 15..19).
- **The retaining wall itself is in the hero** (`W_RetainingWall`, top 15.30, with coping). Add only its ivy and
  hedge planter on top. The upper grade between the wall and the wing (v 14.8..18.25) is a parking strip.
- **Lawn and flower beds** between the Lytton sidewalk and the restaurant patio (u -37..-34.2, v -49..-10), and the
  old monument sign location at about (u -36, v -26).
- **Tennyson Ave lot**: the asphalt parking NE of the podium (u 16.65..40, v -58..0) and its planters at the SE
  corner.
- **Service alley** between the SE end and Alumni Hall (v -62..-58), with the dumpsters.
- **Bigelow Blvd sidewalk and street trees** N of the wing; street trees along Lytton Ave W of the wing.

### Materials

`MAT_BuffBrick`, `MAT_WhitePanel`, `MAT_GlassDark`, `MAT_MullionDark`, `MAT_MetalRoof`, `MAT_RoofMembraneDark`,
`MAT_MetalPanel`, `MAT_Concrete` and `MAT_SkylightGlass` are visual materials and use the shared names.
`MAT_SignPurpleUPMC` and `MAT_SignBlue` are used on sign nodes only.

### Signs

| Node | Text | Where |
|---|---|---|
| `SIGN_1` | 11' Clearance | blue panel on the Lytton beam over the NW lane |
| `SIGN_2` | 13' Clearance | blue panel on the Lytton beam over the SE lane |
| `SIGN_3` | UPMC University Center / Medical Building | purple fascia of the medical canopy |
| `SIGN_4` | UPMC University Center / Medical Building | purple panel on the retaining wall facing the drive (u -27.6) |

The clearance wording is small in the imagery. "11'" is clear; "13'" may belong to the far beam.

### Check

- Renders `renders/fac_*.png` are WORKBENCH views at eye level (1.6 m above `REF_terrain`) from the Street View
  spots: `sw_lytton`, `lytton_nw`, `drive`, `restaurant`, `ne_drive`, `ne_lot` and `wing_n`, plus two aerials.
- Stats: 20,909 triangles, 65 objects, 11 materials (9 visual plus 2 sign-only).
- Verify (`node scripts/hero.mjs verify courtyard_marriott_oakland`) did not regress:

| Metric | Value |
|---|---|
| roof_residual_median_abs | 0.03 |
| roof_residual_p95_abs | 0.31 (was 0.30; seams) |
| iou_lidar_tolerant | 0.9214 (was 0.9199) |
| cells_model_only_beyond_1m | 0 |
| cells_lidar_only_beyond_1m | 407 |

  The IoU gate still needs the tree waiver above.

### Open questions (facades)

- Post-2024 Courtyard lettering and any new entrance canopy: no imagery after the renovation.
- The window column layout comes from three obliques. The counts per face are right to within a column, but the
  NE face rhythm is partly assumed (mirrored from the SW face).
- Whether the NE bays reach grade: they are modelled from grade. Only bay N's NW end, beyond the podium, shows below
  17.3.
- The slot between the SW podium and the slab (ground in lidar, 8.5-11.2) is left open with plain brick walls.
- The link's NE face below 15 m, and what the medical wing's E face really looks like: both are generic.
