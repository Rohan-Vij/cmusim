# winthrop_aux: Winthrop St. outbuilding (OSM way/543159701)

Massing pass, 2026-12-11. The building **still stands**: the 2024 lidar has a clean flat roof with a parapet on it, and
Google's 2026 top-down imagery shows the same flat roof, labelled "4626-4628". It is not a garage. It is a two-storey
red-brick block, flat-roofed with a light metal coping. It sits on the east side of **Spring Way**, behind the
4626-4630 Winthrop St houses (to the north) and the 4631/4633 Filmore St houses (to the SSE).

## Identity / sources

- OSM: way/543159701, tags `building=commercial`, no name or address. 117 m² outline.
- Google Maps labels the roof "4626-4628". Street View on Spring Way (Nov 2020) shows it head-on from the west and NW.
  Street View on Filmore St (Nov 2024) can't see it: the trees block it. Google imagery is reference only.
- I found no published floors, architect or year. It looks like a 1920s-50s brick commercial or garage-workshop
  building with two storeys of height.

## Frame

Grid G is rotated +4.5° CCW from world: `u = x cos + y sin`, `v = -x sin + y cos`. The W, N and E walls are
axis-aligned in G. `src/massing.py` has `G(u, v)` for the world xy. u grows east (away from Spring Way). v grows north
(toward Winthrop St).

## Massing (`WINTHROP_AUX_MASSING`, built by `src/massing.py`, 44 tris)

| Object | What | z |
|---|---|---|
| `M_Main` | quadrilateral prism over PLAN, brick sides, membrane top | -2.02 (buried) .. 7.06 roof |
| `M_Parapet` | closed parapet ring, 0.35 m thick, all four walls | 7.01 .. 7.48 coping top |

PLAN corners (G, then world):

| Corner | G (u, v) | World (x, y) | DEM grade |
|---|---|---|---|
| SW (W wall meets the diagonal) | (-165.40, 73.97) | (-170.69, 60.76) | -0.20 |
| SE (diagonal meets the E wall) | (-153.65, 80.90) | (-159.52, 68.60) | -0.42 |
| NE | (-153.65, 90.00) | (-160.24, 77.67) | +0.59 |
| NW | (-165.40, 90.00) | (-171.95, 76.75) | +0.16 |

- The walls are the outermost parapet returns from `src/edges.py`:
  - W wall at u -165.40.
  - N wall at v 90.00.
  - E wall at u -153.65.
  - The S wall is one long diagonal, `v = 80.90 + 0.59 (u + 153.65)`. It runs 13.6 m from the SW corner to the E wall.
    There is no separate south wall. Google's top-down shows the same chamfered shape.
- Compared with OSM, the W side is 0.75 m short, the E side 0.6 m short, the N side 0.3 m short, and the diagonal sits
  about 0.9 m too far north.
- The roof is flat membrane at 7.06. The inner returns run p5..p95 6.91..7.20, with a slight fall toward the south
  middle (6.8-6.9 near u -160, v 79-80).
- The parapet coping is at 7.48. The W, E and N medians are 7.48, 7.43 and 7.44.
- Grade around the building is -0.4 .. +0.6. It rises toward the N/NE (Winthrop St side), so the walls stand about
  7.1-7.9 m above grade. That matches the ~8 m estimate.

## Lidar check (`hero/verify.json`)

| Metric | Value |
|---|---|
| roof_residual_median_abs | 0.07 m |
| roof_residual_p95_abs | 0.17 m |
| cells_model_only_beyond_1m | 0 |
| iou_lidar_tolerant | 0.629 (IoU gate waived with `--accept-iou`) |

- None of the 117 lidar-only cells belong to this building (`src/iou_probe.py`):
  - 82 are tree crowns or other things: the 10-13.4 m canopy over the S diagonal wall and Spring Way, 4-8 m bushes and
    trees in the E side yard, and 2.6 m decks across Spring Way.
  - 35 are the neighbouring pitched-roof house way/543159689 to the SSE.
- The verify run must keep the waiver: `node scripts/hero.mjs verify winthrop_aux --accept-iou "<reason>"`. Reason used: "117 lidar-only
  cells, none part of this building (src/iou_probe.py): 82 tree crowns ... and 35 cells of the neighbouring pitched-roof
  house way/543159689 to the SSE." Reuse the same wording for export.

## Facades (for the facade pass)

Street View Nov 2020, Spring Way. Treat these as observations. Check the other elevations if newer imagery turns up.

- **All walls: red/brown common brick** (`MAT_Brick`). Running bond. Heavy Virginia-creeper/ivy on the W wall: red in
  autumn, over most of the S half and up the middle.
- **Parapet and coping:** a plain brick parapet capped with a light grey/white metal coping. The top-down view shows it
  as a white rim on all sides, including the diagonal. Give the coping its own thin cap object (`MAT_MetalCoping`,
  ~0.40 m wide, ~0.08 m tall) on the parapet ring top at 7.48.
- **W elevation (Spring Way, u -165.40, 16 m long):** almost blank. There is one small dark window/opening about
  mid-height, roughly 1 m wide, slightly south of centre (v ≈ 81-82, at about 3.5-4.5 m). The ground along the wall is
  weedy gravel with a low timber wheel-stop/fence. Parking bays 1-6 face it across Spring Way.
- **N elevation (v 90.00, toward the Winthrop St backyards, 11.75 m):** at least two tall upper-storey windows near the
  W corner. They are narrow, dark-framed and possibly segmental-arched, at about 4-6.5 m. There is a door or opening
  low down near the W end, mostly hidden by bushes. This is the most likely entrance side, but that is unconfirmed.
- **E elevation (u -153.65, 9.1 m) and S diagonal:** no clear imagery. Trees hide them from Filmore St and the yards
  hide them from Winthrop St. Model them as plain brick with a few small windows matching the N elevation's upper
  windows, and say it is an inference.
- **Floor heights:** two storeys. Take about 3.6 m per storey from grade 0 (first floor ~0.2, second floor ~3.8). The
  N windows fit this.

## Roof elements (facade pass, `WINTHROP_AUX_ROOFS` / detail)

- **TV antenna on a mast:** lidar returns at 10.25-10.38 over u -159.5..-158.15, v 85.55..87.0, with 8.1 below.
  Street View shows a yagi aerial above the W/N part of the roof. Model it as a thin mast from the roof to ~10.3 with a
  ~1.3 m crossbar and elements. Use detail (`cm_collide = 0`), not massing.
- **Three low skylights or curbs:** light rectangles in the Google top-down, about 2.0 x 0.6 m each. They sit along the
  W half: from the NW, roughly at (u -163, v 87), (u -162.5, v 84) and (u -162.5, v 80.5). The lidar does not pick them
  out (< 0.3 m high).
- **Small orange hatch/box:** near the E parapet at about (u -154.5, v 84.5), ~0.6 m square.
- A grey linear object in the top-down near (u -159, v 86) is the antenna boom seen from above.

## Not part of this building (don't model)

- A ~2.5 m flat-topped shed in the E side yard at u -153..-150, v 84-89.5. It is not in this OSM outline.
- Trees over the S diagonal (crowns 10-13.4 m) and bushes along the E wall.
- The 4631/4633 Filmore St houses to the S/SSE, and way/543159689.

## Uncertainties

- Use, owner and date are unknown. The task notes say it is CMU-owned.
- Door positions are unknown.
- The E and diagonal elevations are unseen.
- The base is buried to -2.02 because `ground_min` takes the lowest DEM within 1 m of the outline. Real grade at the
  corners is -0.42..+0.59.

## Facades (facade pass, 2026-12-11, `src/facades.py`)

`src/facades.py` re-runs `massing.py`, rebuilds every other child collection of `WINTHROP_AUX`, adds box UVs (1 unit =
1 m), runs the lidar check and saves. 1745 triangles, 8 materials, 12 objects.

Street View panos used (Nov 2020, reference only, nothing saved or traced):
- `KfkfIl8vx-4IvaHvAIQqOA` (Spring Way, parking bays 2-4), heading 86: the W wall head-on.
- `znEXo5vBpC3VNcgqmGmXLA` (Spring Way, NW), heading 118: the N wall at an angle, plus the W wall.
- `JhEU25UHFlAZkDX9VtKvdg` (Spring Way, SW), heading 40: the W wall from the south. Trees hide the SW corner and the
  diagonal.
- The pano GPS positions are a few metres off. I placed the N wall features by fitting the pano heading and focal length
  on the two wall corners, so they are good to about ±0.5 m.

How it is built:
- Each wall has a brick skin (`MAT_Brick`) 0.10 m proud of its massing face. The skins meet at the offset corners.
- The openings are cut through the skin and revealed back to the glass plane, 0.01 m outside the massing.
- The massing is still the shadow and collider source, and the lidar fit stays as it was.
- Collections: `WINTHROP_AUX_FACADE_N/E/S/W` (skins, lintel, door step), `WINTHROP_AUX_ROOFS` (coping, skylights, hatch)
  and `WINTHROP_AUX_TRIM_DETAIL` (`cm_collide = 0`: sashes, sills, grille, rowlocks, corbels, dentils, ivy, aerial).

| Elevation | What is modelled | Evidence |
|---|---|---|
| N (v 90.00) | Three upper 1-over-1 sash windows with segmental arches: 0.95 m wide, sill 4.10, crown 6.45, rise 0.30, stone sills, brick rowlock arches. They sit at u -157.6, -162.1 and -164.35. The middle one has iron bars over the lower 1.15 m. | SV N view |
| N | Ground floor: an arched window under the E upper window (u -157.6, 1.30..3.05). A 3.5 m former vehicle opening (u -159.85..-163.35) under a light painted steel lintel (3.05..3.30), filled with dark-framed glazing: 4 lights and a transom at 2.30, sill 0.75. A dark two-panel door at u -163.95..-164.85 (0.35..2.60) with a concrete step. | SV N view. The bay and door are partly hidden by bushes, so the sill and step heights are ASSUMED. |
| N | A corbelled brick band (7.12..7.42) and a brick band at 6.98..7.06 over a dentil course (6.80..6.98, 0.11 m every 0.30 m) along the whole wall. Creeper strip at the NW corner. | SV N view |
| W (u -165.40) | Blank brick with one small window (0.65 x 0.70 m, z 3.00..3.70, centre v 81.6), a flat soldier head and a stone sill. Creeper: a large mass over the N half, a stem down to the base S of centre, a vine S of the window and a thin vine further S. | SV W head-on. The window height is from the head-on proportions (the massing note said 3.5-4.5; the head-on view puts it lower). |
| E (u -153.65) | Two upper windows like the N ones, at v 83.6 and 87.4. | ASSUMED: no imagery. |
| S diagonal | Blank brick. | ASSUMED: lot line along the Filmore St yards, never seen. |
| Coping | Light metal cap (`MAT_MetalCoping`) at 7.42..7.50 all round. It runs from 0.02 m inside the parapet to 0.05 m past the skin. | Top-down view and SV |

Roof:
- `R_Skylights`: three low skylight curbs, 2.0 x 0.6 m and 0.28 m high (concrete curb, light top), at (u, v) (-163, 87),
  (-162.5, 84) and (-162.5, 80.5).
- An orange hatch box (`MAT_HatchOrange`), 0.6 m square and 0.37 m high, at (-154.55, 84.5).
- `R_Aerial` (detail): a mast at (-158.8, 86.3) up to 10.30, with a 1.35 m yagi boom along u at 10.25, six elements and
  three guy wires. The lidar has returns at 10.25-10.38.

Materials (8, the pack limit): `MAT_Brick`, `MAT_RoofMembraneDark`, `MAT_MetalCoping`, `MAT_Glass`, `MAT_TrimDark`,
`MAT_Concrete`, `MAT_Ivy` and `MAT_HatchOrange`.
- `MAT_Ivy` is olive green. It was red in the Nov 2020 imagery, so the colour is a choice for most of the year.
- The orange hatch is the only reason for `MAT_HatchOrange`. If a later fix needs a ninth material, recolour the hatch
  with `MAT_TrimDark` or `MAT_Concrete` to make room.

Lidar check after the facades (`hero/verify.json`):

| Metric | Value |
|---|---|
| roof_residual_median_abs | 0.09 m (was 0.07; the coping now sits at 7.50) |
| roof_residual_p95_abs | 0.21 m |
| cells_model_only_beyond_1m | 0 |
| iou_lidar_tolerant | 0.6413 (was 0.6286), IoU gate still waived |
| cells_lidar_only_beyond_1m | 113 (was 117) |

The waiver reason used for verify, which the export pass should reuse:
"113 lidar-only cells, none part of this building (src/iou_probe.py): tree crowns (10-13.4 m canopy over the S diagonal
wall and Spring Way, bushes 4-8 m in the E side yard, 2.6 m decks/sheds across Spring Way) and the neighbouring
pitched-roof house way/543159689 to the SSE (massing pass: 82 + 35 of the then 117). Model-only cells beyond 1 m: 0;
roof residual median 0.09 m."

`hero.mjs stats` passes: 1745 triangles, shadow proxy 44 tris, collider 1108 tris.

Renders in `renders/facades/` (EEVEE):
- `w2.png`, `nw2.png` and `sw.png` are at the three SV pano spots, eye 1.6 m above the terrain.
- `ne.png`, `n_close.png` and `aerial.png` are extra views.

What the renders match:
- The W wall reads as in Street View: blank, the one small window a little S of centre, and the creeper on the N half.
- The N wall has the two arched windows near the NW corner and one further E, the light lintel over the glazed bay, the
  door at the NW corner and the dentil course.

Still open:
- Exact sill and head heights of the N ground floor (behind bushes).
- The real E and diagonal elevations.
- Whether the W window has a lintel or a brick head.
- Downspouts or scuppers, which none of the views show.
