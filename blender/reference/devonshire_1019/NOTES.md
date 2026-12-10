# 1019 Devonshire Road (`devonshire_1019`, OSM way/544174655): massing notes for the facade pass

CMU-owned house (Blockshopper lists Carnegie Mellon University as owner), built 1935. It stands in the row of CMU
houses on the **E side of Devonshire Rd**, between 1021 (S, way/544174666) and 1011 (N, way/544174667). WQED is
across the road to the W. OSM tags: `building=detached`, `building:levels=2`, `roof:levels=1`. I found no architect
or drawings. It is a **red-brick Georgian Colonial Revival** house. The front is a two-storey side-gabled block facing
Devonshire Rd (W). It has a slate roof with three gable dormers, interior end chimneys at both gables, and a white
flat-roofed entry portico. Behind it is a two-storey rear wing with an E-W gable and a one-and-a-half-storey rear
ell of the same width, lower and dormered. 1020 and 1030 Devonshire (ways 544174662 / 544174653, W side of the road)
are private and not part of this hero.

## Frame

Grid **G** is rotated +0.9 deg CCW from world: `u = x cos + y sin`, `v = -x sin + y cos`, so
`x = u cos - v sin`, `y = u sin + v cos`. +u is east, away from the street, so **the front faces -u**. +v is north,
toward 1011. `src/massing.py` has `G()`. The probes `src/grid.py`, `fit.py`, `walls.py`, `dormers.py` and
`probe2.py` (all plain python on `src/_pts.npy`) and `src/audit.py` (Blender, read-only) all work in G.

Ground (DEM, NAVD88 - 272): 9.2-9.3 along the front walk, 8.8-9.2 on the N driveway side, 9.4-9.6 on the S side,
and 9.6-9.8 behind the ell. The site rises about 0.6 m from front to back. `Z_BASE` = 8.51 (lowest DEM within
1.5 m, minus 0.3).

## Measured volumes (all in `DEVONSHIRE_1019_MASSING`; 20 objects, 288 tris)

Roof planes are least-squares fits to the lidar returns, with median |residual| 0.02-0.04 m. All pitches are
**45 deg**.

| Object | Plan (G) | z | Notes |
|---|---|---|---|
| `M_Main_Walls` | u 159.60..167.25, v 174.30..187.88 | 8.51..15.49 | N gable wall from 94 wall returns (v 187.88, u 159.65-167.32); S wall mirrored from the chimney offset |
| `M_Main_Roof` | fascia u 159.00 / 167.45, rakes v 173.92 / 188.22 | soffit 15.49, fascia 15.69-15.70, ridge 19.96 at u 163.15 | front (W) cornice overhang 0.60 m, back (E) 0.20 m, rakes 0.35 m. The real ridge is rounded 0.1-0.2 m below the plane intersection |
| `M_Wing_Walls` | u 167.25..174.45, v 179.25..186.30 | 8.51..14.90 | two storeys |
| `M_Wing_Roof` | fascia v 178.93 / 186.62, u 164.30..174.50 | fascia 15.10-15.15, ridge 18.94 at v 182.78 | W end buried in the main E slope (the ridge meets it at u 164.1) |
| `M_Ell_Walls` | u 174.45..179.85, v 179.25..186.30 | 8.51..12.44 | one storey plus attic; the same width as the wing, flush side walls |
| `M_Ell_Roof` | fascia v 178.95 / 186.70, u 174.40..180.10 | fascia 12.64-12.72, ridge 16.62 at v 182.80 | E gable faces the back garden |
| `M_Dormer_W_S/M/N` | centres v 177.21 / 181.09 / 184.97, 1.45 wide, face u 159.95 | ridge 18.85 | front dormers. Only N is in the lidar (20 returns); S and M are placed by symmetry (they sit under the front tree). Street View: pedimented gable dormers over the three bays |
| `M_Dormer_E_S/M/N` | centres v 176.88 / 179.95 / 185.25, 1.40 wide, face u 166.30 | ridge 18.80 | back dormers, all measured (15 / 25 / 39 returns). M and N sit over the wing roof |
| `M_Dormer_EllN_W/E` | centres u 175.25 / 178.05, 1.30 wide, face v 185.60 | ridge 15.60 | ell N slope (Google 3D: two dormers) |
| `M_Dormer_EllS` | centre u 177.15, 1.30 wide, face v 179.90 | ridge 15.50 | ell S slope |
| `M_Chimney_N` | u 162.30..164.45, v 186.95..188.20 | top 21.20 | 32 returns, p50 21.05, max 21.33; stands 0.32 m proud of the N gable wall |
| `M_Chimney_S` | u 162.30..164.45, v 173.98..175.23 | top 21.20 | 24 returns, p50 21.06, max 21.34 |
| `M_Chimney_Wing` | u 167.70..168.65, v 182.60..183.80 | top 20.15 | on the wing ridge just E of the main block (13 returns at 20.12-20.14) |
| `M_Portico` | u 158.45..159.60, v 179.85..182.55 | 12.20..12.70 | flat entablature slab only. Columns, pilasters and steps belong to the facade pass |
| `M_RearCanopy` | u 167.25..168.45, v 186.30..188.05 | 12.80..13.05 | flat canopy or porch roof in the NE inside corner (main N-E corner / wing N wall), 5-9 returns per 0.5 m cell at 12.99-13.05 |

**OSM vs measured.** The OSM outline (u 158.96..178.60, v 175.11..188.11) is a rough trace. The main block's S end
really is at v 174.30, 0.8 m further S, because roof returns at ridge height run to v 173.9 and the S chimney is
there. The wing and ell side walls are 0.6 m further S (v 179.25 vs OSM 179.83). There is **no structure** in OSM's
strip v 186.3..188.1 along the wing's N side, apart from the NE corner canopy: returns stop at v 187.3. The ell runs
1.25 m further E (u 179.85 vs 178.60), because on-plane roof returns run to u 180.1.

## Elevations (Google Street View Sep 2023 and Google 3D: reference only)

Materials:
- **Walls:** red/orange-red common-bond brick (`MAT_BrickRed`, 0.42/0.18/0.13) on every face, chimneys included.
  There are **raised brick quoins** at every outside corner of the main block and on both sides of the centre bay.
- **Roof:** grey slate (`MAT_Slate`, 0.33/0.35/0.37) on all planes and dormers. The ridges are rounded or capped.
- **Trim:** white (`MAT_TrimWhite`). This covers the deep boxed cornice with its frieze along the front eave and
  the gable cornice returns, the dormer fronts (pediment plus window surround), the portico, the window frames and
  the door surround. The shutters are black/dark green.

Floors (estimated from Street View, +-0.2 m): ground floor about z 9.65 (one step above the front walk), 2nd floor
about z 12.75, attic about z 15.6 (dormers). The wall top is the soffit, 15.49.

- **W (front, Devonshire Rd), 13.6 m, symmetric, three bays.** The centre bay is on v 181.09 and the outer bays
  sit at about v 177.2 and 185.0, under the outer dormers.
  - Ground floor: two 6-over-6 double-hung windows with black shutters in the outer bays, about 1.0 m wide with
    the sill at about 10.4 and the head at about 12.2. The centre has a **red panelled door** in a white surround
    with lanterns either side, inside the **portico**: two white Tuscan columns plus pilasters on the wall, a plain
    entablature and a flat roof (slab 12.2-12.7), and a brick/stone stoop of one or two steps.
  - 2nd floor: 6-over-6 windows with shutters in the outer bays, about 1.0 x 1.6 m with the sill at about 13.3.
    The centre has a **round-arched window** with a white surround over the portico.
  - Raised brick quoins (pilaster strips) frame the centre bay from grade to the cornice.
  - Roof: three pedimented gable dormers, each with a single 6-over-6 sash, aligned with the bays.
  - The big front-lawn tree stands immediately SW of the facade (crowns to z 30) and hides the S half of the roof
    from above. A small ornamental tree stands at the NW corner by the driveway.
- **S gable (toward 1021).** Brick, with corner quoins. The chimney rises inside the gable through the ridge and
  is flanked by two small quarter-round attic windows. The ground and 2nd floors each have a shuttered window near
  the W corner, and a second window toward the E corner (mostly hidden by tall shrubs, which reach z 13.5-15.5 at
  v 170-172.5). The cornice returns at the eave line.
- **N gable (driveway side).** Same treatment as the S gable: chimney centred, a small attic window or two,
  windows on both floors. The **driveway** runs along the N side to a concrete parking pad NE of the house.
- **E (back) of the main block.** Three gable dormers, two of which sit over the wing roof.
- **Wing (two storeys).** Shuttered windows on both floors of the S face (Google 3D SE oblique: three on the 2nd
  floor). The wing chimney is at its W end on the ridge. On the N face there is the NE-corner canopy (back door,
  `M_RearCanopy`). Sparse returns at z 12.5-12.7 along the N wall at u 170-174, v 186.5-187.0 may be a door hood or
  bay top. They are not modelled.
- **Ell (one and a half storeys).** Eaves at 12.7, dormers (two N, one S), and a brick E gable facing the back
  garden. A ground-level paved patio lies S of the wing and ell (u 168-176, v 174-179), with no returns above 1.5 m.

## Lidar check (`hero.mjs verify`, `src/audit.py`)

- `iou_lidar_tolerant` **0.5785** (it fails the 0.95 gate, so the export needs `--accept-iou`).
  `cells_model_only_beyond_1m` **0**, `cells_lidar_only_beyond_1m` 196.
- **None of the 196 lidar-only cells is inside the OSM outline or the model.** `src/audit.py` classifies them
  against the raw points (`src/_audit.json`). There are 127 multi-return tree crowns, 56 shrub or low-canopy cells
  (2.5-6 m) and 13 crown tops. By zone:
  - 62 cells: the big front-lawn tree W/SW of the facade.
  - 61 cells: the tree line along the E property line. This includes a flat-topped crown at z 15.2-15.5 over
    u 180.5-184, v 186.5-191. I checked it in Google top-down: trees and the driveway pad, no building.
  - 53 cells: the ornamental tree NW of the house by the driveway (z 12-14.3).
  - 20 cells: the tall shrubs off the S gable.
- `roof_residual_median_abs` **0.206** (it passes the 0.3 gate but misses the 0.15 target) and p95 0.353. Only
  **11** cells pass the "flat-ish" filter on these 45 deg roofs, and all of them are next to a ridge. There the 1 m
  max-surface DSM (registered on cell centres; I checked this against the raw points: median 0.03 m) records the
  ridge, while the ray hits the slope 0.5-0.8 m down. The bias is -0.21. The **raw-point roof check** in
  `src/audit.py` compares every return over the model with the model's top at its own xy: 2,022 returns, median
  |r| **0.048 m**, p95 0.27 m, bias +0.02. Across-ridge profiles show the planes within 0.05 m except at the apex,
  where the real ridge is rounded 0.1-0.2 m lower.
- Suggested waiver text for export (after the facade pass the count is **195**; use the updated text in "Facades"
  below): "196 lidar-only cells, none inside OSM or the model (src/audit.py): 127
  multi-return tree crowns, 56 shrub/low-canopy and 13 crown-top cells: the front-lawn tree W/SW (62), the E
  property-line tree row (61, incl. a flat-topped crown NE of the ell checked in Google top-down), the NW driveway
  tree (53), the S-side shrubs (20); raw-point roof check over 2,022 returns: median |r| 0.048 m".

## Sources

- Google Street View, Devonshire Rd, Sep 2023 (front, SW and NW obliques) and Google Maps 3D / top-down: reference
  only.
- Blockshopper property record, 1019 Devonshire Rd (owner Carnegie Mellon University).
- OSM way/544174655 (`building:levels=2`, `roof:levels=1`).

## Uncertainties

- The front S and middle dormers are placed by symmetry, because the front tree hides them from the lidar. The
  front-dormer face position (u 159.95) and width come from the N dormer only.
- The S gable wall (v 174.30) is inferred from the chimney offset, because shrubs hide it. The wing and ell side
  walls are set 0.32 m inside measured eaves.
- ~~The portico width (2.7 m) is from Street View proportions.~~ Resolved in the facade pass: the head-on Street View
  shows the entablature across the whole quoined centre bay (~3.7 m), which matches the 5 returns to v 183.1. The slab
  is now v 179.25..182.95.
- `M_RearCanopy` could be a porch roof on posts or an enclosed vestibule. It is modelled as a slab only.
- Floor levels and window sizes are estimated from Street View, not measured.

## Facades (`src/facades.py`, 2026-12-10)

Re-runnable. It re-execs `massing.py` (no verify / save), rebuilds every non-massing child collection of
`DEVONSHIRE_1019`, box-projects UVs (1 unit = 1 m), runs the lidar check and saves. Brick skins sit `OFF` = 0.10 m
proud of the massing walls, and glass / doors sit at w = 0.03, so the massing stays the shadow / collider source.

**Evidence** (reference only; nothing saved or traced):
- Street View Sep 2023, pano 40.4466785,-79.9438183 (G ~145.0, 184.1), heading 90, fov 90 and 45: the W front head-on.
  Scale is ~59.8 px/m at fov 45 (13.58 m facade = 812 px). Heights are read from the soffit (15.49) down, +-0.1 m.
- Street View Sep 2023, pano 40.4467691,-79.943823 (in front of 1011), heading 125: the NW corner, the N gable and all
  three front dormers.
- Street View Sep 2023, pano 40.4465888,-79.9438131, heading 55: the SW corner. The S gable is hidden by shrubs and the
  front tree.
- Not seen at street level: the back of the main block, the wing, the ell and the rear door. These are **ASSUMED**
  (see below).

**What the front shows, and how it is modelled**
- **Three bays, symmetric.** The outer bays are at v 184.97 / 177.21. Their 6-over-6 sashes are 1.05 m openings:
  ground 10.55-12.30, upper 13.80-15.08. Each has black panelled shutters (0.38 m), a stone sill and a brick soldier
  lintel. Glass-block basement lights sit at grade under the outer ground windows.
- **Raised brick quoins** (alternating 0.58 / 0.36 m blocks, 0.30 m high, 3 cm proud) at both front corners, at both
  edges of the centre bay (v 183.08 / 179.12), and at the gable corners. Dark downspouts sit just outside the centre
  strips (v 183.45 / 178.75).
- **Centre bay.**
  - A red panelled door (1.02 x 2.10 at FF 9.65) in a white surround, with a white panel over it carrying the house
    number: `SIGN_1`, text "1019".
  - Two black carriage lanterns at about 11.3.
  - Over the portico is a round-arched window (1.10 m, sill 12.95, crown 15.00). It has a 6-over-6 lower sash, a fanlight
    with radial muntins, and a white arched architrave with a keystone.
- **Portico.**
  - Two round Tuscan columns (r 0.14) on plinths at the entablature's outer corners, and flat pilasters on the wall
    behind them.
  - A white architrave and a projecting cornice round the massing slab.
  - A concrete stoop at 9.62 with two 0.157 risers down to the walk (9.15).
- **Cornice.** A deep white boxed cornice, which is the massing's fascia plus a bed moulding and a crown. Over the
  quoined centre bay it sweeps up in a shallow **eyebrow arch** (rise 0.35 m, v 179.05-183.15), modelled as a raised
  white fascia and a slate eyebrow running back to the W roof plane.
- **Dormers.** The three front dormers (and the three back ones) have **segmental-arched roofs**, not 45 deg gables. In
  Street View the white face is topped by a shallow arch. This also fits the N dormer's returns better: they are at
  18.51-18.82, while a 45 deg gable's eaves would be at 18.12. Each has a 6-over-6 sash, a white casing and an arched
  head moulding.
- **N gable** (NW oblique), mirrored on the S gable:
  - a shuttered window near the W corner on each floor;
  - two quarter-round attic windows flanking the chimney (sill 16.35, r 0.52);
  - white cornice returns at the eave corners;
  - a white rake board.

**Massing changes made in this pass** (all in `massing.py`, marked "Facade pass"; the top surfaces are unchanged):
- The **gable ends are now brick.** Before, the roof prism ran rake to rake with slate end caps, so the gables read as
  slate. The main and ell roofs are now solid between the gable walls with brick caps, plus thin rake overhang slabs
  (FASCIA_D thick, one convex slab per slope) out to the measured rake edges: `M_Main_Roof_Rake0W/0E/1W/1E` and
  `M_Ell_Roof_Rake1S/1N`. The wing roof's E cap (the wing gable above the ell roof) is brick too.
- **Portico** widened to v 179.25..182.95 (Street View plus the 5 returns to 183.1).
- **Chimney stacks N/S.** Their outer faces are now 2 cm inside the facade skin (v 187.96 / 174.22). The gable-wall
  returns in the chimney zone sit at 187.91-187.94 from z 10 to 18.8, like the rest of the N wall, so there is no
  chimney breast. The old 188.20 face left a brick block hanging under the rake.
- The **main-block dormers** have arched roofs (rise 0.30, same ridge). The ell dormers stay 45 deg gables.

**ASSUMED (not seen; for review)**
- **Gables:** the second gable windows toward the E corner.
- **Back of the main block:** a window pair aligned with the S back dormer.
- **Rear door:** a white half-glazed back door on the main E wall under `M_RearCanopy`, with a concrete step and two
  white knee braces. The canopy is still a slab on braces, not posts.
- **Wing:**
  - S face: three upper windows (Google 3D) and two ground windows plus a half-glazed door to the patio.
  - N face: two upper windows and one ground window.
- **Ell:**
  - S and N faces: two windows each.
  - E gable: a half-glazed door, a window, and an attic window under the ridge.
- Floor levels: FF 9.65 and the 2nd floor at 12.75, from Street View proportions.

**Collections**

| Collection | Contents |
|---|---|
| `_FACADE_W` | `F_W_skin`: the front brick skin with the openings, door surround pilasters, the number panel and window sills. The W dormer detail meshes are in `_TRIM_DETAIL`. |
| `_FACADE_N` / `_FACADE_S` | Gable skins (rectangle plus the triangle under the rake soffit), windows, cornice returns. Wing N / ell N, and wing S / ell S skins. |
| `_FACADE_E` | The main E wall S and N of the wing (rear door), the ell E gable. |
| `_ENTRY` | The stoop and steps, the two columns (12-sided), and the back step. |
| `_ROOFS` | Chimney corbels and concrete caps, the front eyebrow (raised fascia and slate). |
| `_TRIM_DETAIL` (`cm_collide` = 0) | Sashes, muntins, shutters, quoins, lintels, lanterns, downspouts, gutters on the rear eaves / wing / ell, crown mouldings, column plinths / capitals / pilasters, the entablature trim, the canopy fascia and braces, flue tiles, dormer sashes and arched trim, attic quarter-rounds. |
| `_SIGN_DETAIL` | `SIGN_1` "1019" (the house number over the front door). |

**Materials** (8, which meets the pack budget): the shared `MAT_BrickRed`, `MAT_Slate`, `MAT_TrimWhite` and
`MAT_Glass` (0.09/0.11/0.13); `MAT_MullionDark` (black shutters, downspouts, lanterns); `MAT_PaintRed` (the red
front door, the Alumni House value); `MAT_Concrete` (stoop, sills, chimney caps); and `MAT_GlassLight` (glass-block
basement lights).

**Checks**
- `hero.mjs stats`: ok. 8,235 triangles, 60 objects. Shadow 498 / 3000, collider 2,936 / 16000.
- `hero.mjs verify`: as for massing, ok=false on the IoU gate only. Nothing regressed:
  - `iou_lidar_tolerant` 0.5806 (was 0.5785);
  - lidar-only cells 195 (was 196);
  - model-only cells 0;
  - roof median 0.206, p95 0.353 (unchanged: the ridge-cell DSM artefact);
  - model max z 21.35, the flue tiles (chimney returns max 21.33-21.34).
- Waiver text for export: "195 lidar-only cells, none inside OSM or the model (src/audit.py): multi-return tree crowns,
  shrub/low-canopy and crown-top cells of the front-lawn tree W/SW, the E property-line tree row (incl. a flat-topped
  crown NE of the ell checked in Google top-down), the NW driveway tree and the S-side shrubs; raw-point roof check
  over 2,022 returns: median |r| 0.048 m".

**Renders** (`renders/facades/`, EEVEE, eye 1.6 m over the DEM, `--hide-ref`):
- `front_pano_h90.png` and `front_wide_h90.png`, from the head-on pano spot (G ~145, 184). The bays, quoins, arched
  window, portico, lanterns, downspouts and the eyebrow cornice match Street View.
- `nw_pano_h125.png` (the 1011 pano spot): the N gable with the brick triangle, the quarter-round attic windows and the
  three arched dormers. It matches.
- `sw_pano_h55.png` (the 1020/1021 pano spot).
- `se_back.png` and `ne_drive.png`: the ASSUMED back faces.

**Open points for review**
- All the ASSUMED back openings above, and whether `M_RearCanopy` is on posts.
- The eyebrow cornice is approximated with a raised fascia. The real cornice and soffit both curve up.
- No `data/signs.json` style was added for `SIGN_1` (a shared file). If the default style doesn't read as dark
  numerals on white, add one at integration.
