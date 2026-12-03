# Margaret Morrison Apartments 131-134 (OSM way/27591674), slug `mm_house_27591674`

## Identity

- OSM tags: `building=residential`, `residential=university`, `operator=Carnegie Mellon University`. No name, no
  address in OSM.
- Google places the address **5142 Skibo Dr, Apt 131** on this roof. CMU Housing publishes floor plans titled
  **"Margaret Morrison Apartments 131 - 134"**: entry level, 2nd level and 3rd level. Those plans show a square block of
  four apartment doubles side by side, with the **Courtyard** along one face. That matches this building: a square
  ~15.2 x 15.7 m three-storey block whose N face opens on the paved courtyard / plaza (round planter or fountain)
  shared with the Margaret Morrison Apartments row (5148) to the E.
- CMU Housing also lists 131-134 among the **"Maggie Mo First-Year Houses"** (houses 101-105 and 131-134). The page
  says each house "opens onto an outdoor plaza" next to the Neighborhood Commons in Hamerschlag House, which matches the
  site: Hamerschlag House is 4-6 m W / SW.
- **Manifest name:** `Margaret Morrison Apartments 131-134`. No legible sign was found (see the facade notes on the
  white marks on the N face). The runtime draws `SIGN_` text in real font glyphs, so never stroke or box the letters.
  If the wording can't be read, give the panel a `(...)` note.
- No year, architect or wall material is published. The building reads as the same campaign as the Margaret
  Morrison Apartments row (same red-brown brick, flat roofs, light coping).
- Sources for the manifest:
  - https://www.cmu.edu/housing/our-communities/residences/mma.html (Maggie Mo houses 101-105 / 131-134, plaza, commons)
  - https://www.cmu.edu/housing/our-communities/residences/floor-plans/greeks/mma_131-134_entry_level.pdf
  - https://www.cmu.edu/housing/our-communities/residences/floor-plans/greeks/mma_131-134_2nd_level.pdf
  - https://www.cmu.edu/housing/our-communities/residences/floor-plans/greeks/mma_131-134_3rd_level.pdf
  - https://cmu.edu/housing/our-communities/residences/margaret-morrison.html

## Frames

- W (world): X east, Y north, Z = NAVD88 - 272.
- G (grid): rotated +29.0 deg from world, where u = x cos + y sin and v = -x sin + y cos.
  - +u = ENE, toward the Margaret Morrison Apartments row.
  - +v = NNW, toward the courtyard and Margaret Morrison St.
  - All edges below are in G. `src/massing.py` has the `G(u, v)` helper.

## Massing (MM_HOUSE_27591674_MASSING, 4 objects, 68 tris)

| Object | Extent (G) | z | Evidence |
|---|---|---|---|
| `M_Body` | walls u 315.60..330.76, v -620.99..-605.32 (15.16 x 15.67 m) | 23.74 -> 33.41 | wall returns (median; 5-95 % spread): W 315.60 (315.49-315.76, 70), E 330.76 (330.64-330.89, 166), N -605.32 (-605.53..-605.16, 278), S -620.99 (-621.13..-620.82, 48). Roof median 33.41 over 4,872 returns (inner p5-p90 33.36-33.47). Brick sides, brown membrane top |
| `M_Coping` | ring 0.30 wide, outer edge 0.05 outside the walls | 33.36 -> 33.85 | edge returns median 33.53-33.58, p95 33.83-33.87; the 0.25 m bins at the W / E edges peak at 33.80 / 33.83. Light rim in imagery |
| `M_Duct_Bar` | u 318.15..328.10, v -613.40..-612.55 | 33.39 -> 34.12 | returns u 318.15-328.08, z p50 34.07, p90 34.15. Light duct in the top-down |
| `M_Duct_Stem` | u 322.35..323.20, v -614.60..-613.40 | 33.39 -> 34.12 | returns z 34.0-34.24. The T's stem runs S from the bar |

- The OSM outline (u 315.55-330.88, v -619.98..-604.22) sits ~1 m N of the lidar walls. It is not used.
- Base 23.74 = the lowest bare-earth cell within 1.5 m of the walls (24.04, NE) - 0.3.
- Grade (DEM, 1 m outside the walls). The block is set into the slope:
  - **N (courtyard):** 25.2 at the W end, falling to 24.1 at the E end.
  - **S (hill):** 26.6-27.4, rising to 28.6-29.9 within 5 m.
  - **W:** 26.9 at the S end, falling to 25.3 at the N end.
  - **E (4 m gap to the Margaret Morrison Apartments row):** 27.3 at the S end, falling to 24.1 at the N end.
- Floors (estimated). Three floors per the CMU plans:
  - The N face shows ~8.7 m of wall over the courtyard and the S face ~6.4 m over the hill.
  - The plan's stoops climb from the courtyard to the entry level, so entry FF is about 25.6 (~1.0 m over the
    courtyard at ~24.6).
  - Then about 2.7 m floor-to-floor: 2nd ~28.3, 3rd ~31.0, roof 33.41.
  - Check the stoop risers against Street View / imagery in the facade pass.

World corners of the walls:

| Corner | World (x, y) |
|---|---|
| SW | 577.09, -390.12 |
| SE | 590.35, -382.77 |
| NE | 582.75, -369.07 |
| NW | 569.49, -376.42 |
| Centre | 579.92, -379.60 |

## Verify (hero/verify.json)

- Roof residual median abs 0.05 m, p95 0.43 m, bias -0.04, 143 cells. The worst cells (33.7-34.04 against the 33.41
  membrane) are DSM max-surface smear round the duct and the coping.
- `cells_model_only_beyond_1m` = 0.
- `iou_lidar_tolerant` 0.5944, so the IoU gate is waived with `--accept-iou` (the waiver text is in verify.json). This
  is a small block inside a 6 m check ring that is mostly tree crowns and neighbours. The 217 lidar-only cells are
  classified by `src/iou_cells.py`, which reproduces verify's 0.5944 / 217 exactly. None is structure of this block:
  - **168 TREE:** multi-return or DSM > 36 m (median DSM 42.3). The big crowns on the hillside S, SW and SE, and over
    the E gap.
  - **13 NEIGHBOUR:**
    - 5 Hamerschlag House, W / SW.
    - 3 McGill House, NW.
    - 5 the Margaret Morrison Apartments W wall, E.
  - **18 LOW:** smooth, < 4 m over grade. Shrubs and a small tree in the gap E of the E wall (u 332-336,
    v -611..-600, z 26.3-28.9, ragged), and plaza items N.
  - **18 OTHER:**
    - A smooth 29.5-30.3 surface 4-6 m W of the W wall (u 309.8-310.8, v -608.5..-606.8), ~1.7 m N of Hamerschlag
      House's outline corner. Probably a Hamerschlag porch roof or canopy.
    - A layered 29.2 / 31.9 object 6 m N of the NW corner (u 314-317, v -599). It reads as the plaza canopy, a lamp
      or a small crown.
    - Crown fringe in the E gap.
    - 0-3-point DSM-only cells under the S crowns.
- When the massing changes, re-run with the same `--accept-iou` reason: `node scripts/hero.mjs verify mm_house_27591674
  --accept-iou "<reason from verify.json>"`.

## For the facade pass

**Evidence** (reference only; nothing saved or traced):
- Google 3D obliques at headings 0 / 45 / 90 / 135 / 180 / 225 / 270 / 315, plus the top-down (Dec 2026).
  - Camera URLs: `landscape_context.py geo gmaps <x> <y> <h> 55 60`, with the camera put 86 m back from the centre
    (579.4, -378.6) along -heading. Maps treats the URL lat/lon as the camera position, not the target.
  - Hillside crowns hide the S and W faces at most headings.
- There is no Street View inside the courtyard. The nearest pano (Nov 2024) is on Margaret Morrison St at the
  passage / stairs up to the courtyard, and it doesn't see this building.
- The CMU floor plans: entry / 2nd / 3rd level.

**Plan (CMU drawings).** The drawings show the Courtyard at the bottom. That is the N face here, so plan-left = E.
- **Entry level:**
  - Unit 131-132 is a double-width unit on the E half; 133 and 134 are single-width on the W half.
  - Kitchen and dining at the back (S), living rooms at the front (N), stairs in the middle band.
  - **A side door on the E face** near the S end, into the 131-132 kitchen. The E grade there is ~26.5-27, so it
    is roughly at grade.
- **Entry band:** two front stoops along the courtyard face, each with ~6 risers up to a pair of entry doors:
  - one at about 17-34 % of the width from the E corner (u ~325.6-328.2): doors to 131-132;
  - one at about 65-84 % (u ~318.0-320.9): paired doors to 133 and 134.
  - Low walls divide the band, and two small rectangles in it read as planters or benches. It is ~3 m deep in the
    plan.
  - The lidar has a vertical N wall at v -605.32 from 26.1 up to the roof. So the upper floors do not overhang the
    band: it sits outside the massing, in the courtyard, and is facade / landscape detail (stoops, cheek walls,
    rails).
  - Sparse returns at 26.0-27.0 about 2 m out (u ~317 and u 329-330.6, v -603.2..-604.5) may be rail or wall tops at
    the band's ends.
- **2nd and 3rd levels:** four bays across. Each bay is one bedroom (A on the N, B on the S), with a bath and stair
  between.
  - The plans show **two windows per bay on both the N and S faces**, so 8 windows per floor on N and S.
  - The E and W end walls show no windows on the 2nd-level plan, only hatched solid wall.

**Elevations (3D obliques).**
- **Walls:** red-brown brick all round (`MAT_BrickRed`, Margaret Morrison Apartments' value).
- **N (courtyard) face, heading 135-180:**
  - Two upper rows of small windows, about eight per row, many with window A/C units. This matches CMU's "window
    units in bedrooms".
  - The entry level is darker, with the stoops / entry band in front.
  - White marks or lettering sit between the 2nd-floor windows near the E end. They are illegible at this
    resolution. Do not invent wording; if they turn out to be lettering, use a `SIGN_` panel with a `(...)` note
    unless a closer view reads it.
- **E face (heading 225):** mostly blank brick, as in the plan. The obliques suggest a few openings near the N end.
  There is a small tree in the 4 m gap to the Margaret Morrison Apartments row.
- **W face (heading 90):** windows along its N part. It faces Hamerschlag House across a narrow passage, so check the
  plan (no W windows on the 2nd level) against a closer view.
- **S face:** hidden by crowns in every oblique. The plan gives two windows per bay. ASSUMED.
- **Roof:**
  - Brown membrane (`MAT_RoofMembraneBrown`).
  - A light coping rim (`MAT_CastStone`; metal or stone, unknown).
  - A T-shaped light duct run (`MAT_MetalGrey`), modelled.
  - There are no other rooftop units in the lidar.

**Uncertainties**
- Floor levels are estimated (entry FF ~25.6).
- The window count and sizes on the E, W and S faces.
- The marks on the N face.
- The entry band's exact depth and its stoop heights.
- Whether the coping is metal or stone.
- The roof colour comes from the 2026 imagery.

## Scripts (`src/`)

- `massing.py`: re-runnable. It rebuilds the massing collection, runs the lidar check and saves the .blend.
- `an.py [TH]`: writes `_pts.npy` / `_uv.npy` and prints the 0.5 m height map.
- `prof.py`: roof stats, plus u / v profiles across the roof.
- `prof2.py`: wall-return lines, the coping ring and the rooftop items.
- `ground.py`: the DEM ring round the walls, plus the low returns in the N entry band.
- `iou_cells.py [-v]`: the lidar-only cell classifier.

## At integrate (task note)

After `build_buildings.py`:
1. Run `uv run --project pipeline python pipeline/tree_hero_clash.py --hero mm_house_27591674 --fix`.
2. Run `uv run python build_landscape.py` in `pipeline/`.
3. Re-check to 0 unresolved clashes, and commit the tree fix with the hero.

Expect clashes from the crowns that hang over the S and SW walls (36-50 m) and from the small tree in the E gap.

## Facades (`src/facades.py`, 2026-12-03)

Re-runnable. It re-execs `massing.py` (no verify / save), rebuilds every non-massing child collection, box-projects
UVs (1 unit = 1 m), runs the lidar check and saves. Brick skins sit `OFF` = 0.12 m proud of the massing walls, with
the glass at w = 0.012, so the openings are recessed and the massing stays the shadow / collider source.

**Evidence** (reference only; nothing saved or traced):
- Google 3D obliques, Dec 2026, from headings 160, 200 and 100. The camera was 86 m back, tilt 62, then zoomed in
  inside one render-lock burst.
  - **N face (160 / 200):** two upper rows of eight small, dark, recessed windows. Nearly every one has a white A/C
    unit in its lower part. The entry level sits behind the stoops and a tree.
  - **E face (200):** blank brick down to the gap.
  - **W face (100):** blank and dark, facing Hamerschlag House. The massing notes' "windows along the W face's N
    part" were the N face seen obliquely, so this agrees with the plan.
  - **S face:** hidden by crowns in every view.
- **Correction to the massing notes: the white marks are three Greek letters.** They are on the N face just under the
  2nd-floor windows, over the **W** stoop (u ~319.3-321.7), not near the E end. All three views agree; in the 160
  view the E end is on the left. They read roughly "K ? A" but are not legible, so `SIGN_1` is a thin brick-coloured
  panel there with a `(...)` note and no drawn text.
- There is no Street View in the courtyard, so the renders are checked against the obliques and the CMU plans.

**Levels:**
- Entry FF 25.60. The E side door sits at grade where the E grade crosses 25.5-25.6 (v ~ -618).
- Window rows (sill / head):
  - Entry (N only): 26.55 / 28.10.
  - 2nd: 28.85 / 30.15.
  - 3rd: 31.55 / 32.85.
- Doors are 2.05 m with a 0.45 m glass transom, so their heads are at 28.10.

**Layout** (grid u). The four bays of 3.79 m have centres 317.50 / 321.29 / 325.08 / 328.87.
- **N and S upper rows:** two 1.00 m windows per bay at the bay centre +/- 0.95, so 8 per row. Each has a dark
  frame with a meeting rail, a cast-stone sill and a brick soldier lintel (1.5 cm proud). White A/C units sit in all
  but 3 (N) / 2 (S) windows.
- **N entry level:**
  - One 1.50 m mullioned living-room window per bay beside the doors, at u 316.80 / 322.00 / 324.40 / 329.40.
  - Two stoops, each with a pair of white panel doors:
    - W stoop, u 318.00-320.90: doors at 318.85 / 320.05 (to 133 and 134). 5 risers of 0.168; the flight runs to
      v -603.0.
    - E stoop, u 325.60-328.20: doors at 326.30 / 327.50 (to 131-132). 8 risers of 0.174; the flight runs to
      v -602.16. The plan band is ~3 m.
  - Each stoop has a 1.2 m concrete landing at FF - 0.02 and sloped brick cheek walls (0.40 over the nosings) with
    cast-stone caps. Dark pipe handrails run 0.86 m over the nosings. Each stoop has one wall lantern.
  - Two low brick planters with cast-stone caps (the plan's "two small rectangles"): u 315.75-317.75 and
    321.40-325.00, 1.6 m deep.
- **S face:** no entry-level windows, because the hill is 1.0-1.8 m over the entry floor. The upper rows are ASSUMED
  from the plans.
- **E face:**
  - The plan's side door (white, no transom) at v -617.80, with a lantern.
  - A concrete pad at FF - 0.02 and one riser to the grade (25.39).
  - Otherwise blank.
- **W face:** blank.
- **Roof:**
  - `F_Roof_cap`: a cast-stone coping cap 0.20 outside the walls (covering the skins), inset 0.30, 33.30-33.87, just
    over the massing coping (33.85).
  - A dark drip edge.
  - Three small MetalGrey boxes on the duct bar, as in the obliques.
  - Six dark sleepers under the duct.

**Collections:**

| Collection | Contents | Collides |
|---|---|---|
| `_FACADE_N` / `_S` / `_E` / `_W` (`F_<side>_skin`) | brick skins, reveals, glass, door leaves, sills, thresholds | yes |
| `_ENTRY` (`F_Entry`) | stoop landings, steps, cheek walls, planters, the E pad | yes |
| `_ROOFS` (`F_Roof_cap`) | coping cap | yes |
| `_TRIM_DETAIL` (`cm_collide` = 0) | frames, lintels, A/C units, door panels, handles, lanterns, handrails, drip edge, duct boxes and sleepers, `SIGN_1` | no |

**Materials (8):**
- From massing: `MAT_BrickRed`, `MAT_RoofMembraneBrown`, `MAT_CastStone` and `MAT_MetalGrey`.
- Shared with the Margaret Morrison Apartments row (same values): `MAT_GlassDark`, `MAT_MullionDark` (frames, rails,
  lanterns), `MAT_WhiteMetal` (doors, A/C units) and `MAT_Concrete`.

**Checks:**
- `hero.mjs stats`: ok. 3,508 triangles, 16 objects, 8 materials. Shadow proxy 68, collider 2,160. Signs ok.
- `hero.mjs verify --accept-iou` (reason updated for 211 cells): ok, no regression.
  - `iou_lidar_tolerant` 0.6063 (was 0.5944).
  - 211 lidar-only cells (was 217).
  - Roof median 0.05, p95 0.43.
  - 0 model-only cells.
  - `targets_missed` = IoU only (waived).

**Renders** (`renders/facades/`, `--hide-ref`, eye 1.6 m over the DEM):
- `court_eye` (EEVEE, plaza, ~11 m N of the N face)
- `stoop_e_eye` (at the foot of the E stoop)
- `ne_eye` (NE corner, along the N face and the E face)
- `se_gap_eye` (E gap at the side door)
- `oblique_160` (EEVEE, matching the Google 160 view)

The renders match the obliques: two rows of eight windows with A/C units, a blank E face, light coping, and the T
duct.

**Open points for review:**
- Entry FF 25.60 and the stoop riser counts are estimated from the DEM (the plan shows ~6 risers per stoop; the model
  has 5 W and 8 E, because the courtyard falls 0.6 m to the E).
- Window sizes are estimated from the obliques.
- The frame colour (the obliques show dark recesses) and the A/C pattern are approximate.
- The S face windows are ASSUMED.
- The planters' exact positions are from the plan sketch.
- `SIGN_1`'s wording is unread. It is the Greek letters of whichever group lives here; a closer photo would let the
  runtime draw it.
