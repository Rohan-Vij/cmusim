# 4631-4633 Filmore St. (OSM way/543159689), slug `filmore_4631_4633`: massing notes

A pair of CMU-owned frame townhouses built in 1999, on the N side of Filmore St, ~60 m W of the
Filmore / S. Neville / Boundary junction. The street falls east. **4631** is the W unit (cream siding).
**4633** is the E unit (pale grey-white siding). The Google Maps label "4633" sits on the E roof. 4633 uses the
same design as 4631, set **1.77 m further back (north)** and **1.03 m lower**. Behind them (N, ~2-4 m off) is the
flat-roofed neighbour way/543159701, a dark membrane roof with three skylights and white coping, roof z 7.0-7.5.
E of 4633 is an open lawn with a concrete path (4639). W of 4631 is a large tree canopy (z 12-14.4) over a side lean-to.

Script: `src/massing.py` (re-runnable, runs the lidar check, saves). Helpers: `src/grid.py` (height grids in G;
`fp` prints the OSM outline in G), `src/edges.py` (roof-edge extents per strip), `src/fits.py` (plane fits),
`src/resid.py` (residual against the two main roofs), `src/lidar_only.py` + `src/classify_cells.py` (IoU audit).

## Frame

`G` is rotated +6.08 deg CCW from world (the OSM edges): `u = x cos + y sin`, `v = -x sin + y cos`,
`x = u cos - v sin`, `y = u sin + v cos`. +u = east along Filmore St, +v = north (away from the street).
The **street front faces -v (south)**. The Filmore St centreline is at v ~58.5, the curb at ~61.8, and the
sidewalk runs to ~63.5. All numbers below are in G unless world (x, y) is given.
Z = NAVD88 - 272. DEM ground: 4631 front -1.2 (W) .. -2.0 (E), rear -0.4 .. -1.1; 4633 front -2.3 .. -2.9,
rear -2.3 .. -3.1. `Z_BASE` is -2.72 for 4631 and -3.41 for 4633.

## What the lidar shows (USGS 3DEP 2024 QL1; 20,498 returns)

| Element | 4631 (W) | 4633 (E) |
|---|---|---|
| Main roof | gable, ridge along u, **S z = -13.384 + 0.3259 v**, **N z = 35.767 - 0.3316 v** (18 deg; 267/314 returns, med abs res 0.022/0.015) | **S z = -14.787 + 0.3232 v**, **N z = 35.031 - 0.3278 v** (267/285, 0.019/0.013) |
| Ridge | v 74.755, **z 10.98** | v 76.525, **z 9.95** |
| Rakes (u) | W -155.95; E = party line **-149.85** | W = party -149.85; E **-144.20** |
| Front eave, entry strip (W part) | v 69.55 (z 9.28), u -155.95..-154.35 | v 71.35 (z 8.27), u -149.85..-148.0 |
| Front eave, bay (E part) | v **69.00** (z 9.10), u -154.35..-149.85 | v **70.70** (z 8.06), u -148.0..-144.2 |
| Rear eave | v 79.85 (z 9.29) | v 81.60 (z 8.28) |
| Front gable over the bay | peak **9.88** at u -151.95, sides 0.5/m, horizontal ridge from v 68.95 into the main slope at v 71.38; spans u -153.5..-150.4 | peak **8.83** at u -146.30, v 70.65..73.07, u -147.83..-144.77 |
| Porch (shed) roof | z = -23.233 + 0.3921 v, front edge v **66.95** (z 3.02) up to the wall (4.18 at v 69.9); u -156.10..-149.85 | z = -23.552 + 0.3727 v, front edge v **68.85** (z 2.11) to 3.17 at v 71.7; u -149.85..-144.20 |
| Rear | roofed balcony: canopy z 8.42 -> 8.03, v 79.55..80.65, u -155.45..-150.45; open returns below at z 5.2-5.9 and 3.0-3.5 (deck floors / rails) | nothing on the roof line; sparse 4-6 m returns at v 82-84 (deck / shrubs, unresolved) |
| W side | lean-to z = 42.041 + 0.2681 u + 0.0309 v (15 deg falling W; 2.65 at the wall, 1.78 at u -159.0), v 74.3..79.0; stepped chimney chase v 75.3..76.8: u -157.0..-156.5 to z 5.4, u -156.5..-155.75 to z 8.3 | (party wall) |

The ridges are off-centre. Each roof runs 5.8 m from the ridge to the bay eave and 5.1 m to the rear eave.
The bay's eave is the same plane carried 0.55-0.65 m further forward, so it sits ~0.2 m lower than the
entry-strip eave. The OSM outline is offset/oversized about 0.6-1 m; the lidar was used throughout.

## Massing objects (`FILMORE_4631_4633_MASSING`, 20 objects, 312 tris)

- `M_W_Entry_Walls` u -155.75..-154.35, front v 69.90, rear 79.55. `M_W_Bay_Walls` u -154.35..-149.85,
  front v 69.35, rear 79.55. Both are pentagon prisms whose tops follow the roof underside (0.22 m below the planes),
  so the side walls are the gable ends. The W unit's E wall above the 4633 roof and in front of 4633 (v 69.35..71.7)
  is exposed.
- `M_E_Entry_Walls` u -149.85..-148.0, front v 71.70. `M_E_Bay_Walls` u -148.0..-144.45, front v 71.05. Rear v 81.30.
- `M_{W,E}_{Entry,Bay}_Roof`: chevron slabs (0.22 m) from the front eave to the rear eave, with rake overhangs.
- `M_{W,E}_FrontGable_Roof` and `M_{W,E}_FrontGable_Wall`: the small gable over each bay. Its wall face is the
  bay face (v 69.35 / 71.05).
- `M_{W,E}_PorchRoof`: 0.15 m shed slabs. `M_{W,E}_Garage`: the street-level garage / basement storey under
  each porch deck, from Z_BASE up to the porch floor (W 0.60, E -0.45; estimated from the 2.4 m post height).
- `M_W_RearCanopy`, `M_W_SideLeanTo_Roof` (slab only), `M_W_Chase_Low`, `M_W_Chase_High`.

Materials (shared names): `MAT_SidingCream` (0.80, 0.76, 0.64) for 4631. `MAT_SidingWhite` (0.80, 0.80, 0.77)
for 4633. `MAT_RoofShingle` (0.30, 0.29, 0.28) for all roofs. `MAT_TrimWhite` (0.86, 0.85, 0.81) for
fascia/rake/soffit. `MAT_Concrete` (0.62, 0.61, 0.58) for the garage storey.

## For the facade pass

From Street View (Filmore St, Nov 2024) and Google 3D obliques:
- **Front (S) elevation, both units:**
  - **Bay (E part):** projects ~0.55 m. It is 3 storeys of siding above the porch roof with **2 windows per floor**
    (tall 1-over-1 double-hung, white trim). Under the small gable there is an attic window (4631: centred
    single window). There are corner boards.
  - **Entry strip (W part, ~1.4 m (4631) / ~1.85 m (4633)):** front door at porch level (4631: dark red/brown
    door with a sidelight and a house-number plaque above). Above it is one narrow window per floor.
  - **Porch:** full width. Shed roof on slim white square posts (~4 posts), white rail. The 4631 porch is a
    deck over the garage, with a bank of 3 windows behind it.
  - **Street level:** concrete / stucco garage storey with a white panel garage door, centred-right under each
    porch. 4631's concrete stairs rise on the W side (u ~-155.5) from the sidewalk to the porch, between low
    concrete planter walls. 4633's stairs and stepped planter walls sit in front of its porch (v ~67-69).
- **Floor levels (estimated):** 4631: garage ~-1.5, L1 (porch) 0.6, L2 ~3.4, L3 ~6.2, wall top 9.0 (bay eave 9.10).
  4633: subtract 1.03.
- **Sides:** 4631 W wall: plain siding, few windows, with the lean-to and chimney chase at v 74.3..79.0.
  4633 E wall: plain pale siding with 2-3 small windows near the front (Google 3D, heading 315).
- **Rear (N):** windows on every floor. 4631 has a roofed rear balcony (canopy listed above, floor ~5.3?) and a
  lower deck (~3.2). 4633's rear deck / fence area is unresolved.
- **Roof:** grey asphalt shingle, with 1-2 skylights per unit on the front slope (top-down) and plumbing vents.
  There are no chimneys above the roof.

## Lidar check (`hero/verify.json`)

roof_residual median 0.148 m, p95 0.186 m, bias -0.148. The bias is the 1 m max-surface DSM on an 18 deg slope:
cell max ~0.16 above the cell-centre plane. The planes are fitted to raw returns at 0.013-0.022 m.
cells_model_only_beyond_1m = 0. **iou_lidar_tolerant 0.5545 misses the gate**: 184 lidar-only cells, all outside
the outline. `src/classify_cells.py` sorts them:

| Class | Cells | What they are |
|---|---|---|
| neighbour | 55 | way/543159701 and the flat 7-7.5 roof N of the pair |
| tree | 113 | multi-return crowns: the big tree W of 4631 and the front-yard tree, crowns above 11 m |
| dsm_only | 8 | 0-1 raw returns; DSM edge smear |
| yard_veg | 5 | front-yard shrubs / small maples, Street View |
| other | 3 | rear yard behind the pair at v 82.6-87.7: deck, fence or shrubs, spread ~1 m |

Tree + neighbour masked tolerant IoU **0.987**. The export pass needs `--accept-iou` with this breakdown.

## Uncertainties

- Is the W lean-to enclosed (shed) or an open cover? Trees hide it in Google 3D. It is modelled as a roof slab only.
- The rear balcony and deck levels of 4631, and what sits behind 4633 at v 82-84.
- Garage / porch floor levels are estimated, not measured.
- Window counts on the sides and rear are not verified (trees).
- Sources: USGS 3DEP 2024 lidar, OSM way/543159689, Google Street View (Nov 2024) and Google Maps 3D. The Google
  imagery is reference only.

## Facades

Script: `src/facades.py` (re-runnable). It re-execs `massing.py` without verifying or saving, rebuilds every child
collection except `_MASSING`, adds box UVs (1 unit = 1 m), runs the lidar check and saves. Walls with openings get a
lap-siding skin 0.06 m proud of the massing face. The openings are recessed to the glass at 0.015, so the massing stays the
shadow / collider source. Collections: `FACADE_S` (street fronts + garage doors), `FACADE_N`, `FACADE_E` (4633 E
wall), `FACADE_W` (4631 W wall), `ENTRY` (porch posts, stairs + cheek walls, rear decks, lean-to posts, garage
aprons), `ROOFS` (skylights), `TRIM_DETAIL` (`cm_collide = 0`: casings, sashes, cable rails, corner boards, gutters,
downspouts, awning, vents), `SIGN_DETAIL` (`SIGN_1` "4631", `SIGN_2` "4633" on the door transoms).

**Evidence** (Nov 2024; reference only, nothing saved or traced):
- Street View pano `V3QEyQcFD_hCU5KYyOvvXg` (street centreline at ~u -154.6, heading 355) shows 4631 head-on.
- Street View pano `L_SlLoxBkqjS1G0Tg78qOg` (in front of 4634, heading 345) shows 4633 from the SW.
- Street View pano `CaiFaptIYHx-j4BqcWf-3g` (in front of 4636, heading 315) shows the 4633 E wall.
- Google Maps 3D from the N (heading 185) shows the rear, the vents and the skylights.
- The 4631 W wall is hidden by the big tree from every street position.

**Massing change made in this pass: full-width front gables.** Both head-on views show each front gable running from
bay corner to bay corner, with siding up to the peak, rake boards, small eave returns and no attic window. The NOTES
table above had a narrower gable (0.5/m sides). `massing.py` `front_gable()` now takes the rake / wall extents:
- W rakes run u -154.50..-149.85, peak -152.18, slope 0.334.
- E rakes run u -148.15..-144.20, peak -146.18, slope 0.388.
- Peak heights (9.88 / 8.83) and the horizontal ridges are unchanged.

The lidar check is unchanged by this (median 0.148, p95 0.186, model-only cells 0). The narrower lidar sides come
from the sparse first returns at the rake ends: max residual 0.24 at u -153.4 and 0.03 at u -150.6.

Street View suggests the W entry strip may be ~1.8 m wide rather than 1.4 (W_SPLIT_U ~-153.95). The lidar eave edges
are ambiguous between u -154.45 and -154.2, so the measured split was kept.

**Floors.** Porch floors are the massing's. The upper floors are set by the windows: L2 sills clear the porch roof where it
meets the wall, and L3 heads sit ~0.75 m under the front wall top, as in both views.

| | L1 / porch | L2 | L3 | garage floor (DEM at the door) |
|---|---|---|---|---|
| 4631 (W) | 0.60 | 3.50 | 6.30 | -1.79 |
| 4633 (E) | -0.45 | 2.47 | 5.27 | -2.97 |

**Street fronts** (both units, as seen):
- **Entry strip (W part):**
  - Front door at the porch floor: dark red-brown frame, full-height storm glass. It has a glass transom lettered with
    the house number (the SIGN panels).
  - Above the door, one 1-over-1 window per upper floor.
  - A white downspout on the entry / bay corner.
- **Bay (E part):**
  - Three windows behind the porch deck (on 4631, under a tan fabric awning: `MAT_AwningTan`).
  - Two 1-over-1 windows per upper floor.
  - The full-width front gable.
- **All windows:** clay-brown vinyl sashes (`MAT_SashBrown`) with meeting rails, flat white casings and sills, and white
  corner boards.
- **Porch:** a shed roof on three white square posts (W corner, the entry / deck divide, E end), with a white fascia
  over the garage front.
- **Deck rail:** rust-brown metal with six horizontal cables, over the bay part and the deck's open end.
- **Garage:**
  - 4631: a beige 4-section door with a row of 4 lights, u -153.70..-151.30.
  - 4633: a 4-section door in a well, u -147.35..-144.75.
  - Each has a concrete apron sloping to the sidewalk.
- **Stairs:** straight concrete stairs in front of the entry strip, with concrete cheek / planter walls and brown
  handrails.
  - 4631: 11 risers of 0.178, v 64.35..67.15, rails both sides.
  - 4633: 9 risers of 0.183, v 66.81..69.05, rail on the W.

**Sides and rear:**
- **4633 E wall** (SE view):
  - A window column at v 72.65: L1, L2 and L3.
  - One near the rear at v 79.40: L2 and L3.
  - A concrete base below L1 - 0.25 (the garage level; the yard is at ~-3.0).
- **4633 rear:** two windows per floor at u -148.70 / -145.70 (Google 3D), and a concrete base below L1. ASSUMED: no
  rear door.
- **4631 rear:**
  - Two L1 windows.
  - Two decks under the lidar canopy, at **2.55 and 5.25**, from the open returns at 3.0-3.5 and 5.2-5.9. They have
    brown composite boards, cable rails and two white posts up to the canopy.
  - Each deck is reached by a sliding glass door with a window beside it.
  - Google 3D shows a dark band of openings under the canopy.
  - ASSUMED: the deck levels, the door types, and no stair to the yard (the neighbour stands 2-4 m behind).
- **4631 W wall:** ASSUMED, hidden by the tree. One window per floor at v 72.10, ahead of the lean-to / chase, and a
  small L3 window over the lean-to. Concrete base below ground + 0.25.
- **Lean-to:** ASSUMED an open cover, on two slim white posts at its outer corners.

**Roofs:**
- White K-gutters on the entry-strip eaves, the rear eaves and the porch-roof fronts.
- One curb-mounted skylight per unit on the front slope over the entry strip (Google top-down).
- Two plumbing vents per unit on the rear slopes.

**Materials (8):** `MAT_SidingCream`, `MAT_SidingWhite`, `MAT_RoofShingle`, `MAT_TrimWhite`, `MAT_Concrete`,
`MAT_Glass` (shared dark residential value), and the new `MAT_SashBrown` and `MAT_AwningTan`.

**Check renders** (`renders/facades_*.png`, WORKBENCH, eye 1.6 m above the DEM, taken under the lock):
- `sv1_4631`, `sv2_4633` and `sv3_se` sit at the three pano positions, with the pano headings.
- `rear_ne` is an elevated rear oblique; `top` is top-down.
- Window counts, door / transom positions, posts, cable rails, garage doors, stairs and gable shapes match the views.

**Stats / verify:**
- 5,254 triangles, 46 objects, 8 materials, signs ok.
- `SHADOW` 310 triangles; `COLLIDER` 3,815.
- Verify: iou_lidar_tolerant **0.5617** (massing 0.5545: the stairs and decks fill 3 lidar-only cells), roof median
  0.148, p95 0.186, bias -0.147, model-only cells 0, model max z 10.98 vs DSM 10.97.
- The IoU gate still needs the `--accept-iou` waiver at export (tree + neighbour breakdown above).

**For the review:**
- The awning is modest compared with Street View, where it hangs lower and bulges.
- The 4631 rear deck levels are the main guess.
- The W lean-to's enclosure is unknown.
- `MAT_SashBrown` is new; no existing hero had a clay-brown vinyl sash.

## Export pass (after review)

The review's fixes are listed in REVIEW.md, "Fixes after review". Changes to the numbers above:
- **4631 split:** `W_SPLIT_U` is -154.00. The entry strip is 1.75 m, and the bay (4.15 m) and front gable (rakes
  -154.15..-149.85, peak -152.0) are centred on the lidar peak.
- **4631 rear:** the two decks at 2.55 / 5.25 are replaced.
  - A deck at **L2 3.50** (under-canopy returns: median 3.42, p90 3.54) under a shingled **pent roof** falling from
    6.00 at the wall to 5.26 at v 80.70. That roof is the sloped 0.70 per m plane of 44 returns at 5.3-5.9.
  - L3 windows under the canopy. The L2 slider opens level onto the deck.
- **Behind the 4631 canopy:** the z 4-5.5 layer at v 80.7..83.5 is rear-yard vegetation, not a deck. It is
  non-planar, has a low gap at u -154..-153, and continues W of the building line and behind 4633 (`src/facades.py`
  note).
