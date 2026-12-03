# Tartans Pavilion (`tartans_pavilion`, OSM way/1000419332): massing notes for the facade pass

## What it is

- The one-storey glazed dining room ("Tartans Pavilion", OSM `amenity=food_court`; Tartan's Pizza and the Elegant
  Edge Catering counters per Google Maps) on the stadium side of Resnik House. It fills the courtyard between Resnik's
  bar (south), Resnik's west pavilion (west) and Resnik's north wing (east). The north face looks over a grass bank
  down to the Gesling Stadium track. It is part of the 1990 East Campus Project (Resnik, West Wing, Gesling, the
  garage), but the curved roof and the storefront suggest a later addition or a remodel. No published date was
  found; treat the date as unknown.
- Neighbours: Resnik House is a hero (`resnik_house`, way/27591352). Its massing already leaves the bar's ground floor
  plain where this pavilion covers it. Gesling Stadium's south light masts **S3** (head (447.0, -248.6), pole
  (446.78, -249.35)) and **S4** (head (477.6, -257.8)) stand just off the NW and NE corners and belong to the
  `gesling_stadium` hero. Do not model them here. The field, track and the grass bank are the landscape spec
  `data/landscape/gesling_stadium.json`.
- Sources: no published photos or drawings were found. Reference only, nothing saved: Google Maps 3D obliques (top-down,
  h150, h196, h235) and the Street View user photosphere of Jul 2015 on the south track at (40.44278, -79.94031),
  which is local (440.0, -246.2), the same spot as Gesling's `south-track` viewpoint, looking h135-h180.

## Frame R (massing.py, probe.py and these notes)

This is Resnik House's grid, so both heroes share their lines. TH = -15.9 deg, the bar's bearing.
`u = x cos + y sin` runs ESE along the bar. `v = -x sin + y cos` runs NNE toward the stadium.
`x = u cos - v sin`, `y = u sin + v cos`. Shared lines with Resnik: bar N face v -132.6, west pavilion E face u 496.0
(south of v -126.6), north wing W face u 532.3.

World anchors (frame R → world): NW roof corner (495.6, -120.05) → (443.6, -251.3). NE roof corner (530.6, -119.05) →
(477.6, -259.0). SW corner at the bar (495.6, -132.7) → (440.2, -263.7). SE corner (532.4, -132.7) → (475.6, -273.8).

## Massing objects (`TARTANS_PAVILION_MASSING`, 420 tris; shadow proxy 250, collider 250)

| object | plan (frame R) | heights | measured from |
|---|---|---|---|
| `M_Vault_W` | u 495.6-511.3, v -131.3..-120.65 (glass line) | base 16.3; vault top `z = 21.75 - (v + 122.24)^2 / 44.4` (20.05 at v -131.3, crest 21.75 at v -122.24, 21.69 at -120.65) | least-squares fit to 5,555 roof returns between u 497 and 530, rms 0.03 m. The fit is the same in both halves (crest -122.19 / -122.26, R 22.1 / 22.4) and constant along u |
| `M_Vault_E` | u 511.3-530.6, v -131.3..-119.3 (glass line) | same arc | same |
| `M_Eave_W` | u 495.6-511.3, v -120.65..-120.05 | arc top, 0.35 m thick | west-half roof edge: arc returns end at v -119.95..-120.2 for every 1 m of u |
| `M_Eave_E` | u 511.3-530.6, v -119.3 .. curved edge -118.10 (u 511-517) / -118.32 (522.5) / -118.65 (526.5) / -119.05 (530.6) | arc top, 0.35 m thick | last arc returns per 1 m of u. OSM's curved edge is ~0.3 m further north |
| `M_Sunshade_W` | u 496.0-511.3, v -120.05..-119.0 | 20.95-21.25 | returns 0.33 m below the arc (z50 21.22) out to v -118.9..-119.3, west half only |
| `M_Skylight_W` | u 495.6-513.85, v -132.7..-131.3 | 19.6 | **no returns at all** here and a ground-level DSM cell at (448, -265), so it is probably a glazed strip (or an open slot) against the bar wall. OSM stops at v -130.9 west of u 513.85 for the same reason |
| `M_Gutter_S` | u 513.85-530.6, v -132.7..-131.3 | 19.6 | opaque flat strip: returns 19.53-19.62 |
| `M_EastLink` | u 530.6-532.4, v -132.7..-121.65 | 19.93 | low flat link to Resnik's north wing (returns 19.89-19.95). North of v -121.65 is an open alcove (OSM notch, no returns) |
| `M_RTU` | u 497.15-499.15, v -128.85..-125.45 | 21.0-23.1 | 121 returns, z p10-p90 22.99-23.11. Google 3D: grey box with a louvred face |
| `M_Duct` | u 497.4-498.2, v -132.7..-128.85 | 19.5-22.55 | a line of returns z50 22.53 from the RTU to the bar wall |

- The body runs 0.1 m into Resnik's bar (v -132.7) and into the north wing (u 532.4). South of v -126.6 it also runs
  ~0.4 m into Resnik's west pavilion (u 495.6 against its face at 496.0). Those faces are hidden inside Resnik. Do not
  skin them.
- Ground: DEM 16.9-17.1 inside the outline and 16.8 at the north edge. The grass bank then drops to 15.0 at v -110
  (the track). The floor is about 17.0. In Street View the glass sits on a low concrete curb level with the top of
  the bank.

## Lidar check (verify)

- **Run verify with the masked reference:** `node scripts/hero.mjs verify tartans_pavilion --ref
  blender/reference/tartans_pavilion/ref_masked.json`. Three sides of the 6 m verify ring are Resnik House walls and
  roofs (20-36 m), and the ring also holds Gesling masts S3 and S4 (heads 38 m). `src/mask_ref.py` writes
  `ref_masked.json`: the DSM is set to the DEM inside Resnik's outline buffered 1.6 m (its west pavilion's north face is
  1.44 m north of the OSM outline) and within 2.5 m of each mast head and pole. The mask leaves out the pavilion's own
  outline and the strip along the bar wall (u 495.6-532.4, v -132.7..-130.8). That strip is this hero's
  `M_Skylight_W` / `M_Gutter_S`, even where OSM stops at v -130.9. Masked cells: 1,779. Re-run mask_ref.py from
  pipeline/ whenever `ref.json` is regenerated.
- Result (`hero/verify.json`): `iou_lidar_tolerant` **0.9944**, `roof_residual_median_abs` **0.065**,
  `roof_residual_p95_abs` **0.159**, `cells_model_only_beyond_1m` **0**. There are 3 lidar-only cells, all outside this
  hero: (438, -256) and (439, -256) are smear off Resnik's west pavilion north face, and (445, -247) is mast S3's head
  0.06 m outside the mask circle. Gate and all targets pass (`targets_missed: []`).
- Unmasked `ref.json` would fail on Resnik alone. Do not run verify without `--ref`.

## Elevations and details for the facade pass (Street View Jul 2015 + Google 3D)

- **Roof:** a single shallow curved vault of light-grey standing-seam metal. The seams run across the vault (along v,
  from the bar down to the eave). The top-down view shows the ribs at roughly 0.5 m. The vault crest is near the
  north edge, so from the stadium the roof reads as a wave curling down over the glass. The roof edge is a grey metal
  fascia. Its underside, the soffit, is **natural wood boards (cedar tone)**, clearly visible at the west entrance.
  Keep `MAT_MetalRoof` (Gesling's press-box roof value, so the pavilion matches the stadium) on top, and use a
  wood soffit material underneath.
- **North face (stadium side, glass line v -120.65 west / -119.3 east):** a full-height storefront from the curb at
  ~17.1 up to the eave soffit (~20.9-21.3). The bays alternate between two kinds of panel:
  - framed window units with a light beige/tan mullion grid, about 4 columns by 5 rows of panes;
  - plain, nearly frameless glass panels, slightly angled, so the wall reads faceted (a shallow zig-zag).

  Bay module ≈ 3.0-3.3 m, which gives about 5 bays in the west half and 6 in the east. **Count them in Street View
  before detailing.** Each bay line has a grey steel outrigger: an I-section bracket cantilevered out from under the
  eave. The outriggers carry a louvred grey sunshade. In the west half that sunshade is the lidar's `M_Sunshade_W`
  band beyond the roof edge, in 3 sections between outriggers (Google 3D h150 / h196 show 3 light boxes there). In
  the east half the roof edge itself reaches further north and no sunshade returns exist. Low concrete curb along the
  base, on the top of the bank.
- **West face (u ~495.6-496, v -126.6..-120.65):** an all-glass NW corner bay, then the **main entrance**: a recessed
  pair of glass doors under the wood soffit, with a dark **red-brown wood-clad** wall/pier to the right (south) of
  the doors, against Resnik's tan brick. A small wooden-letter "Tartans" script sits on the fascia over the doors; it
  is not legible enough to model. Give it a `(...)` note or leave it out.
- **The "Tartans PAVILION" sign** (red script "Tartans", grey caps "PAVILION" on a cast-stone band over a white
  French door) is on **Resnik's west pavilion north face** (v -126.6, u ~489-494), not on this building. The Resnik
  hero has no sign there today. This hero may add it as `SIGN_1`, a plain panel mounted 0.05 m proud of Resnik's
  wall, with text `Tartans\n^PAVILION`, a red script style in `data/signs.json` at integrate, and real font glyphs only.
  Check the 2015 wording against newer imagery first.
- **East end:** the vault ends at u 530.6 with its end wall rising above the low link roof (19.93) up to the arc. The
  link meets Resnik's north wing at u 532.3. North of v -121.65 between u 530.6 and 532.4 is an open alcove. Google 3D
  shows concrete stairs from the track bank up toward this corner, but that is landscape.
- **South:** the strip against the bar wall. It is glazed west of u 513.85 (probably a skylight) and a flat metal
  gutter roof east of it. Check it from an oblique before choosing `MAT_SkylightGlass`.
- **Roof equipment:** `M_RTU` (grey, louvred on its north face) and the duct to the bar wall at the west end.

## Materials (massing.py)

| material | use | value |
|---|---|---|
| `MAT_MetalRoof` | vault, flat strips | Gesling's (0.55, 0.57, 0.58), so the pavilion matches the stadium's press-box roof |
| `MAT_SteelGalv` | sunshade (and outriggers in the facade pass) | Gesling's mast value |
| `MAT_Glass` | massing walls (storefront) | shared value |
| `MAT_Soffit` | eave underside (facade pass: replace with a wood soffit) | shared value |
| `MAT_BuffBrick` | strip and link sides | Resnik's value |
| `MAT_MetalPanel` | RTU, duct | |

## Uncertainties

- **Glass line:** the lidar cannot see under the eave. I assumed a 0.6 m overhang in the west half (glass at v -120.65)
  and a straight glass line at v -119.3 in the east half (overhang 0.8 → 0.25 m). OSM jogs 2 m at u 511.6 like the roof
  edge, so the east-half glass may instead run ~2 m further north than the west half's, or both may sit on one line.
  Check with the 2015 photosphere (h100-h135) before detailing.
- Whether the west strip along the bar wall is glazed or open.
- Bay count and the zig-zag geometry of the storefront.
- Construction date and architect (none found).

## Scripts (`src/`)

- `massing.py` builds `TARTANS_PAVILION_MASSING`, runs verify against `ref_masked.json` and saves. To re-run:
  `"<blender>" -b blender/tartans_pavilion.blend --python blender/reference/tartans_pavilion/src/massing.py`
- `mask_ref.py` writes `ref_masked.json` (see "Lidar check" above). Run it from pipeline/.
- `probe.py` holds the lidar probes behind every number here. Run it from pipeline/:
  `uv run python ../blender/reference/tartans_pavilion/src/probe.py <cmd>`. Commands:
  - `dsm` and `pts`: world grids
  - `fp`: outline in frame R
  - `uvgrid`: max-z grid in frame R
  - `vprof` / `uprof`: percentile profiles
  - `stat`

## Integrate reminders (from the task)

After integration, run `uv run --project pipeline python pipeline/tree_hero_clash.py --hero tartans_pavilion --fix`.
Then run `uv run python build_landscape.py` in pipeline/, re-check, and commit the tree fix. The pavilion is attached
to Resnik, so manifest needs no `--hide` other than its own way, which the hero replaces.

## Facades (facade pass, `src/facades.py`)

Re-run: `"<blender>" -b blender/tartans_pavilion.blend --python blender/reference/tartans_pavilion/src/facades.py`.
It re-execs `massing.py` (no verify / save), rebuilds every other child collection, box UVs, runs verify against
`ref_masked.json` and saves.

Imagery (reference only, nothing saved): the Street View user photosphere of Jul 2015 at (40.44278, -79.94031), local
(440.0, -246.2), the only pano here, looking SE and S. Also Google 3D: oblique h172 from (455, -222) at 14 m, a
low frontal view h196, and top-downs at 45 m and 90 m.

### What the photosphere shows, and the model

- **North storefront:** framed units with deep tan/beige frames, **3 lites wide by 5 high**, alternate with plain,
  nearly frameless glass panels. The plain panels are angled, so the wall reads as a shallow zig-zag. Above the
  framed units are a plain glass transom and a grey corrugated metal head band, which runs up into the soffit. The
  storefront sits on a low concrete curb at the top of the bank.
  - Model: the framed units stand on the glass line (v -120.65 W / -119.3 E). A beige jamb returns 0.4 m to the
    massing wall, and the plain panel angles from the wall forward to the next unit. **`massing.py` now puts the
    vault's north wall INSET = 0.4 m behind the glass line**, and the eave volumes start there. The roof surface is
    unchanged, and so is the verify result.
  - Grid: units 2.3 m wide, sill 17.25, grid top 20.15, head band from 20.55 to the soffit (arc - 0.35).
  - **Bay count (assumed): NW corner glass 1.4 m + 4 bays in the west half (module 3.475 m); 5 bays in the east half
    (module 3.86 m).** The photosphere shows 8-10 framed units along the face, but the far end is too foreshortened
    to count exactly.
- **Outriggers:** grey steel I-section brackets at every bay line, with tan end plates.
  - West half: they run out under the louvred sunshade to v -119.05. `M_Sunshade_W` is now a 0.1 m `MAT_Louvre`
    grid (top 21.25 kept), with 6 hanging blades per bay plus inner and outer rails. That gives 4 sunshade bays
    (Google 3D top-down: 3-4 light boxes).
  - East half: the roof edge itself runs out over the glass, so the brackets are short and sit under the soffit.
- **Soffit and fascia:** the eave undersides are cedar-tone boards (`MAT_WoodCladding`, the shared name and value).
  A grey metal fascia, 0.4 m deep, runs along both roof edges and the step at u 511.3. Standing seams run across
  the vault along v: 64 ribs at 0.55 m.
- **West face (main entrance):**
  - NW corner all glass.
  - A pair of glass doors in aluminium frames (v -124.75..-122.85), under a tan fascia carrying brown script
    "Tartans" (`SIGN_3`).
  - A red-brown horizontal-board wood pier (`MAT_WoodRedBrown`) from the doors to Resnik's wall at v -126.6,
    0.35 m proud, with board joints every 0.3 m.
  - Grey metal end fascia over the vault end.
- **East end:** metal skin over the vault end above the link roof. A glass end wall faces the open alcove
  (v -121.65..-119.3). The link's north face gets a steel door and a cast-stone coping on its roof edge.
- **South strip:** the western part (`M_Skylight_W`) is now `MAT_SkylightGlass`, with aluminium mullions every
  ~1.2 m. It looks dark in the 3D top-down and the lidar has no returns there. Whether it is glazed or an open slot
  stays uncertain, but glass fits both signs. `M_Gutter_S` stays metal.
- **Rooftop unit:** louvre blades on its north face.

### Signs (real wording; style to add to `data/signs.json` at integrate, since it is a shared file)

All three plates are open on the wall side, so the runtime draws the outward face and no `face` override is needed.

| node | where | text | suggested style |
|---|---|---|---|
| `SIGN_1` | Resnik's west pavilion N face (brick v -126.45), over the French door, u 489.85-492.75, z 21.00-21.56; plate MAT_BuffBrick, closed on the brick | `Tartans` | `{"font": "serif", "colour": "#c41e2a", "background": "none", "align": "center"}`: red script applied to the brick (its white outline is not supported; left out) |
| `SIGN_2` | the French door's cast-stone lintel, u 490.35-492.25, z 20.75-20.93; plate MAT_CastStone | `PAVILION` | `{"font": "sans", "colour": "#7d7b76", "background": "none", "align": "center", "tracking": 0.15, "effect": "carved"}` |
| `SIGN_3` | grey corrugated fascia over the recessed west doors (face u UF_IN - 0.12 = 496.78); plate MAT_MetalPanel | `Tartans` | `{"font": "serif", "colour": "#b98d5a", "background": "none", "align": "center", "effect": "raised"}`: light wood-tone raised script |

Source: Street View, Jul 2015 photosphere. This is the only imagery at this spot, so no newer check of the wording
was possible.

### Materials added

All are shared names where one exists:

- `MAT_MullionBeige` (0.78, 0.70, 0.55): storefront frames, jambs, fascia over the doors, outrigger end plates.
- `MAT_WoodRedBrown` (0.40, 0.20, 0.14)
- `MAT_WoodCladding` (0.55, 0.37, 0.20)
- `MAT_Louvre`
- `MAT_SkylightGlass`
- `MAT_Concrete`
- `MAT_CastStone`
- `MAT_MetalPanelDark`
- `MAT_SignPanel`

`MAT_BuffBrick` and `MAT_Glass` now use the Resnik / Gesling values: brick (0.80, 0.72, 0.56), glass
(0.11, 0.14, 0.15). The massing pass had them slightly off.

### Result

- 8,278 triangles in 23 objects with 14 materials. Shadow 258/3000 (source: massing), collider 6,424/16,000.
  `hero.mjs stats` is ok.
- Verify with `--ref ref_masked.json`: `iou_lidar_tolerant` 0.9944, `roof_residual_median_abs` 0.054 (was 0.065;
  the seams), p95 0.159, `cells_model_only_beyond_1m` 0, and the same 3 lidar-only cells outside the hero. No
  regression; all gates and targets pass.
- Renders (Workbench/EEVEE, eye 1.6 m above the DEM) are in `renders/facades/`:
  - `sv_h140.png` / `sv_h140_v2.png` and `sv_h165.png`: from the photosphere spot.
  - `north_front.png`: frontal view from the track bank.
  - `east_track.png`: from the track to the NE.

### Still uncertain

- Bay count, and which way the plain panels angle. The model angles them to face NW, which matches the
  reflections in the photosphere.
- The glass line under the eave (the lidar can't see it), and whether the east half's glass sits ~2 m further north.
- Whether the bar-wall strip is a skylight or an open slot.
- Resnik is not in this .blend, so the renders show `SIGN_1` and `SIGN_2` floating. Check them in the app at
  integrate.
