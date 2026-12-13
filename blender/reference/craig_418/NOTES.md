# 418 South Craig Street, Subway (`craig_418`, OSM way/272917029): massing notes

A one-storey, two-bay storefront on the **west side of S Craig St**, in the block just north of Forbes Ave. It is
private retail, **not CMU** (`cmu:false`). OSM tags: `amenity=fast_food`, `brand=Subway`, `addr:housenumber=418`.
**Tenant confirmed on Street View (Sep 2026): Subway** is still open in the north bay (green-and-yellow SUBWAY
letters on the fascia, "Open" sign in the window). The south bay has no sign. Its storefront has green trim, a green
arrow decal and green chairs and tables inside. Google drops the Subway pin on this bay, so it may be Subway's
seating room, but that is not confirmed.

Neighbours (from ref.json, Google 3D and Street View):

- **South:** way/853372508 is the **Chase Bank** building at the Forbes / S Craig corner (420 S Craig). It is a
  three-storey red-brick building with a slate mansard, arched dormers and a red chimney on its north wall, and roof
  h ~12 over 5.43. Its cornice, chimney and rear ell hang over our roof edge from v 0 to v ~1.5 (lidar returns at
  h 8.5-12.5 there). It also has a **one-storey white-panelled front addition** (h ~4, the "420" glass door) that
  stands proud of our front at v < 0. All of that is theirs: never model or hide it.
- **North:** way/324870282 is the **Rose Tea Cafe** bay (door numbered 414) and a vacant papered-up bay, with
  "Renew Carpet Care" at the rear. Its roof continues ours **at the same level with no step** (h 3.8-4.4). A unit
  straddles the party line at u 5-7 and another at u 0.9-2.2, so `M_RTU_1b` and `M_RTU_3` stop at v 10.35.
- **West (rear):** an open yard or service area (no returns > 1.5 m at v 5.5-8, u < -3.5). A big tree stands at the
  SW (u -6..-1, v 0..5, h 7-12) and hangs over the rear roof edge. Beyond it are the St Nicholas parking lot and
  the Forbes-Craig Apartments.
- **East (front):** the S Craig St sidewalk (DEM 4.47 at the S end to 4.78 at the N), a cast-iron lamp post in front
  of the brick pier between Subway and Rose Tea, then parked cars and the Rose Tea streetery deck.

Sources: the lidar (USGS 3DEP 2024 QL1, in ref.json). Google Maps 3D at headings 0, 45, 90, 135, 180, 225, 270, 315
plus top-down. Street View Sep 2026 from the east kerb at 416 S Craig (heading 270), from in front of 420 (headings
300-320) and from 411 (heading 215). I found no architect, date or drawing. It reads as a plain early/mid-20th-century
one-storey commercial infill with later storefronts and siding fascias.

## Frames

- Grid G: origin O = (-294.912, -36.072), the OSM SW corner at the Chase north wall, rotated TH = 1.1 deg (the N and
  S party lines run along it). u = dx cos + dy sin (+u = east, toward S Craig St); v = -dx sin + dy cos (+v = north).
  Heights: h = Z - 5.43.
- **The front is skewed against the grid:** u = 14.05 - 0.067 v (S Craig St runs ~4.9 deg east of north here, like
  the craig_410 grid). The lidar front is 1.1 m (S end) and 0.7 m (N end) east of OSM.
- **Model outline (G):** SW (0, 0), SE (14.05, 0), NE (13.35, 10.4), NW (-4.02, 10.43). The rear is the slanted OSM
  line, which the lidar confirms within ~0.3 m at v 5-8.5.
- **World corners:** SW (-294.91, -36.07), SE (-280.86, -35.80), NE (-281.76, -25.42), NW (-299.13, -25.72).
- Ground: the sidewalk 1 m in front of the face is Z 4.47 / 4.54 / 4.62 / 4.72 / 4.78 at v 0.5 / 2.5 / 5 / 7.5 / 10.
  The rear yard is Z 5.2 at the S end and 6.3-6.4 from v 5 north, so the rear stands ~1.5 m above the sidewalk.
  Model base Z **4.16** (lowest ring cell 4.46 - 0.3).

## Massing (src/massing.py, collection CRAIG_418_MASSING)

| Object | Extent (G) | Heights (Z) | Notes |
|---|---|---|---|
| `M_Main` | outline above | base 4.16, roof plane | walls straight up to the roof. Membrane plane h = 3.824 + 0.0388 u + 0.0047 v (lstsq over 1,519 interior returns, median abs res 0.026 m): Z **9.14** at the rear corner, **9.80** behind the front parapet, so it drains west. No parapet on the rear or the party lines |
| `M_Parapet_S` | front strip 0.6 m deep, v 0..5.2 | top **10.19** (h 4.76) | south-bay fascia (lidar band h p50 4.70 / p90 4.77) |
| `M_Parapet_N` | front strip 0.6 m deep, v 5.2..10.4 | top **10.36** (h 4.93) | north-bay (Subway) fascia (p50 4.88 / p90 4.96) |
| `M_RTU_1` | u -0.25..0.95, v 7.25..10.30 | roof + 1.24 (Z ~10.53) | long unit at the rear along the N party line |
| `M_RTU_1b` | u 0.95..2.20, v 10.00..10.35 | roof + 1.18 | its return along the party line |
| `M_RTU_2` | u 3.15..3.90, v 6.85..8.95 | roof + 1.17 | narrow unit (raw points put the roof at u 2.95-3.08 and 3.91-4.21) |
| `M_RTU_3` | u 4.85..6.75, v 8.30..10.35 | roof + 0.90 | continues north of the party line as the neighbour's |
| `M_RTU_4` | u 9.05..10.00, v 9.50..10.35 | roof + 0.94 | |
| `M_RTU_5` | u 8.20..9.90, v 3.00..6.45 | roof + 1.20 (Z 10.83, the model top) | the biggest unit, inside the white-curbed rectangle seen top-down |
| `M_RTU_6` | u 10.40..11.10, v 3.20..4.10 | roof + 1.10 | small |
| `M_RTU_7` | u 3.20..4.90, v 2.40..4.50 | roof + 0.88 | |
| `M_RTU_8` | u 5.60..7.40, v 3.70..4.95 | roof + 0.82 | |
| `M_RTU_9` | u 7.40..8.15, v 3.05..3.70 | roof + 0.85 | small |

Unit tops are the roof plane at the unit centre plus the offset, and bottoms are buried 0.15 m in the roof.
Triangles: **156** (shadow 156, collider 156). Materials: `MAT_PaintedMasonry` (walls and parapets, a placeholder),
`MAT_RoofMembraneDark`, `MAT_MetalGrey`.

## Elevations (for the facade pass)

The building is **one tall storey**. From the sidewalk (Z 4.5-4.8) to the fascia top (10.2-10.4) is ~5.6 m.

- **East, the S Craig St front (14.0 m wide along the skewed face).** Two equal bays of ~5.2 m between three **red
  brick piers** (~0.5-0.6 m wide, full height up to the fascia top): one at the Chase line (v ~0), one in the middle
  (v ~5.2), one at the Rose Tea line (v ~10.4). From south (left, seen from the street) to north (Street View Sep 2026):
  - **South bay, v 0..5.2.** A **grey horizontal-siding fascia** (~1.8-2 m tall, from Z ~8.4 up to the 10.19 top)
    that **slopes forward like a mansard** over a recessed storefront. The lidar front here is ~0.5 m proud of the
    north bay, and the face is one straight skewed line. Below it is a dark band / soffit, then full-height
    storefront glazing in dark frames with a glass door. The interior shows green walls and chairs, with a green
    arrow decal on the glass. **No sign:** do not invent one. A `SIGN_*` note "(green-trimmed storefront, no sign;
    tenant not confirmed)" is fine if a panel is needed.
  - **North bay, v 5.2..10.4: Subway.** A **flat grey horizontal-siding fascia**, flush with the brick piers, carrying
    the **SUBWAY** logo letters (yellow "SUB", green "WAY", with the arrow tails) centred on it. Use a `SIGN_` panel
    with `text` = `SUBWAY`. Below it is a dark green-glazed transom band, then storefront glazing with menu posters
    and an "Open" sign. The **glass entry door** is in the north half of the bay, at about v 7-8 (world ~(-281.76,
    -28.0)).
  - The lamp post, planters, hanging flower baskets and the Rose Tea deck are street furniture, not the building.
- **South (v 0).** A party wall with the Chase building: nothing of ours shows, except a sliver above the Chase
  one-storey front addition near the street.
- **North (v 10.4).** A party wall with the Rose Tea block, hidden; the roofs run on together.
- **West (rear, the slanted line).** It faces the rear yard and stands only ~2.9-3.0 m above it (yard Z 6.3, roof
  9.14-9.3). Google 3D shows a dark, plain wall (painted block or brick) under the tree, with a low white box or lean-to
  at the yard level (below the 1.5 m lidar cut-off, not modelled). A rear service door is likely but not confirmed.
- **Roof.** A **dark grey membrane** with a **white-sealed curb rectangle** (about u 3..11, v 2..7) around the main
  unit cluster. Grey and white rooftop units as in the table. The roof is the same membrane as the Rose Tea roof
  to the north.

## Verify (hero.py verify, blender/reference/craig_418/hero/verify.json)

- `roof_residual_median_abs` **0.143** (target 0.15), `roof_residual_p95_abs` **0.815** (target 1.0), bias -0.143,
  37 cells compared, `cells_model_only_beyond_1m` **0**.
- `iou_lidar_tolerant` **0.448** (gate 0.95): this needs a waiver at export. `src/audit.py` (output `src/_audit.json`)
  shows that **none of the 328 lidar-only cells is inside the OSM outline**. They all belong to the neighbours inside
  the 6 m ring: 123 to way/324870282 (the Rose Tea block, same roof level, continuous), 74 to way/853372508#auto0
  (Chase), 13 to way/810153981 (Forbes-Craig Apartments), and 118 to no outline (the rear tree, S Craig street trees
  and the Chase overhang). The footprint is only ~150 m², so the ring dominates the union. Suggested waiver text:
  `--accept-iou "lidar-only cells are all outside the outline: the N neighbour way/324870282 continues the roof at the same level, the Chase building way/853372508 and its overhang, the Forbes-Craig Apartments, and the rear / street trees (src/_audit.json); 0 model-only cells"`.
- The residual median is held up by the DSM, not by the roof. Clean membrane cells read the DSM 0.03-0.13 m above
  the point-fit plane (the contractor DSM is smoother and slightly higher than the point max; DSM vs the 1 m
  point-max grid has a median abs difference of 0.22 m here). The large residuals (-0.4..-0.85) sit next to rooftop
  units, where the DSM smears the unit tops into neighbouring cells. Each one was checked against the raw points
  (`src/resid.py` lists them): the cells around them are bare roof.

## Uncertainties

- The south bay's tenant (no sign).
- The exact storefront glass line under the forward-sloping south fascia (recessed ~0.5 m behind the fascia face in
  Street View; the massing runs straight to the fascia face).
- The south edge under the Chase overhang (OSM v = 0 kept).
- The rear wall material and openings (hidden by the tree).

## Scripts

- `src/prof.py`: points to grid G (`src/_pts.npy`), neighbours in G, an ASCII height map.
- `src/massing.py`: builds `CRAIG_418_MASSING`, runs the lidar check, saves.
- `src/resid.py`: lists every roof residual cell in G (read-only).
- `src/audit.py`: assigns the lidar-only cells to neighbours (`src/_audit.json`).

## Facades (src/facades.py)

`src/facades.py` can be re-run. It re-execs `massing.py` (no verify / save), edits the massing (below), rebuilds every
other child collection of `CRAIG_418` (`_FACADE_E`, `_TRIM_DETAIL`, `_SIGN_DETAIL`; roof details are in
`_TRIM_DETAIL`), adds box UVs, runs the lidar check and saves. The pre-pass file is `src/_pre_facades.blend.bak`.

- **Triangles: 772.** Shadow 152, collider 515 (`hero.mjs stats` ok).
- **11 materials**, all shared names: `MAT_Brick`, `MAT_PaintedMasonry`, `MAT_SidingGrey` (same colours as craig_414),
  `MAT_GlassDark`, `MAT_GlassGreenDark` (new: Subway's dark-green transom), `MAT_MullionDark`, `MAT_MetalCoping`,
  `MAT_WhitePanel`, `MAT_Concrete`, `MAT_MetalGrey` and `MAT_RoofMembraneDark`.
- **Signs:** `SIGN_1` "SUBWAY" (a siding-coloured panel on the north fascia, v 6.44..9.46, Z 8.52..9.13) and `SIGN_2`
  "Open" (the small sign on the glass beside the Subway door). The south bay has no sign, so no panel.

### Evidence
All views are Street View, Sep 2026, from the east kerb of S Craig St (reference only, nothing saved):
- **416 S Craig pano**, frontal, heading 272, pitch 8, vfov 80 at 1536x695. I fitted the camera on the two pier pairs
  (x residuals up to 7 px, camera at about W (-270.9, -26.4)). Positions along the front come from unprojecting onto
  the lidar front line; heights are rescaled per bay between the sidewalk and the lidar fascia tops (10.19 / 10.36),
  so they are good to about +/-0.15 m (doors and mullions to about +/-0.2 m along the front).
- **420 S Craig pano**, heading 320: the south fascia is a **vertical** siding face with a soffit and dark lip under it,
  not a mansard. Also visible: the recessed storefront, the door with its pull on the north stile, the white jamb
  panel by the middle pier, and the Chase addition's white pilaster at the south end.
- **411 S Craig pano**, heading 215: the middle pier's north face (storefront recess ~0.38 m, from the ratio of the
  pier's side to front width), the green transom, the stepped Subway / Rose Tea pier.
- The rear could not be seen from any public view (the tree, the yard). It stays the plain dark massing wall.

### Massing edits (made in facades.py; massing.py is unchanged)
- **N party line = craig_414's S wall** (its grid line v' = -0.25, i.e. v = 9.5834 + 0.06291 u in our grid), not the
  OSM line v = 10.4. They agree at the front (v 10.42), but the OSM line runs up to 1.07 m into craig_414's model at the
  rear. The lidar cannot split the two roofs (one membrane), so with both heroes in the sim the OSM line would z-fight
  in a ~9 m^2 wedge and build the shared units twice. New outline (G): SW (0, 0), SE (14.05, 0), NE (13.35, 10.42),
  NW (-3.61, 9.36); world NE (-281.77, -25.39), NW (-298.70, -26.79).
  - `M_RTU_1b` is dropped: it lies wholly past the line and is craig_414's `M_RTU_3`.
  - `M_RTU_1` / `_3` / `_4` are clipped to v 9.55 / 9.85 / 10.12. Their north ends are craig_414's `M_Vent_1`,
    its `M_RTU_2`, and a strip nobody models. Tops follow the same rule as massing.py.
- **`M_Main` front = the storefront planes:** 0.45 m (south bay) and 0.38 m (north bay) behind the fascia face.
- **`M_Parapet_S` / `_N` reach down to the fascia bottoms** (Z 7.84 with the dark lip / 8.28), so they overhang the
  storefronts. Tops, faces and the lidar footprint are unchanged.

### East (S Craig St) as built, south to north (v at the front; s = 1.0022 v along it)
| v | What | Z |
|---|---|---|
| 0.00..0.12 | white return panel against the Chase one-storey addition (theirs). There is no brick pier on our side | base..7.84 |
| 0.12..4.93 | **South bay** (green-trimmed seating room, no sign, tenant not confirmed). Low dark base, narrow pane to 0.58, big pane to 2.82, **single glass door 2.82..3.86** (head 6.80, transom), sidelight to 4.60, white jamb panel 4.60..4.93. Header 7.12..7.26, transom glass 7.26..7.84, dark lip 7.84..8.11, soffit at 7.84 | siding 8.11..10.19 |
| 4.93..5.47 | red brick pier, 0.03 proud of the fascias, coping cap | to 10.36 |
| 5.47..10.10 | **North bay, SUBWAY.** Two panes split at v 7.00, **glass door 8.55..9.34** (head 6.85, transom), sidelight to 10.10. Header 7.12..7.40, dark-green transom glass 7.40..8.28, dark trim 8.28..8.40, soffit at 8.28 | siding 8.40..10.36 |
| 10.10..10.40 | our half of the Subway / Rose Tea red brick pier (craig_414 models v 10.40..10.63; faces line up within 0.01 m) | to 10.36 |

Lap siding: shadow lines every 0.15 m. Light metal copings on both fascias and on the pier caps. The recesses have
concrete floors at sidewalk level + 0.01, sloping with the sidewalk.

### Entrances (S Craig St sidewalk, at grade, no steps)
| Door | v | World (x, y), centre at the door | Sill Z |
|---|---|---|---|
| Subway (main) | 8.55..9.34 | (-282.02, -26.88) | 4.75 |
| South bay (seating room / second Subway door, unconfirmed) | 2.82..3.86 | (-281.60, -32.48) | 4.70 |

Sills are the sidewalk DEM at the doorway (max over the door) + 0.02. The threshold is 0.02-0.05 m above the recess
floor, so it is walkable up to the closed doors. No rear door was seen (the rear is hidden).

### Landscape hand-off (not modelled; street furniture)
- A cast-iron lamp post in front of the Subway / Rose Tea pier, about W (-280.4, -25.5), with a hanging flower basket
  and a "LAND OAK" banner. Another hanging basket hangs off the middle pier.
- The Rose Tea streetery deck (wooden planter fence, tables, planters) at the kerb in front of 414-416, from about
  W (-279.5, -27) north.
- The S Craig sidewalk itself (concrete, Z 4.57-4.78 along our front) and the brick kerb strip.

### Corrections to the massing notes
- **The Subway door is at v 8.55..9.34**, not v 7-8. It sits at the north end of the bay, with a sidelight north of it;
  the "Open" sign is on the glass just south of it.
- **The south fascia is vertical**, not a forward-sloping mansard. The overhang is a soffit over a recessed
  storefront.
- **There is no brick pier at the south end.** The south bay butts against the Chase addition's white pilaster.

### Lidar check (hero/verify.json after this pass)
| Metric | Massing | Facades | Target |
|---|---|---|---|
| `roof_residual_median_abs` | 0.143 | **0.144** | <= 0.15, met |
| `roof_residual_p95_abs` | 0.815 | **0.815** | <= 1.0, met |
| `cells_model_only_beyond_1m` | 0 | **0** | 0, met |
| `iou_lidar_tolerant` | 0.448 | **0.423** | gate 0.95: waiver needed |
| `iou_osm` | 0.932 | 0.864 | |
| `cells_lidar_only_beyond_1m` | 270 | 282 | |

The IoU drop is all from the wedge given to craig_414. `src/audit.py` (now using the facade outline) puts 338
lidar-only cells within 6 m:
- 123 on the Rose Tea block (way/324870282)
- 74 on Chase (way/853372508)
- 13 on the Forbes-Craig Apartments (way/810153981)
- 128 on no outline (trees, the Chase overhang, and the 10-cell wedge inside our OSM outline, which craig_414's model
  covers)

Updated waiver text for the export pass:
`--accept-iou "lidar-only cells are the neighbours and trees: the N neighbour way/324870282 continues the roof at the same level (its hero craig_414 also covers the 10-cell wedge of our OSM outline north of its S wall, which we follow), the Chase building way/853372508 and its overhang, the Forbes-Craig Apartments, and the rear / street trees (src/_audit.json); 0 model-only cells"`.

### Uncertainties (facades)
- The recess depths (0.45 / 0.38) come from oblique proportions, good to about +/-0.1 m.
- The south bay's tenant and use. The model shows it exactly as seen, with no sign.
- The door head heights (6.80 / 6.85) were set to a standard 2.1-2.25 m leaf. The frontal pano reads them about
  0.2 m lower, which is within the fit error.
- **Integration:** if craig_414 is not shipped, the 10-cell wedge north of our N line is uncovered (a ~1 m gap at the
  rear). Then put the N line back to OSM (`front_at_n` / `rear_at_n` use `nline`) and restore `M_RTU_1b`.
