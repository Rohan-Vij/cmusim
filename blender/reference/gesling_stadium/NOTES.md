# Gesling Stadium (`gesling_stadium`, OSM way/220799870): massing notes for the facade pass

## What the stadium is

- Richard M. Lackner Field at Gesling Stadium: Carnegie Mellon's football and track-and-field stadium, 5000 Forbes
  Ave. It opened in 1990 as part of the East Campus Project, together with the East Campus Garage, West Wing and Resnik
  House. Capacity is 3,900 (Wikipedia); Sports Pittsburgh says "3,500 elevated spectator seats". The field is FieldTurf
  with lights, inside an 8-lane tartan track (OSM relation/11940538, `lanes=8`). The field was named for coach Rich
  Lackner in 2024.
- OSM: building=stadium way/220799870 is the home grandstand (the hero's id). leisure=stadium way/220799873 is the
  whole site, pitch way/220799874 is the football field, relation/11940538 is the track (outer way/220799872, inner
  way/220799875), and ways 880772878/9/80 are the steeplechase (water pit and lanes) at the east end. A footway under
  the stands, way/506453538 (`tunnel=building_passage`, `layer=-1`), runs the whole length at v ~ -6.
- Sources: https://en.wikipedia.org/wiki/Gesling_Stadium,
  https://sportspittsburgh.com/directory/gesling-stadium, https://www.cmu.edu/cdfd/about/greenaway.html (1990 East
  Campus Project, already cited by resnik_house), and https://athletics.cmu.edu/facilities/gesling (403 to scripts).
  Google Maps 3D (8 obliques plus top-down) and Street View (Jun 2013 at the west end of the stands, May 2017 from the
  garage roof) were used as reference only.

## Scope decisions

- **Hero = the home grandstand + press box + 8 stadium light masts + east scoreboard.** The garage (way/27574237) is
  NOT modelled here; it is the next hero. Tartans Pavilion (way/1000419332) is a separate procedural building.
- **There are no permanent stands on the south side.** The task brief said "bleachers on both sides", but no
  obliques (h0, h16, h196, h350) and no lidar show any. The south sideline is grass and the track, then the West Wing
  and Resnik dorms behind a planted bank. I saw only team benches and small tents on that sideline, and they are
  temporary. If the facade pass wants benches, they are detail with `cm_collide = 0`.
- **The lidar has a temporary structure on the field**: a ~25 x 18 m block about 10 m tall at (445-470, -215..-237),
  on the pitch and track. It is probably the commencement stage or tent (CMU holds commencement here). Do not model it.
- **East-side masts (548.9,-185.7), (540.7,-214.4), (531.9,-244.0) and (523.2,-271.3) are outside the stadium
  outline**, on the far side of footway way/27574253. Their heads are aimed E-W, along 71-81 deg, so they light the
  intramural soccer field (way/25795416, `lit=yes`), not Gesling. Not modelled; they are listed for whoever does that
  field.

## Frame G (used in massing.py and here)

Origin O = (411.95, -131.83), which is the NW corner of the outline and the west end of the shared garage edge. The
frame is rotated -16.216 deg, the bearing of the shared edge.
`x = 411.95 + u*0.96021 + v*0.27929`, `y = -131.83 - u*0.27929 + v*0.96021`.
u runs along the stands to the ESE, 0 to 99.9. v runs across them: v = 0 is the shared edge with the garage, and v < 0
is toward the field. The outline is a clean rectangle u 0..99.9, v -13.33..0. Its extra vertices at u 0 (v -10.75,
-6.12, -5.02) and u 99.9 (v -5.69, -4.19) are only where the garage and passage ways join it.

The football field axis is -15.9 deg, parallel to the stands.

## Massing objects (`GESLING_STADIUM_MASSING`, 460 tris; shadow proxy 456)

| object | where (G frame unless noted) | top | measured from |
|---|---|---|---|
| `M_Stand` | u 0-99.9, v -13.33..-0.6, base 16.0 | front cross-aisle 17.6 (v -13.33..-11.9); rake `z = 24.25 + 0.498 v` (18.33 at v -11.9 to 23.13 at v -2.25); top cross-aisle 23.03 to v -1.3; back wall 28.05 over v -1.3..-0.6 | rake fit per section: `24.14-24.17 + 0.496-0.498 v`, rms 0.08-0.09 m (`lidar_probe.py rake`). The massing sits +0.10 m on the bench-top envelope. Back wall: p50 28.00-28.09 at v -1.25..-0.75 |
| `M_DeckStrip_W/E` | v -0.6..0 | 27.6 for u < 55.0; then a ramp 24.51 at u 55.0 to 27.56 at u 99.9 | garage deck p50 per 0.5 m along u (the garage top deck drops at u 55 and ramps back up) |
| `M_PressBox_Body` | u 44.5-56.0, v -5.3..-0.6, base 21.0 | 30.6 (under the roof) | dense vertical returns at v -5.5..-5.0 give the glass front at v -5.3. No returns pass below the roof over v -4.75..-1.25 |
| `M_PressBox_Roof` | u 44.3-56.2, v -6.75..-0.25 | gable, ridge along u at v -3.35, 32.22; eaves 30.9 | two-plane fit to the raw points: front +0.409 (30.83 at -6.75), back -0.404 (30.97 at -0.25) |
| `M_PressBox_WingW/E` | u 41.0-44.5 / 56.0-59.0, v -5.0..-0.6 | roof slabs 30.8-31.1 | the roof returns are 31.02-31.14, but about half the returns in every strip are the seat rows below (21.9-23.0). These are **open canopies over the top rows** (camera / spectator decks?), not rooms; posts are for the facade pass |
| `M_MastN1..4` | heads at world (415.5,-133.7), (445.2,-142.4), (474.8,-151.0), (505.0,-159.5) = u 3.9 / 34.7 / 65.6 / 96.8, v -0.8 | heads 35.6-37.7 (3.6 x 1.2 x 1.9 m, long axis along u) | `lidar_probe.py masts`. Poles (0.6 m octagons) rise from the back wall coping |
| `M_MastS1..4` | heads at world (385.9,-231.0), (416.2,-239.7), (447.0,-248.6), (477.6,-257.8), ground 16.4-16.6 | heads 35.9-38.0 | same. Poles 0.6 m behind the heads, away from the field (pole returns at (446.78,-249.35) under head 3). MastS3 and S4 are the "2 masts" Resnik's review found |
| `M_Scoreboard` | world centre (536.93,-229.07), face along 73.9 deg (square to the field axis), faces west | panel 7.6 x 0.8 m, z 20.75-26.85 | top-edge returns 25.5-26.9 (p50 26.73); vertical side-edge returns 20.9-24.85 at (538.2,-225.4) and (536.15,-232.73); centre post returns 18.7-19.8 at (537.2,-229.2). Ground is 16.8 |
| `M_Scoreboard_Post` | same centre, 0.6 x 0.6 | 16.35-20.8 | |

The mast spacing is ~31 m on both sides. Masts and heads are galvanised steel. Each head is a rectangular frame of
floodlights aimed at the field: Google 3D shows ~4 x 3 lamps. The south heads sit on the field side of their poles.

## Lidar check (verify)

- **Run verify with the masked reference:** `node scripts/hero.mjs verify gesling_stadium --ref
  blender/reference/gesling_stadium/ref_masked.json`. The grandstand shares its whole north edge with the East Campus
  Garage, so verify's 6 m ring around the outline holds ~600 cells of garage deck (27.5) and garage stair towers (31.7)
  that this hero must not model. `src/mask_ref.py` writes `ref_masked.json`, which is `ref.json` with the DSM set to the
  DEM inside the garage outline (5,037 cells). Re-run it (from pipeline/) whenever `ref.json` is regenerated.
- Masked result (`hero/verify.json`): `iou_lidar_tolerant` **0.9732**, `roof_residual_median_abs` **0.163**,
  `roof_residual_p95_abs` **0.25**, `cells_model_only_beyond_1m` **0**, 29 lidar-only cells. The gate passes. One target
  is missed (median 0.163 > 0.15):
  - 35 of the 45 compared cells are on the press-box roof (0.4 slope). The model there is 0.03-0.29 m below the DSM,
    but 0.03 m *above* the median raw point (point residual |med| 0.057). The 1 m DSM keeps the highest return in each
    cell, and on a 0.4 slope that sits up to ~0.28 m above the cell centre. This is a sampling artefact, confirmed
    against the raw points, not a missing volume. The rake cells read -0.05..-0.25 for the same reason (slope 0.5).
  - The 29 lidar-only cells are all outside this hero: the garage W stair tower (405-408, -136), which pokes ~1 m
    south of the garage's OSM outline at u -9..0.5, and the garage E stair tower and trees at (508-511, -165..-175).
- Unmasked (`hero/verify_unmasked.json`, plain `ref.json`): IoU tolerant 0.664 with 603 lidar-only cells, all garage.
  If someone runs `hero.mjs verify` without `--ref`, the gate fails for that reason only.

## Elevations and details for the facade pass

Measured from the lidar; materials from Google 3D (h16 from the field, h196 from the garage roof, h105 from the west,
top-down) and Street View 2013.

- **Seating bowl (south face, toward the field):** 5 seating sections divided by 4 aisles at **u 20.8, 40.3, 60.2,
  79.6**. The lidar shows a dip in the rake at each one, and Google 3D agrees. The seating is grey aluminium bench rows
  on light-grey concrete terraces. The rake is 0.498, about 0.8 m treads with 0.4 m risers, so ~12 rows from v -11.9
  to -2.25. Each aisle has a stair with centre handrails. A vomitory portal (dark tunnel mouth) opens at each aisle in
  the lower-middle rows (rake dips reach v -9.2 at u 20 and u 39), and leads to the concourse under the stands.
- **Front:** a cross-aisle at ~17.6 along the front (v -13.33..-11.9), behind a low concrete wall with a pipe rail.
  Below that is a grass bank (DEM 17.0 at v -14 down to 15.0 at v -19) and the track. Concrete stairs cross the bank
  to the track at the ends and at each aisle. A black chain-link fence (~1.2 m) runs along the outer edge of the
  track in front of the stands (Street View 2013).
- **Concourse under the stands:** OSM footway way/506453538 is a building_passage along the whole length at v -6.1
  (west end) to -5.7 (east end). In Street View the west end wall (u 0, v -13.3..-5) is plain concrete with a steel
  door. The massing is solid. If the facade pass opens the concourse, its clear height is 17.0 to ~21 at v -6, so
  keep it closed unless imagery shows open portals.
- **Back wall (v -1.3..-0.6, top 28.05):** this is the garage's south parapet. It is beige/tan precast concrete with
  vertical pilasters about every 2.5-3 m, the same material as the garage and its stair towers. It rises ~5 m above
  the top cross-aisle (23.03). Mast poles N1-N4 stand in it.
- **Press box:** a 2-level glass box (upper and lower glass bands with a beige frame) under a grey metal gable roof.
  It is centred over the middle section (u 44.5-56.0) with its front at v -5.3. The roof overhangs to v -6.75 at the
  front. Open canopies flank it (u 41.0-44.5 and 56.0-59.0, roof 31.1). A thin spike at (452.1,-144.7), u 42.1,
  v -1.15, top 37.17, has only 5 returns: probably a flagpole or antenna at the press box's west side. It is
  unverified, so add it only if imagery confirms it.
- **Ends:** the stands end at u 0 and u 99.9 against the garage's beige stair towers (u -9..0.5 and 99.5..109.5,
  roof 31.7). Those towers belong to the garage hero, so the stand end walls are concrete and butt onto them.
- **Scoreboard:** dark cabinet on a single centre post at the east end, beyond the track D and just east of the stadium
  outline, facing west down the field. The face content is not verified. The lidar gives 7.6 x 6.1 m, which fits a
  standard football board (CARNEGIE MELLON / TARTANS header, HOME / GUEST, clock). It could be a `SIGN_` panel with
  text `CARNEGIE MELLON\nHOME  GUEST` only after a Street View check.
- **Goal posts (detail, not in the massing):** yellow/white single-post goals on the end lines. The lidar crossbars are
  at h 3.05 m (z 18.0 on ground 15.0), 5.6 m wide. The uprights reach at least h 8.9 (z 23.9).
  West crossbar runs (390.3,-189.6)-(391.95,-184.3), centre (391.1,-187.0). East crossbar runs (495.8,-220.2)-(497.7,-214.6),
  centre (497.0,-217.2). They are 110.1 m apart (120 yd = 109.7 m). Field centre is (444.05,-202.1).

## Ground surfaces: field, track, markings (coordinate with landscape)

- **No `data/landscape/*.json` area covers the stadium today.** `pipeline/build_ground.py` paints the pitch
  (way/220799874), the track relation (11940538) and the steeplechase areas all as the generic `pitch` class from OSM.
  So nothing duplicates the field yet, but nothing draws turf colour, red track, lane lines or markings either.
- These belong in a landscape spec (landscape-area skill: `track` surface with `repeat`/`spacing` lane lines, sports
  markings like `west_tcs_field.json`), not in the hero. The hero should keep only 3D items: goal posts, rails, fences,
  benches and the scoreboard.
- Markings verified from Google 3D top-down / h196 / h350:
  - green FieldTurf field
  - cardinal-red end zones with white serif "CARNEGIE MELLON" running across each end zone, reading toward the
    sidelines
  - white yard lines every 5 yd, numbers every 10 yd, hash marks
  - a Tartan shield logo (Scottie dog, red/grey/black) at midfield
  - white team-area boxes on both sidelines between the 30s
  - red 8-lane track with white lane lines
  - a teal/blue-green event apron filling the west D, with throwing circles
  - jump runways and sand pits plus the steeplechase water pit (way/880772878) in the east D
- Field and track are flat at DEM 14.9-15.1. The track's outer edge meets the grass bank below the stands at v ~ -19.

## Meeting the East Campus Garage (next hero)

- The shared edge is v = 0 from (411.95,-131.83) to (507.879,-159.73). This hero fills up to v = 0. The parapet/back
  wall (v -1.3..-0.6, 28.05) is modelled HERE as part of the stands. The deck strip v -0.6..0 is also here, at the
  garage deck height: 27.6 for u < 55.0, then a ramp from 24.51 at u 55.0 to 27.56 at u 99.9. The garage hero should
  start at v = 0 with the same deck heights, and must not model the parapet again.
- The garage stair towers at both ends of the stands (roof 31.7) reach ~1 m south of the garage's OSM outline at the
  west end and ~3 m at the east end (lidar-only cells 405-408,-136 and 508-511,-165). The garage hero models them, so
  this hero's verify cells there clear once both are built.

## Uncertainties

- Press box underside: the lidar can't see below the roof, so the body runs from the rake (21.0) to 30.6. In the
  obliques the box looks enclosed down to the top rows with 2 glass bands. Check it with Street View from the field
  side before detailing.
- The press-box side canopies are open but their supports are unknown.
- The concourse portals at both ends (open or doors) still need checking.
- Scoreboard face content and the mast lamp counts are unverified.
- The front cross-aisle level (17.6) is below the 1.5 m point filter. It comes from the DSM (17.4-18.0 at v -13).

## Scripts (`src/`)

- `massing.py`: builds `GESLING_STADIUM_MASSING`, runs verify against `ref.json` and saves. Re-runnable:
  `"<blender>" -b blender/gesling_stadium.blend --python blender/reference/gesling_stadium/src/massing.py`
- `mask_ref.py`: writes `ref_masked.json` (see "Lidar check" above).
- `lidar_probe.py`: the probes behind every number here (`vprof`, `uprof`, `rake`, `masts`, `box`, `scoreboard`). It
  reads `ref_site.json`, the whole stadium outline way/220799873 + 15 m. Regenerate that file from pipeline/ with
  `uv run python export_reference.py way/220799873 gesling_stadium --pad 15 --out ../blender/reference/gesling_stadium/ref_site.json`.

## Facades (facade pass, `src/facades.py`)

Re-run: `"<blender>" -b blender/gesling_stadium.blend --python blender/reference/gesling_stadium/src/facades.py`. It re-execs
`massing.py` (no verify, no save), rebuilds every child collection of `GESLING_STADIUM` except `_MASSING`, adds box UVs,
verifies against **`ref_masked.json`** and saves.

### Imagery used (reference only, nothing saved)

- Street View user photosphere, Jul 2015, on the south track at (40.44278, -79.94031) = local (440.0, -246.2), headings
  ~45 and ~315. It shows: grey aluminium bench rows on concrete terraces; aisle stairs with a dark vomitory mouth in the
  lower rows at every aisle; a low front wall over the grass bank; the tan precast back wall with pilasters ~3 m apart
  and a darker cap; the 4 N masts standing in it; the press box (below); the maroon east scoreboard with a white
  "Carnegie Mellon" script header over a dark display; white goal posts.
- Google 3D obliques from the massing pass (bank stairs, goal posts, masts).
- Comparison renders (EEVEE, eye 1.6 m over the track) in `renders/`: `sv2015_h45.png` and `sv2015_h314.png` from the
  photosphere spot, `pressbox_field.png` from the field, `overview.png`.

### Changes to the massing (massing.py, documented there)

- `M_Stand` is now the stepped concrete terrace: 12 rows, 0.804 m treads, 0.40 m risers, nosings at centre fit + 0.07
  (`ROW_V`, `ROW_Z`). The aluminium benches (`SEATING_DETAIL`) sit 0.43 m above each tread and top out at centre
  fit + 0.25, which is the bench line the max-DSM sees.
- It is split at the 4 **vomitories** (`M_Stand_Vom1..4`, u 20.5-22.0 / 40.0-41.5 / 59.25-60.75 / 78.85-80.35). The
  lidar has a 1.5 m wide gap with zero returns at each aisle line from the front back to v -9.5. Elsewhere there are
  10-25 returns per 0.5 m. The floor is under the 1.5 m point filter. Each trench runs from the cross-aisle (17.6),
  ramping down to 17.1 at the portal face (row 3 nosing, v -9.49). The portal is a 2.05 m dark mouth into the concourse.

### What is modelled

| collection | content |
|---|---|
| `FACADE_S` | aisle half-steps (0.2 m) on every tread: one 1.5 m aisle above each portal (rows 3-11), two 1.1 m flanking aisles beside the vomitory in rows 0-2 (the lidar shows no bench returns there) and a step up from the cross-aisle; vomitory cheek walls with a sloped top, dark `MAT_Void` portal; a front wall along the cross-aisle (17.6 to 18.05, gaps at the stairs); 6 bank stairs (15 steps to the track at u 2.2, at the 4 aisle lines and at u 97.7); press box skin; `SIGN_1` |
| `SEATING_DETAIL` | 12 rows of aluminium bench planks (0.30 m, seat 0.43 m) on brackets every ~2.4 m, broken at the aisles and behind the press box front (`cm_collide` via `_DETAIL`) |
| `RAIL_DETAIL` | galvanised pipe rails: centre handrail up each aisle, rails on the cheek walls, a guard rail over each portal, a front rail along the cross-aisle, rails on both stair sides, guard rails along both stepped end walls |
| `FACADE_N` | tan precast skin on the back wall (garage parapet) facing the stands, 28 pilasters ~3 m apart (none behind the press box), cap 27.83-28.08 |
| `FACADE_W` | steel doors to the concourse at both stand ends (W: v -7.3..-6.1, E: v -7.0..-5.8; the W door is from Street View 2013, the E door is assumed where the passage way/506453538 meets the east end) |
| press box (`FACADE_S` + `ROOFS`) | tan base to 23.3, tan side piers (0.8 m) and fascia (29.1-30.6); white sill, name and head bands; 2 glass bands of 7 lites (23.45-25.55 and 26.85-28.95; the glass is the massing face 0.16 m back), white mullions and an upper transom; tan sides (the massing had glass all round); white eave fascia and a ridge cap; steel posts at the front corners of the side canopies plus fascias; the flagpole (lidar spike u 42.1, v -1.15, top 37.17, confirmed by a thin pole beside the press box in the photosphere) |
| `MAST_DETAIL` | 4 x 3 floodlights on the field side of each of the 8 heads, plus a catwalk and rail behind each head |
| `SCOREBOARD` | maroon header (1.3 m), bottom strip and side borders on the west face and a maroon back; the display stays the dark massing; `SIGN_2` |
| `FIELD` | 2 white gooseneck goal posts at the lidar crossbar centres (5.64 m crossbars at z 18.0, uprights to 24.0, base post 1.8 m behind the end line) |

Signs: `SIGN_1` "GESLING STADIUM" is the press box's white middle band; the photosphere reads "...STADIUM" clearly.
`SIGN_2` "Carnegie Mellon" is the scoreboard header. The press box's top fascia also carries lettering, but it is
illegible in the photosphere and is not modelled.

### Not modelled here (other systems)

- **Chain-link fence along the track**: `chainlink_fence` is a landscape line type with an alpha-tested mesh
  (src/landscape/lines.ts). It belongs in the stadium landscape spec along with the turf, red track, lane lines and
  markings, not in the hero.
- Team benches and tents on the south sideline (temporary), the commencement stage in the lidar, the east (intramural)
  masts, and the garage stair towers at both stand ends (East Campus Garage hero).

### Lidar check after the facade pass (`hero/verify.json`, masked)

`iou_lidar_tolerant` 0.9734 (massing pass: 0.9732), `roof_residual_median_abs` 0.170 (0.163), `roof_residual_p95_abs`
0.321 (0.25), `cells_model_only_beyond_1m` 0, `cells_lidar_only_beyond_1m` 29 (the same garage stair-tower and tree
cells). The gate passes. One target is still missed: median 0.170 > 0.15. The median and p95 moved because the 10
compared rake cells are now real steps. A verify ray at a cell centre that lands on a tread reads 0.2-0.5 m below the
1 m max-DSM, which keeps the bench tops. The worst cells are rake cells at (498,-161), (421,-144) and (479,-155). The
35 press-box roof cells are unchanged (the slope sampling effect described above).

Stats: 14,168 triangles (massing 1,460; benches 5,708; rails 2,532; masts 1,344). SHADOW 1,456 / 3,000. COLLIDER
12,740 / 16,000. 12 materials (`MAT_PrecastTan`, `MAT_Floodlight` and `MAT_ScoreboardRed` are new; `MAT_WhiteMetal`,
`MAT_WhiteSteel`, `MAT_Void` and `MAT_MetalPanelDark` reuse the shared values).

### Open items for review

- The press box level heights are scaled from one photosphere and are not measured.
- The side-canopy supports are not visible in imagery; the front-corner posts are assumed.
- The bank stairs' exact positions come from Google 3D only (at the ends and the aisle lines).
- The goal posts are white in the 2015 photo; they may have been repainted since.

## Export pass (after REVIEW.md)

The review's high and medium defects (except the landscape follow-up) and the cheap low ones are fixed; see REVIEW.md
"Fixes after review". In short: 16 rows (0.603 m / 0.30 m, `VOM_ROW = 4`), solid tan press-box pylons with tan caps
(`M_PressBox_PylonW/E`), a tan press-box back with a deck door, bank stairs only at the ends and the two centre aisles,
8 lites per press-box band, a tan garage-side parapet skin, north mast poles from 27.2, and the campus gateway
(`GESLING_STADIUM_GATE`, u 47.6-52.7 at v -103.0, opposite the press box). The scope notes above about 12 rows,
open canopies and 6 bank stairs are superseded.
