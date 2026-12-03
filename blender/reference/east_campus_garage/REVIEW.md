# East Campus Garage: independent fidelity review

Reviewer pass 3, 2026-12-02. I reviewed the model and changed nothing in it. The .blend was never saved: every probe
and render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts, all in `renders/review/`:
`audit.py` (object bounds in frame G, bottoms against the DEM, massing closure, unsupported bottoms, coplanar scan,
overlaps; output in `audit.txt`), `multi.py` (renders; it appends `GESLING_STADIUM` from `blender/gesling_stadium.blend`
in memory so the shared edge can be judged) and `stripes.py` (stall stripes against the deck surface). Every render and
the Chrome session held a `render-lock.mjs` slot (owner `east_campus_garage`).

Frame G as in NOTES.md: origin (411.95, -131.83), -16.216 deg; `x = 411.95 + 0.96021 u + 0.27929 v`,
`y = -131.83 - 0.27929 u + 0.96021 v`. u runs ESE along the garage, v = 0 is the shared edge with the grandstand,
v 31-34.2 is the Forbes face. Model: `EAST_CAMPUS_GARAGE` in `blender/east_campus_garage.blend` (32 mesh objects,
19,832 tris, 11 materials, 3 signs), built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify east_campus_garage --ref blender/reference/east_campus_garage/ref_masked.json` and
  `hero.mjs stats east_campus_garage`, both re-run with results identical to the facade pass.
- `renders/review/audit.py` and `stripes.py` (see above).
- WORKBENCH renders in `renders/review/`, all with the stadium appended: `top`; 8 obliques `obl000`..`obl315`
  (140 m out, 95 m up; the number is the world heading the camera looks toward); eye level `e_forbes_mid`,
  `e_forbes_w`, `e_forbes_e`, `e_forbes_close`, `e_ne_corner`, `e_west_drive`, `e_west_sw`, `e_sw_lawn`, `e_se_trees`,
  `e_east_beeler`; on the deck `e_deck_w`, `e_deck_ramp`, `e_ramp_up`, `e_ramp_down`, `e_deck_stands`; from the field
  `e_field_garage`, `e_tower_w_field`, `e_tower_e_field`.
- Google Maps, viewed only, nothing saved or traced:
  - Satellite top-down, and Google 3D obliques from the north (heading 196, over Forbes), from the field (heading 16),
    from the east over Beeler St (heading 286; this one shows the whole ramp) and from the SW (heading 40; the west
    block's south face and the W tower).
  - Street View Nov 2024 at 5087 Forbes Ave (the same pano the facade pass used), Street View Nov 2020 at the west end
    (looking ESE at the west face), and the user photo "East Garage - East Entrance" at Forbes / Beeler (the NE corner).

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Masked verify: tolerant IoU 0.9615 (gate ok; target 0.97 missed only on tree crowns and street furniture, see below), roof median 0.042 / p95 0.097, 0 model-only cells, deck heightfield and ramp plane lidar-fit to a few cm. The three-block plan, the 3.2 m Forbes jogs and the two stair towers match the satellite and Google 3D. |
| Massing | 4 | Blocks, jogs, towers, roof ramp and its barrier walls are right. But the ramp's low end runs into a solid brick wall where the real ramp drops under the roof slab into level 3 (defect 1). |
| Forbes face | 4 | The pilaster rhythm, stepped cast-stone caps above the parapet, white frieze, sconces, sill, brick base with basement windows only where the walk drops, and the two-bay NE entrance with beam, column, bollards and the DO NOT ENTER banner all match Street View and the NE photo. The screens have green frames and 8 rows; Street View shows white frames and about 11 rows, and the wide bay is built differently (defect 5). |
| West face | 2 | Two white-framed 3-panel screens and the solid SW corner with its door are right. But the north bay is modelled as an open double vehicle entrance, and in Street View it is a closed white-clad booth with a row of small windows and a door (defect 2). The blue "P" sign is a Google Maps place marker, not a real sign (defect 3). |
| East face | 4 | Corner piers, two white-framed screens, the SE doors and the grilled window are right. The screens' grid and the lower part of the south screen differ from Google 3D (defect 6). |
| South faces & towers | 4 | The end blocks' pier rhythm, the open top-level slots with rails, the small L2 openings and the L1 panels match Google 3D (h40) and the 2013 notes. The towers' height and plan are lidar-fit. The stair-head windows are only approximate (defect 7). |
| Roof deck | 3 | Light poles at the lidar positions, piers, coping and rail are good. The stall stripes are white, but Google 3D and the satellite show yellow stripes on a warm tan deck, plus white direction arrows and lane loops (defect 4). The ramp's dead end (defect 1) is on the deck too. |
| Meeting Gesling Stadium | 4 | The edge at v = 0 is clean: no parapet on this side, deck and ramp heights agree with the stadium's deck strip to within 0.08 m (24.52 vs 24.51 at u 55; 27.49 vs 27.57 at u 99.9), the towers butt onto the stand end walls, and the stand back wall, press box and masts read correctly from the deck (`e_deck_ramp`, `obl180`). The one mismatch is the stadium's 0.8 m strip step at u 55.0 against the ramp edge at 54.2 (defect 8, stadium side). |
| Ground contact | 5 | No floating or buried doors: facade parts start 0.3-0.5 m under the DEM, doors 0.0-0.05 m into grade, tower landings at grade. The only downward faces with air under them are cap and sill overhangs, the canopy and the banner, all intended. |
| Model quality (web) | 4 | 19,832 / 60k tris; SHADOW 342 / 3,000; COLLIDER 10,290 / 16,000; 11 materials; no glass (correct: the screens are open grilles, `MAT_Void` behind); all 20 massing volumes closed with positive volume; detail collections `cm_collide = 0`; three `SIGN_` panels with `text`. Coplanar pairs are hidden or very small (defect 9). |

## Lidar metrics

`hero.mjs verify east_campus_garage --ref .../ref_masked.json`, re-run 2026-12-02, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.042 m | <= 0.15 ok |
| roof_residual_p95_abs | 0.097 m | <= 1.0 ok |
| roof_bias_median | -0.042 m | |
| iou_lidar_tolerant | 0.9615 | gate 0.95 ok; target 0.97 missed |
| iou_lidar (raw) / iou_osm | 0.934 / 0.9617 | |
| cells lidar-only > 1 m | 276 | trees and street furniture (below) |
| cells model-only > 1 m | 0 | ok |
| model_max_z | 32.45 | pole heads (DSM max in the footprint 35.99 = tree crowns) |

The missed IoU target is explained, and I agree with the NOTES. The lidar-only sample cells (515..541, -169..-177;
366, -128; 375..390, -90..-93; 432, -99; 493, -114) are the crowns of t2010 / t2008 / t2006 / t2005 along the east
block's south face, the trees off the west block's south face and the west drive, and the young street trees and lamp
posts on Forbes. Google 3D shows all of them as trees. None is a flat structure top. The worst residual cells (DSM
28.9-29.3 over a 27.2-27.5 deck, 26.2 over the 24.5 ramp) are parked cars, and Google 3D shows cars at those spots.
Masking the grandstand outline (`ref_masked.json`) is fair: gesling_stadium masks the garage the same way.

## Prioritized defects

### HIGH

**1. The roof ramp dead-ends at a solid brick wall. It should drop under the roof slab into level 3.**
- **Where:** the face of `M_Deck_M1` at u 54.2, v 0.0..14.1, from the ramp surface (24.47 at v 0, 24.10 at v 14.1, from
  the `M_Ramp` plane `z = 20.876 + 0.06625 u - 0.02619 v`) up to the deck (27.4), with `M_RampWall_W` (u 53.9-54.2,
  top 28.1) above it. World corners ≈ (464.0, -147.0) and (467.9, -133.4). It is `MAT_BuffBrick`, lit tan.
  Renders: `e_ramp_down.png`, `obl270.png`.
- **Evidence:**
  - Google 3D from the east (heading 286) looks straight down the ramp: at its far, low end there is a full-width dark
    band under the roof slab edge, which is the opening into level 3. Google 3D from the field (heading 16) shows the
    same dark band at the ramp's west end.
  - Geometry: the ramp's low end is 24.35-24.45, which is the level-3 floor (NOTES "Levels"), and the roof deck
    continues west of u 54.2 at 27.4. A ramp that ends at its own floor level must run on into that floor. As built,
    the ramp leads cars into a wall.
- **Fix** (`massing.py` or `facades.py`):
  - Minimum: a `MAT_Void` quad 0.01 m proud of the u = 54.2 face (outward +u), v 0.3..13.8, from the ramp surface to the
    slab soffit at ~26.75, plus a `MAT_Concrete` spandrel / slab edge 26.75..27.4 (0.1 m proud) and a 0.3 m concrete
    soffit lip. Put the quad in `_GRILLE_DETAIL` (`cm_collide = 0`).
  - Better: split `M_Deck_M1` so that a real recess, about 4 m deep, opens into level 3: u 50.2-54.2, v 0.3-13.8, floor
    continuing the ramp plane, `MAT_Concrete` soffit at 26.75, `MAT_Void` back face, plus one or two 0.6 m concrete
    columns. Keep the massing top unchanged so verify does not move. Check that the deck stripes and the
    `M_RampWall_W` lip still sit on solid geometry.

### MEDIUM

**2. West face, north bay: modelled as an open double vehicle entrance. It is a closed white booth or lobby.**
- **Where:** `F_West_entrance_piers` and `F_Grilles_openings_detail` at the west face (u -42.7), v 18.8-26.9, from grade
  (~18.2) to 21.25: the `MAT_Void` opening, the white gate frame, the lane divider post at v 22.85, the header, the
  1.4 m white canopy (21.67-21.87) and the 1.4 m concrete apron. Render: `e_west_drive.png`. World ≈ (376.2, -101.9)
  to (378.5, -94.1).
- **Evidence:** Street View Nov 2020 at the west end (heading 120): under the north 3-panel screen there is a white
  metal-clad wall with a white fascia band, a ribbon of about five small square windows high up, and a dark
  pedestrian door at its south end with a small sign. There is no drive opening and no canopy depth. The road on that
  side curves in under the south screen, and that is the vehicle way in (the dark opening with yellow bollards,
  already modelled at v 4.1-10.2).
- **Fix** (`facades.py`, "vehicle entrance (north)"):
  - Replace the `MAT_Void` quad with a `MAT_WhiteMetal` wall (box, d 0..0.06) over v 18.8-26.9, grade..21.25.
  - Add 5 small dark windows (`MAT_Void` quads 0.9 x 0.6 m, 0.07 proud, 20.2-20.8) spaced across v 20.3-26.5, and a
    dark steel door (`MAT_MetalPanelDark`, 1.0 x 2.2 m) at v 19.0-20.0.
  - Remove the lane divider post and the gate posts, cut the canopy depth from 1.4 to ~0.3 m (a white fascia band), and
    drop the concrete apron.
  - Optionally move the white header and frame to the south opening (v 4.1-10.2), which is the real entrance.

**3. `SIGN_1` "P" is a Google Maps place marker, not a sign on the building.**
- **Where:** `SIGN_1` (`EAST_CAMPUS_GARAGE_FACADE_W`, `MAT_SignBlue`), u -42.77..-42.75, v 13.9-14.7, z 21.0-21.8, on
  the pier between the two west screens. World ≈ (374.9, -106.2).
- **Evidence:** Street View Nov 2020: the blue disc with a white "P" and a white ring floats over that pier, and it is
  the same marker Maps draws for "East Campus Garage" and other places (identical markers appear over the deck in the
  Google 3D views). Zoomed in, the wall behind it is plain brick. The only real signage there is a small sign at the
  booth door (defect 2).
- **Fix:** delete the `sign("SIGN_1", ...)` call in `facades.py`. If a sign is wanted, add a small panel at the booth
  door (v ~20.2, z grade+1.4..+1.9) with text `(door sign)` (a note, not drawn), since the wording is not legible.
  Drop `MAT_SignBlue` if nothing else uses it.

**4. Roof deck: the stall stripes are white, and the real ones are yellow. The deck itself reads warm tan, not grey.**
- **Where:** the 152 stripes in `F_Roof_poles_striping_detail` (`MAT_WhiteMetal`), and the deck tops of `M_Deck_*` /
  `M_Ramp` (`MAT_Concrete` 0.62/0.60/0.56). Renders: `top.png`, `obl000.png`, `obl180.png`.
- **Evidence:** in the satellite and in all Google 3D obliques, the stall lines are yellow dashes. White marks only the
  direction arrows (pairs along the aisles: north row near u 20-30 and u 60-80, centre aisle at u ~45-50 by the press
  box), long lane lines along u, and rounded lane loops at both end blocks. The deck surface is a warm tan, clearly
  warmer than the grey stands next to it in the same image.
- **Fix:**
  - Stripes to `MAT_SafetyYellow` (or a new shared `MAT_LineYellow`).
  - Give the top faces of the deck and ramp a separate warmer material, e.g. `MAT_ParkingDeck` (≈ 0.70/0.64/0.52).
    Only the top faces, so the stadium's `MAT_Concrete` is not affected.
  - Optional: white arrow pairs and one white lane line along each aisle, draped like the stripes (`cm_collide = 0`).

**5. Forbes screens: green frames and 8 rows. Street View shows white frames, about 11 rows, and a different wide bay.**
- **Where:** `screen()` calls from `forbes()` (`frame=GREEN`, `rows=8`) in `F_Grilles_openings_detail`, every Forbes
  bay; the wide bay `WIDE_BAY` (u 46.4-54.1) with three 3-column screens split by 0.2 m brick strips in
  `F_Forbes_pilasters_sills`. Renders: `e_forbes_mid.png`, `e_forbes_close.png`; facade pass `fac_forbes2.png`.
- **Evidence:** Street View Nov 2024 at 5087 Forbes, zoomed in:
  - Each screen has a light / white perimeter frame (the same white as the frieze) with the dark-green 3-column grid
    inside.
  - About 11 rows of cells from the sill to the frieze (~0.47 m each).
  - The wide bay is three screens of 2 columns each, separated by white mullion strips, not brick.
  - Pilaster caps, frieze and sconces match.
  - Behind the grid it is uniformly dark (louvred or shaded), and no slab edge shows, so keeping `MAT_Void` with no
    level-3 slab is right.
- **Fix:** `forbes()` calls `screen(..., frame=WHITE, rows=11)`. In the wide bay use `cols=2` and replace the two brick
  strips with `MAT_WhiteMetal` mullions 0.2 m wide (d 0..0.14). Triangles go up by about 2k.

### LOW

**6. East face screens: 4-column grid with a mid transom, and both screens reach down to level 1.**
- **Where:** `E_SCR` screens on `F_E` (u 143.2), v 4.1-14.3 and 17.3-27.5, 22.05-27.2, `cols=3, rows=8`; the separate
  lower screen at v 17.6-27.2, 19.0-21.55 exists only under the north screen. Render: `e_east_beeler.png`.
- **Evidence:** Google 3D from the east (heading 286): both screens are tall, run from about level 1 (~19.3) to the
  frieze, and show 4 columns of large panes with one heavy transom near mid-height. Between them, at about v 14.4-16.2,
  there is a narrow dark full-height slot.
- **Fix:** both screens 19.3-27.2 with `cols=4`, a 0.2 m white transom at ~22.0, `rows=4`. Add a 1.2 m `MAT_Void` slot
  with a grille at v 14.6-15.8 from ~19.3 to 27.0. Narrow the pier strips there to fit.

**7. Stair towers: the stair-head windows are approximate.**
- **Where:** `F_Towers_doors_coping` and the tower screens in `F_Grilles_openings_detail`: on `M_Tower_W` (u -9..0,
  v -5.6..2.0) a 2-column grille strip on the field face 21.0-30.6, a deck door and one small window on the north face.
- **Evidence:** Google 3D (heading 40, from the SW): the W tower has a row of about 3 small dark windows high on its
  west face (above the deck, ~29.5-30.5). On the field face there is one tall window around the deck level and the door
  at grade, not a strip that runs 9.6 m up. The mesh is soft, so this needs a closer check.
- **Fix:** look at Street View from the west block's south lawn first. If confirmed, shorten the field-face strip to
  ~24-28.5 and add 3 `MAT_Void` windows (0.8 x 0.8 m) at 29.6-30.4 on the tower faces that look over the deck (W tower:
  west face u -9.0; E tower: east face u 109.75).

**8. Stadium deck strip steps at u 55.0. The ramp edge is at 54.2 (coordination: gesling_stadium, not this lane).**
- **Where:** `M_DeckStrip_W` / `M_DeckStrip_E` in `blender/reference/gesling_stadium/src/massing.py` (`55.0`), v -0.6..0,
  u 54.2-55.0, top 27.6 against this hero's ramp at 24.47. World ≈ (464.0, -146.96) to (464.8, -147.2).
- **Evidence:** `audit.txt` bounds, `e_ramp_down.png`. This leaves a 0.6 x 0.8 m post, 3.1 m tall, at the corner of the
  ramp. The NOTES flag the same thing.
- **Fix:** at the integrate step (or in a gesling_stadium follow-up) change `55.0` -> `54.2` in both deck strips and in
  `RAMP` (24.51 at 54.2). Then re-export gesling_stadium. Not this lane's file.

**9. Small z-fight risks.**
- The stall stripes sit 6.6 mm (min, `stripes.py`; p5 13 mm) above the deck. Over a 186 m deck seen from a distance,
  that can flicker on web depth buffers. Lift them to +0.025.
- The cast-stone cap steps and the white frieze share the plane z 27.70 over 0.04 x 0.08 m at the pilaster sides
  (`F_Forbes_pilasters_sills`). Start the frieze at 27.69.
- The parapet copings in `F_Roof_coping_pole_bases` share their tops (28.08) with `M_Parapet_*`, and the coping covers
  it. Skip the massing parapets' top faces or raise the coping to 28.10.

**10. Open question, no change requested: the west face's north 3-panel screen may be glazing.**
- In Street View Nov 2020 its panes read lighter green and reflective, with a horizontal line behind them at about
  mid-height. That would fit a glazed stair or elevator lobby above the white booth (defect 2). The Forbes and south
  screens are clearly open grilles. If a closer view confirms glass, give that screen a `*Glass*` material.

## Notes for the export / integrate lanes

- Run verify with `--ref blender/reference/east_campus_garage/ref_masked.json`. Plain `ref.json` fails on the
  grandstand cells only.
- `tree_hero_clash.py --hero east_campus_garage` needs the manifest and glb, so it was not run here. Expect clashes from
  t2010 / t2008 / t2006 / t2005 (east block south face) and t2028 / t2023 (west block south face). They are real trees:
  shrink `r` instead of removing them.
- Defect 1's recess changes the collider only if the massing is split. If it is, check that the ramp is still walkable
  into the recess (`cmusim.player.update` walk) and that SHADOW stays one opaque mesh.
- The procedural building to hide is way/27574237. The grandstand way/220799870 belongs to gesling_stadium.

## Fixes after review

Export pass, 2026-12-02. All fixes are scripted in `src/massing.py` + `src/facades.py` (re-run `facades.py`, which
re-execs `massing.py`); the previous versions are kept as `src/*_prefix.py.bak`. Check renders (WORKBENCH, stadium
appended, `render-lock.mjs` held) are in `renders/fix/`: `e_ramp_down`, `e_west_drive`, `e_forbes_close`,
`e_forbes_mid`, `e_east_beeler`, `obl270`.

| # | Severity | Status | What changed |
|---|---|---|---|
| 1 | high | fixed (the "better" variant) | `M_Deck_M1` split at u 50.2 (`M_Deck_M1` u 0-50.2, `M_Deck_M1N` u 50.2-54.2 v 13.8-34.2). New `M_Recess_Slab` (u 50.2-54.2, v 0.3-13.8, lidar deck top, concrete soffit at 26.75), `M_Recess_Floor` (continues the ramp plane at u 54.2, 24.46 -> 24.11), `M_Recess_Pier` (v 0-0.3). `M_RampWall_W` now stands on the slab (base 27.0). Facades: `MAT_Void` back face at u 50.2, concrete side walls, concrete spandrel 26.45-27.4 on the ramp face, a 0.3 m soffit lip and two 0.6 m columns (`F_Ramp_recess`). Roof top unchanged, so verify did not move. |
| 2 | medium | fixed | North bay of the west face is a white-clad booth (`MAT_WhiteMetal`, d 0-0.06) with 5 `MAT_Void` windows 0.9 x 0.6 at 20.2-20.8 (white sills) and a dark steel door at v 19.0-20.0. Gate posts, lane post, apron removed; the canopy is now a 0.35 m white fascia band. |
| 3 | medium | fixed | The "P" sign is gone and `MAT_SignBlue` is removed. `SIGN_1` is now a small note panel `(door sign)` over the booth door (not drawn). |
| 4 | medium | fixed | Stall stripes are `MAT_SafetyYellow`. Deck, ramp, recess and pier top faces use the new `MAT_ParkingDeck` (0.70/0.64/0.52); `MAT_Concrete` is unchanged (soffits, tower roofs, stadium). Arrows / lane lines not added. |
| 5 | medium | fixed | `forbes()` screens: `frame=WHITE, rows=11`. Wide bay: three `cols=2` screens split by 0.2 m `MAT_WhiteMetal` mullions. |
| 6 | low | fixed | East screens 19.3-27.2, `cols=4, rows=4`, white transom 21.92-22.12, sills at 19.12-19.3; the separate L1 screen is gone; a 1.2 m slot (v 14.6-15.8, 19.3-27.0, white frame, 12 bars) between them; the piers there are now a 0.3 m strip at v 14.45 and the 1.2 m pier at v 16.55. |
| 7 | low | not changed | Needs a closer Street View check first (the review says so); left for a follow-up. |
| 8 | low | not this lane | gesling_stadium file; noted in the manifest `note` for the integrate step (55.0 -> 54.2). |
| 9 | low | fixed | Stripes lifted to +0.025 m; frieze top 27.69 (caps start 27.70); parapet coping top 28.10 (parapet 28.08). |
| 10 | low | not changed | Open question only. |

Verify after the fixes (`hero.mjs verify --ref ref_masked.json`): tolerant IoU 0.9613 (gate ok, target 0.97 missed on
trees / street furniture as before), roof median 0.042 m, p95 0.098 m, 0 model-only cells, 277 lidar-only cells.
`hero.mjs stats`: 21,412 triangles, 11 materials, no glass, SHADOW 392 / 3,000, COLLIDER 10,284 / 16,000 (no
collapse). Pack (`--glass-id`): `public/models/east_campus_garage.glb` 586.8 kB, 8 meshes / 10 primitives, 21,376
tris, 10 materials, `ok: true`.

`tree_hero_clash.py --hero east_campus_garage` (read-only, no `--fix`; this lane may not edit `data/tree_overrides.json`):
4 unresolved clashes, all for the integrate step: t2005, t2008, t2010 (crown-graze, east block south face, real trees:
shrink `r`) and t2037 at (374, -127) (crown-deep, trunk 0.46 m off the west block's south face, r 1.2: a return off the
wall or a sapling against it; remove or shrink).
