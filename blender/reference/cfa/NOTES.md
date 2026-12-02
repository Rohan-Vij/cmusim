# College of Fine Arts (`cfa`, OSM way/27591225): massing notes for the facade pass

The College of Fine Arts building (OSM addr 4914 Frew St, wikidata Q5043948) closes the **east end of the Mall**. Its
Beaux-Arts front faces WNW down the Mall toward Hamerschlag Hall. Henry Hornbostel (Palmer, Hornbostel & Jones)
designed it, and it was built about 1912-1916. Facing the Mall, the low central block has five tall round-arched
**niches** with carved panels and inscriptions; the middle one is the main entrance. The niche program was meant to
show the great periods of architecture, and some niches were left uncarved. Inside is the Great Hall, with the
Alumni Concert Hall and Kresge Theatre around it. The designer, dates and niche program are **from memory, not a
checked source**. Confirm them and add published sources (CMU CFA history page, SAH Archipedia, the Hornbostel
literature) to the manifest `sources`.

Sources used here:

- The 2024 USGS 3DEP lidar in `ref.json`, which gives every massing number.
- OSM tags.
- A Google Maps 3D survey from 8 headings plus top-down, done inside a render-lock burst. It is reference only:
  nothing was saved or traced.

Helpers in `src/`:

- `lidar_probe.py`: box, prof, hist, multi, img.
- `planefit.py`: robust plane fits.
- `edges.py`: outermost-point roof edges per strip.

Run them all with `uv run python ../blender/reference/cfa/src/<x>.py` from `pipeline/`.

## Frame

Plan numbers use the campus grid G. It is the same frame as Baker and Doherty: TH = -15.04 deg, and every OSM edge
of the outline lies within 0.5 deg of it.

- u runs ESE, along the Mall, from the front (-u) to the back (+u).
- v runs 90 deg further, NNE, from the Hunt/Posner side (-v) to the parking-lot side (+v).
- `x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`.
- Z is NAVD88 - 272 m. All massing is at the identity transform.

| point | G (u, v) | world (x, y) |
|---|---|---|
| front NW corner, north pavilion eave | (291.90, -272.00) | (211.32, -338.43) |
| front SW corner, south pavilion eave | (291.60, -351.30) | (190.45, -414.93) |
| back NE corner | (331.60, -272.00) | (249.66, -348.73) |
| back SE corner | (331.60, -351.30) | (229.08, -425.31) |
| central block front N / S ends | (290.85, -292.3 / -331.0) | (205.04, -357.76) / (194.99, -395.14) |
| **main entrance** (middle niche, building axis) | (290.85, -311.90) | (199.95, -376.69) |
| octagonal lantern centre | (304.05, -311.90) | (212.70, -380.11) |
| back-range west eave at the courtyard N / S corners | (314.0, -292.3 / -331.0) | (227.39, -363.77) / (217.35, -401.14) |
| north / south deck centres | (311.75, -282.5) / (311.6, -341.0) | (227.76, -353.72) / (212.44, -410.18) |

The OSM outline is good: `iou_osm` is 0.95. It and the lidar agree to within about 1 m.

## Plan in one paragraph

CFA is a hollow rectangle, about 40.7 m along u by 79.3 m along v:

- Two full-depth end pavilions:
  - North pavilion `M_NorthPavilion`, v -292.3..-272.0.
  - South pavilion `M_SouthPavilion`, v -351.3..-331.0.
- A 3-storey back range `M_BackRange` along the Kraus Campo side (u 314.0..331.6) connects the pavilions.
- These three wings carry one continuous hipped roof ring, which is grey-green standing-seam metal in the imagery.
  The slopes run about 0.47-0.53 from the eaves at **44.0** up to raised flat decks at **48.3**: one deck on each
  pavilion and a narrow ridge cap along the back range. The decks sit about 0.8 m proud of the slopes, as a
  curb/cresting.
- The courtyard between the pavilions, in front of the back range, is filled by the **two-storey central block**
  `M_CentralBlock` (u 290.85..314.0). Its front is the Mall facade with the five niches.
- Its roof is a dark flat membrane at 33.72 with:
  - a front parapet and a sloped attic band;
  - a central octagonal glazed lantern, the Great Hall skylight;
  - two low ridged skylights, one either side.
- The central block's front (290.85) stands about 1 m proud of the pavilions' front eaves (291.6 / 291.9). This is
  the lidar edge of its cornice and parapet.

## Objects (collection `CFA_MASSING`, 17 objects, 292 tris)

Wall bottoms are the local DEM minimum - 1 m. Roof features start inside the body they sit on (`ZBOT` in
`src/massing.py`). The decks and cap are modelled as their own flat boxes over the hip bodies (union).

| object | what | z (bottom -> top) |
|---|---|---|
| `M_NorthPavilion` | u 291.9..331.6, v -292.3..-272.0. Hip on all four sides: W 0.486, N 0.509, S (courtyard) 0.471, E 0.487. Eaves 43.9-44.1 | 16.9 -> 48.35 |
| `M_NorthDeck` | raised flat deck u 299.3..324.2, v -285.4..-279.6 | 46.0 -> 48.35 |
| `M_SouthPavilion` | u 291.6..331.6, v -351.3..-331.0. Hip on all four sides: W 0.476, S 0.474, N (courtyard) 0.508, E 0.482. Eaves 44.0 | 21.0 -> 48.30 |
| `M_SouthDeck` | raised flat deck u 299.0..324.2, v -343.7..-338.2 | 46.0 -> 48.30 |
| `M_SouthDeckVent` | vent / mechanical box on the south deck, u 316.0..318.9, v -344.0..-341.3 | 47.5 -> 49.40 |
| `M_BackRange` | u 314.0..331.6, v -338.2..-285.4 (runs into both pavilions). Gable: W (courtyard) slope 0.482 from eave 44.05, E (Kraus Campo) slope 0.526 from eave 44.07 | 19.2 -> 48.25 |
| `M_BackRidgeCap` | flat ridge cap u 321.65..324.1, joins the two decks | 46.5 -> 48.25 |
| `M_CentralBlock` | u 290.85..314.0, v -331.0..-292.3. Flat roof 33.72 | 20.75 -> 33.72 |
| `M_CentralFrontStrip` | roof strip behind the parapet, u 290.85..296.1 (gutter ~34.0) | -> 34.05 |
| `M_CentralParapet` | front parapet / cornice top, u 290.85..291.8 | -> 34.68 |
| `M_CentralAttic` | attic band (pale coping in the imagery), u 292.9..296.1, rising 34.77 -> 35.15 toward the back | -> 35.15 |
| `M_CentralRearStrip` | strip against the back range wall, u 310.5..314.0, rising 33.72 -> 34.10 | -> 34.10 |
| `M_RoofUnitS`, `M_RoofUnitN` | two small rooftop boxes behind the attic, u 296.1..~298, v -314.3..-312.3 / -304.1..-301.2 | -> 34.92 / 34.78 |
| `M_Lantern` | octagonal skylight lantern over the Great Hall. Base u 297.9..310.2, v -319.4..-304.4. Sloped glazed sides (0.85) with chamfered corners, flat top 35.66 (u 300.2..308.0, v -317.1..-306.7) | 32.5 -> 35.66 |
| `M_SkylightS` | ridged skylight (Kresge Theatre side in the Google labels). u 299.2..308.3, v -328.8..-321.6, ridge along u at v -325.2, 34.68, eaves ~34.15 | -> 34.68 |
| `M_SkylightN` | ridged / glazed skylight (Alumni Concert Hall side). u 300.6..307.3, v -303.7..-292.3, ridge along v at u 304.0, 34.63 | -> 34.63 |

Materials:

- `MAT_BuffBrick` for walls.
- `MAT_MetalRoof` for the hips, decks and skylights.
- `MAT_RoofMembrane` for the central flat roof.

The facade pass should give the lantern sides and the two skylights glazing whose name contains `Skylight` and
`Glass` (e.g. `MAT_SkylightGlass`, as on other heroes), and keep the massing roof bodies opaque.

## Ground and floor levels (DEM, z = NAVD88 - 272)

| side | grade | notes |
|---|---|---|
| Mall front (u ~289) | 22.7-23.0, falling to 19.8 at the north corner | ~21 m to the pavilion eaves; the central block parapet is 11.7 m above grade |
| north (parking lot, v ~-270) | 17.9-19.6 (falls toward the back) | the tallest elevation: ~25 m to the eaves. Imagery shows a raised basement plus 4 window storeys |
| back (Kraus Campo, u ~333.5) | 22.4-22.9 for most of it, falling to 18.0 at the NE corner | the garden sits right against the wall |
| south (Hunt / Posner side, v ~-353.5) | 22.4-22.9 | |

Floor levels, estimated from eave and parapet heights and the obliques. Confirm them in Street View.

- First floor ~23.3 (a few steps up from the Mall).
- Central block: one very tall arcade storey, the arched niches at about 7-8 m, then a second storey/attic up to
  the cornice at ~33.
- Pavilions on the Mall: a ground storey, then a tall **piano nobile** with paired windows between pilasters /
  attached piers, then an upper storey under a strong cornice at ~43.5. That is about 4.5-5 m per storey.
- The back range has 3 storeys over a basement.

## Elevations (Google 3D survey; window counts approximate)

- **Mall front (W, -u).**
  - Central block: 5 equal round-arched bays (the niches), each deep with carved panels; the middle one is the
    entrance. Above it a full entablature/cornice, the parapet at 34.68, and a pale attic band set back.
  - Pavilion fronts (about 20 m wide each): 3 bays of tall paired windows between pilasters, on a rusticated
    base, under a heavy cornice. Buff/cream brick with cream terra-cotta or limestone trim.
  - A paved forecourt / terrace runs across the front. A temporary white tent stood on the lawn in the imagery;
    ignore it.
- **North (parking lot, +v).** 6 bays by 4 storeys of rectangular windows over a raised basement. Plain pilaster
  strips, the same cornice line, and a hip roof above.
- **Back (Kraus Campo, +u).** A long plain elevation of about 12-13 bays by 3 storeys over a basement. The north
  part of the back roof slope carries a row of skylights / north-light glazing for the studios: the top-down view
  shows a band of glazed panels on the east slope, u ~324.5..329, along most of the back range.
- **South (Hunt / Posner, -v).** Like the north, about 6 bays by 4 storeys. The ground is level here (22.5).
- **Courtyard walls** (above the central block roof, visible from the roof only). The back range's west face has
  9 bays by 3 storeys of windows. The pavilions' inner faces have 3-4 bays. The south pavilion's inner (north)
  roof slope carries large glazed skylight panels (top-down, u ~314..322).

## Roof elements to add in the facade pass

- Cornice / gutter lines at 44.0 all round, and the curbs at the deck edges (48.3).
- The studio skylight band on the back range's east slope. The skylight panels on the south pavilion's courtyard
  slope.
- The lantern glazing with its frame ribs, and the two courtyard skylights (glazed, gridded).
- The small rooftop boxes and the south-deck vent (already massed).

## Uncertainties

- Roof material: grey-green ribbed metal in the imagery. It could be patinated copper or painted terne. Confirm the
  colour up close.
- Exact storey heights and window counts: from obliques only. Check in Street View from the Mall (heading ~105
  from u ~270, v -312) and from the parking lot.
- Depth of the five niches and of the front terrace/steps: not visible in the lidar (under the cornice).
- The IoU gate is **waived**, with the reason recorded in `hero/verify.json` (`iou_waiver`). All 233 lidar-only
  cells are vegetation outside the walls, confirmed on the raw points:
  - the big Mall trees in front of both pavilions, canopy z 38-41;
  - Kraus Campo planting along the back, sparse and uneven at z 24-27.6;
  - trees and shrubs on the Hunt / Posner side, z 25-32.

  None of them is planar roof, and `cells_model_only_beyond_1m` = 0. Re-run verify with the same
  `--accept-iou "<reason>"` after the facade pass.

## Verify (massing only)

`iou_lidar_tolerant` 0.9357 (waived, trees), `roof_residual_median_abs` 0.071, `roof_residual_p95_abs` 0.31,
`roof_bias_median` -0.06, `cells_model_only_beyond_1m` 0, `iou_osm` 0.954. Triangles 292; SHADOW 292, COLLIDER 292.

## Facades (pass 2)

Script: `src/facades.py` (headless Blender, re-runnable, saves the file; run it after `massing.py`). It reads the block
list from `massing.py`. It rebuilds `CFA_FACADE_{NORTH,SOUTH,EAST,WEST}`, `CFA_ROOFS` and `CFA_TRIM_DETAIL`
(`cm_collide = 0`) and re-applies the massing edits from the constants. Two runs in a row give the same 14,753 triangles.

### Imagery survey (viewed only, nothing saved; Chrome inside a render-lock burst)

Sources: Street View on the Mall (Oct 2015 wide view, Jul 2015 inside a niche, Nov 2017 at the north pavilion corner),
Jun 2013 from the Fine Arts parking lot (north elevation, head-on) and Jun 2013 from the Hunt/Posner garden (south
elevation, plus its stair). Kraus Campo has no outdoor panorama, because the pano snaps to the interior. The back
elevation therefore follows the massing obliques.

- **Mall arcade:** five deep round-arched niches about 5 m wide at about 6.75 m pitch. Each is a semicircular apse with
  a half dome, pale stone inside, and moulded brick archivolts in receding orders that run down the jambs. The four
  side niches stand on a curved stone base about 1.2 m high and are filled with carved Gothic-style colonnettes, canopies
  and statues. The middle niche is the entrance: dark double doors, a transom and a carved panel above. Over the arches
  is a carved frieze with a panel over each arch, then the cornice, the parapet and the pale attic set back.
- **Pavilion fronts:** a grey granite base course, three recessed blind panels in diamond-bond brick, and small windows
  in carved surrounds above them. A belt continues the arcade's cornice line. The upper zone has four stone pilasters
  (corners plus a central pair) around a pair of tall stacked windows, under a heavy modillioned cornice.
- **North and south ends:** 6 bays each. On the north there is a granite base storey with green-framed 3-light windows
  and a glazed green door in the second bay from the west. Above that come tall 3-light windows, a mezzanine of paired
  small lights, an ornamented frieze belt, two-storey stacked window units with a carved spandrel, and the cornice. The
  south ground is about 3 m higher, so its base storey is buried. Its door is at first-floor level (about 23.3) in the
  fourth bay from the west, up a short stair with a ramp (the ramp is not modelled).
- **Materials:** cream-buff brick (`MAT_BuffBrick`, the same colour as Baker). Cream terra cotta / stone trim, cornices
  and niche apses are `MAT_CastStone`, carved work is `MAT_StoneCarved`, and the frieze belts and diamond panels are
  `MAT_TerraCottaBand`. The granite base is `MAT_StonePanelGrey`. The roofs are pale grey-green standing seam:
  `MAT_MetalRoof` was changed to the shared 0.60/0.61/0.58, with ribs at 0.6 m.

### What was built

- **Eaves (massing edit):** on the outer sides of both pavilions and on the back range's Kraus Campo side, the wall
  moves in 0.9 m under a cap that keeps the full lidar roof: a stone fascia 43.1 to about 44.1 and a stone soffit, with
  modillions every 0.9 m. Courtyard sides keep the lidar line and get a cornice band (43.0-44.0, 0.5 m proud). The
  resulting wall lines are:
  - pavilion fronts at u 292.8 (N) / 292.5 (S);
  - back wall at u 330.7;
  - ends at v -272.9 / -350.4.
- **Central block (massing edit):** the Mall wall is at u 291.45, 0.6 m inside the lidar cornice line. The front 1.6 m
  is `M_CentralArcade`, in `CFA_MASSING` so the shadow and collider keep it, with the five arched openings (spring
  27.85, crown 30.35). The body starts at u 293.05. The front strip and the parapet are now the cornice cap from 32.9,
  and the attic coping is stone.
- **Niches** (`FAC_Arcade_Niches`, collidable; walkable into the entrance niche): semi-elliptic apses 1.5 m deep with
  quarter-ellipsoid half domes. The decoration (colonnettes, canopy band, three figures per side niche, archivolts,
  the frieze and its five panels, modillions, the granite on the piers) is in `CFA_TRIM_DETAIL`. All four side niches
  use the one Gothic-niche program seen up close; the real five differ by period (see uncertainties).
- **Main entrance:** the middle niche, doors at the terrace (22.95), world about (200.6, -376.6).
- **Mall terrace edge:** three stone and concrete steps from the lawn (about 22.4) up to the terrace (22.95) along
  u 282.0-284.8, v -333 to -290.3 (`FAC_Terrace_Steps`, collidable). No landscape spec covers this area yet. If one is
  added later, remove the steps here or there so they aren't modelled twice.
- **Plain elevations:** absolute storey levels on every side.
  - Base storey 20.0-23.2: only where the ground allows, i.e. the north and the NE corner. It rides up the slope with a
    fixed head.
  - First floor 25.0-28.9.
  - Mezzanine pairs 30.8-32.2.
  - Belt 32.6-33.6 with a stone moulding.
  - Stacked unit 34.6-41.8 with a spandrel at 38.4-39.2.
  - Frieze 42.5-43.1.

  Bays: 6 on each end; on the back 3 + 6 + 3 = 12 (6.3 m target pitch, evened per run); 3 on each pavilion courtyard
  face; 9 on the back range's courtyard face (2-light, 4.3 m). Window modules are shared mesh data in arrays: brick
  reveal, dark glass, green sashes, stone sill and lintel.
- **Doors:**
  - North, world (221.0, -342.0): green glazed double door, sill 20.13, with a threshold step.
  - South, world (213.1, -420.1): sill 23.3, five risers from grade 22.5, with steel handrails.
- **Roofs:**
  - The lantern's sloped sides and the two ridged courtyard skylights are now `MAT_SkylightGlass`, with steel glazing bars
    about 0.9 m apart.
  - 135 skylight tiles (1 m) lie on whichever plane is on top. They cover the studio band on the back range's Kraus
    Campo slope (u 324.5-329, v -329.5 to -294) and the courtyard-slope panels in u 314.5-321.5 / v -336 to -331.4.
  - 510 standing-seam rib runs.

### Numbers

- **Triangles:** 14,753 of 60k. Massing 482 (18 objects, now including the arcade), facades about 5.5k, roofs 4.1k
  (ribs, skylights, glazing bars), trim/detail 4.7k. 73 objects, 13 materials, two glass materials (`MAT_Glass`,
  `MAT_SkylightGlass`).
- **Proxies:** SHADOW 415 of 3,000 (source: massing); COLLIDER 10,182 of 16,000. `hero.mjs stats` is ok.
- **Verify (no regression; IoU gate waived as before):**
  - `iou_lidar_tolerant` 0.9357, the same as the massing; it still misses the 0.97 target because of trees.
  - `roof_residual_median_abs` 0.072 (0.071 before), p95 0.31, bias -0.06.
  - `cells_model_only_beyond_1m` 0, `cells_lidar_only_beyond_1m` 233 (vegetation), `iou_osm` 0.954.
  - `verify.json` is ok:true with the same `iou_waiver`. The export pass needs the same `--accept-iou` reason.
- **Comparison renders** (`render_view.py`, EEVEE, eye at DEM + 1.6 m, lens 18; under the render lock; scratch only):
  - the Oct 2015 Mall pano position (164.1, -368.5), heading 105;
  - the north-lot pano (231.0, -315.0), heading 195;
  - the south-garden pano (205.1, -442.3), heading 15;
  - a close niche view, a pavilion-front view, and two aerials.

  Bay counts, row structure, the niche arcade and the pavilion-front composition match the imagery.

### Open points and uncertainties for review

- **Niche program:** the five niches are meant to show different architectural periods, and some were left uncarved
  (from memory, not checked). The model repeats the Gothic niche seen in Jul 2015 in all four side niches. Confirm this
  from published photos and add sources to the manifest.
- **Arcade proud of the pavilions:** the arcade stands about 1.35 m proud of the pavilion walls. That follows from the
  lidar cornice lines and an assumed 0.9 m / 0.6 m overhang, and the obliques show it as only slightly proud.
- **Back elevation:** no outdoor panorama exists, so it uses the end-elevation grid. The studio skylight band and the
  courtyard-slope panels come from the top-down imagery; their extents are approximate.
- **No `SIGN_*`:** no legible building sign was seen in the panoramas. The frieze panels over the arches likely carry
  inscriptions; their wording is not transcribed.
- **Not modelled:** the south stair's ramp, the stone pedestals at the terrace ends, roof cresting on the deck edges,
  and downpipes.
