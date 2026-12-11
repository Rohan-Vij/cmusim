# 205 S. Craig St. (OSM way/172944549), `craig_205`: massing notes

CMU building (campus map code 2SC), ~146 m2 footprint (OSM), ~12 m tall. OSM tags: building=house, addr 205 South
Craig Street. East side of S. Craig St between Fifth Ave and Forbes Ave: the street front faces west. 203 S. Craig
(craig_203, the yellow-sided twin with the decorated front gable, modelled by another lane) is the next house north
across a narrow gap; 207 S. Craig (Crepes Parisiennes, a 3-storey flat-roofed brick row, roof 16.4) is attached on
the south. 207 is private: it stays procedural, don't hide it.

The building is an old 2.5-storey house (dark red brick, grey slate roof) with a two-storey flat-roofed storefront
addition that fills the front yard to the sidewalk.

Massing: `src/massing.py` (re-runnable, saves the .blend, runs the lidar check). Probes, all read-only:
- `src/grid.py`: height grids in G. Usage: `python src/grid.py min|max|med|rng|n cell u0 u1 v0 v1 [zlo zhi]`.
- `src/prof.py`: profile along one axis inside a strip. Usage: `python src/prof.py u|v lo hi bin s0 s1 [zlo zhi]`.
- `src/fit.py`: plane fits (`fit`, `fit3`, `inter` are importable).
- `src/cross.py`: the cross-gable returns above the main planes.
- `src/stacks.py`: returns above / below the modelled envelope (chimneys, vents, misfits).
- `src/audit.py`: run in Blender. Classifies the verify check's lidar-only cells by owner (writes `src/_audit.json`),
  then does a raw-point roof check against the model.
- `src/_pts.npy`: the lidar points from ref.json.

## Frame

- World: X east, Y north, Z = NAVD88 - 272 m. DEM ring 1.5 m out: 6.20-6.74 (sidewalk ~6.6). `Z_BASE` 5.90.
- Grid G = world rotated +4.957 deg CCW (the OSM outline's long edges):
  - `u = x cos + y sin`, `v = -x sin + y cos`
  - `x = u cos - v sin`, `y = u sin + v cos`
  - +u = east (rear), -u = the S. Craig St front, +v = north (203). All tables below are in G.
- OSM outline in G: u -265.56..-245.63, v 145.90..153.21. Its W edge is 0.6 m inside the addition's measured
  street face (-266.15); its E edge matches the rear gutter (-245.65); S edge 145.90 is between the S gutter (145.70)
  and the main S wall; N edge 153.21 matches the addition's N railing (153.0-153.15).
- 203's outline starts at v 154.15; 207's (Crepes) N edge is v 145.23-145.27.

## Measured (USGS 3DEP 2024 lidar, 19,894 returns in ref.json)

| Part | Plane / edge | Returns, fit |
|---|---|---|
| main S slope | z = -154.122 + 1.1557 v (u -257..-255.5) / -148.345 + 1.1155 v (u -250..-248), 48-49 deg | 35 / 43, med abs res 0.03 |
| main N slope | z = 192.633 - 1.1631 v / 190.934 - 1.1508 v, 49 deg | 48 / 55, 0.03 |
| main ridge | v 149.50; planes meet at 18.69, raw ridge returns 18.45-18.58 (rounded cap): set 18.60 | |
| S eave | 49 deg plane ends at v 146.22 (z 14.88); a flat box gutter 14.80-14.94 out to v 145.70; gap; 207's parapet 16.4-16.6 from v 145.25 | prof.py |
| N eave | on-plane returns to v 152.6 (z 14.97); gap 152.6-153.0 with returns down to z 9.4; 203's eave 14.77 at v 153.0 | prof.py |
| E (rear) hip | z = -268.118 - 1.1494 u (49 deg); eave (14.88) u -246.21, ridge end u -249.45; box gutter 14.74-14.88 to u -245.65 | 30, 0.027 |
| W (front) hip, S half | z = 270.721 + 0.9833 u (44.5 deg); eave u -260.18, ridge end -256.40 | 18, 0.024 |
| front gable, N half | N slope z = 191.739 - 1.1573 v (= the main N plane), S slope z = -148.563 + 1.1034 v (48 deg) -> ridge v 150.53, z 17.41-17.53 (raw 17.40-17.47); gable face u -261.0 | 60 / 22, 0.044 / 0.059 |
| S cross gable | ridge along v at u -252.15, z 17.45-17.50; ~45 deg sides (16.0 at u -253.5, 15.6 at -250.25); full height at v 146.0 (gable face on the S eave line) | grid.py |
| N cross gable | ridge along v at u -252.75, z 17.60-17.73; ~45 deg sides (16.1 at u -254.5, 15.3-15.6 at -250.5); continues over the gap into 203's roof to v 155.5 | grid.py |
| addition roof | z = 6.090 - 0.0319 u - 0.0025 v (14.17 at the street, 14.07 at the house), flat | 235, 0.010 |
| addition edges | W railing/coping 14.69-14.90 at u -266.1..-265.75; S railing 14.84-14.94 at v 145.5-145.9; N railing 14.9-15.3 at v 153.0-153.1 | prof.py |
| sign canopy | a ledge at z 10.0-10.1, u -266.25..-265.75, v 145.8-148.5 (the S entrance canopy with the CMU sign) | grid.py |

No chimney on 205 (stacks.py: nothing > 0.4 m above the envelope except one return at u -255.5, v 151, z 18.33,
1.2 m above the N slope: a vent pipe or antenna). The cloud of returns 0.5-5 m above the rear hip (u -247.5..-245.5,
v 145.5-150) is the crown of the big tree behind the house (z up to 22.6); it hangs over the hip's S half.

## Objects (collection `CRAIG_205_MASSING`, 15 meshes, 196 triangles; the facades pass split M_Addition for the entrance recess)

| Object | Extent (G) | z | Notes |
|---|---|---|---|
| M_Addition | u -266.15..-260.12, v 145.55..153.15 | 5.90 .. 14.17/14.07 | storefront addition, roof falls 0.1 m to the house; MAT_BuffBrick + MAT_RoofMembrane top |
| M_Addition_FrontN / _FrontS / _EntryHead | u -266.15..-265.50; v 148.60..153.15 / 145.55..146.40 / 146.40..148.60 | 5.90 (head 10.00) .. 14.16 | street strip in front of the door plane: storefront part, S pier, head over the recessed entrance (M_Addition itself now starts at u -265.50) |
| M_Addition_CopingW/S/N | 0.30 m bands on the W, S, N edges | to 14.32 | dark cornice / coping (MAT_TrimDark); the railing above it is facade detail |
| M_Main_Walls | u -260.13..-245.95, v 145.95..152.35 | 5.90 .. 14.62 | dark red brick (MAT_BrickRed); walls 0.25-0.3 m inside the eaves (no wall returns) |
| M_FrontGable_Wall | u -261.00..-260.12, v 148.39..152.35 | 14.02 .. 14.62 | the front gable's wall over the addition roof (its lower part is inside the addition) |
| M_Main_Roof | eaves u -260.18..-246.21, v 146.22..152.65; ridge u -256.40..-249.45 at v 149.50 | 14.62 .. 18.60 | hip roof, closed, soffit 14.62, fascia to 14.88 (S) / 14.96 (N); MAT_Slate + MAT_TrimWhite |
| M_Eave_S | u -260.18..-245.65, v 145.70..146.24 | 14.62 .. 14.88 | S box gutter / eave |
| M_Eave_E | u -246.23..-245.65, v 146.24..152.65 | 14.62 .. 14.88 | rear box gutter / eave |
| M_FrontGable_Roof | u -261.08 (rake)..-256.50 (buried), v 148.14..152.65 | 14.62 .. 17.41 | ridge v 150.53; W gable end above the addition roof |
| M_CrossGable_S | u -254.77..-249.53, v 145.72..149.50 | 14.62 .. 17.50 | ridge u -252.15; S gable face on the S eave line |
| M_CrossGable_N | u -255.57..-249.93, v 149.50..152.85 | 14.62 .. 17.70 | ridge u -252.75; N gable face at the middle of the gap to 203 |

World coordinates of key points: addition street face centre (-278.06, 125.79); addition SW corner (-277.73, 122.01),
NW corner (-278.39, 129.58); main SE corner (-257.64, 124.15), NE corner (-258.19, 130.53); front-gable apex
(-273.03, 127.41, z 17.41); S cross-gable face centre (-263.80, 123.39); N cross-gable face centre (-265.01, 130.44);
entrance canopy (-277.72, 123.57, z 10.1).

## Facade notes (Street View Sep 2026, Google 3D)

- Addition street (W) face, u -266.15, v 145.55-153.15:
  - Ground floor, ~6.6-10.1: buff / tan brick. A big storefront window (a 4 x 4 grid of glass panes in a light
    frame) fills the N two-thirds. The S third is a recessed entrance: a red-painted reveal, a glass door marked "205",
    and a dark canopy / sign band at z ~10.1 projecting ~0.3 m.
  - The canopy carries the sign "Carnegie Mellon University" in white serif lettering on the dark fascia: make it a
    `SIGN_1` panel with text "Carnegie Mellon University". The address "205" is on the door glass.
  - Accessible ramp with a metal handrail along the sidewalk in front of the window. "No parking" signs on a post at
    the kerb (street furniture, not the building).
  - Upper floor, ~10.1-13.8: red vertical-board cladding (metal or wood, reddish crimson) on the street face, with a
    wide ribbon window (4 lights, dark frames) centred over the storefront. The buff brick returns as a pier at the S
    end (the corner pier rises the full height next to 207).
  - Top: a dark cornice / coping band (~13.8-14.3) and, on the roof edge, a metal railing ~0.6 m high with a row of
    coloured diamond-shaped glass panels (blue, red, orange, yellow, green, teal ...), top ~14.85. The railing returns
    along the N and S edges (lidar 14.84-15.3 on both).
- Addition N side (faces the gap and 203's front yard): plain buff brick, one small upper window near the street, the
  red cladding wraps only ~0.3 m round the NW corner.
- Main house walls: dark red brick (seen in the gap and above the addition). Two storeys over a raised basement (like
  the 203 twin: steps up to a raised first floor). Floor levels about 7.4 (first), 10.9 (second), 14.4 (attic); the
  eave line is at 14.88. Windows: tall 1-over-1 sashes with stone or painted lintels (from the twin; not visible on
  205's own walls except in the gap). The S wall is almost hidden by 207 (attached below its 16.4 roof up to the eave).
- Roof: grey slate, white trim (fascias, rake boards). The front gable (N half of the street end, apex 17.41) has a
  white-trimmed attic window centred in its gable triangle (Google 3D, from the W). The two cross gables have a gable
  face on the S and N walls; each likely has an attic window (not legible in the imagery).
- Rear (E) face: hidden by the big rear tree in every view; brick, assume two rows of windows.

## Uncertainties

- Walls: no wall returns anywhere (attached / narrow gaps). The main walls are set 0.25-0.3 m inside the measured
  eaves; the addition faces are at the measured railing / coping edges.
- The S cross gable and N cross gable are offset 0.6 m in u; that matches both the lidar ridges and the Google
  top-down, but each ridge rests on few returns (10-15 per 0.5 m bin).
- The N cross gable continues over the gap into 203's roof (to v 155.5). This model stops at v 152.85, the middle of
  the gap; 203's lane should model the rest so the two meet there.
- The front gable's W face at u -261.0 is 0.85 m W of the main W wall (u -260.13); the lidar shows the gable to
  u -261.0 and the addition roof from u -261.33, so the gable face overhangs a little or sits on a bay; the facade
  pass can keep it a plain wall.
- Roof colour of the addition is not visible (dark in Google 3D); white membrane assumed.

## Lidar check (`node scripts/hero.mjs verify craig_205`)

- roof_residual_median_abs 0.043 m, p95 0.121 m (10 flat cells: the addition roof and the ridge), bias -0.002.
- cells_model_only_beyond_1m 0. iou_osm 0.884.
- iou_lidar_tolerant 0.418: the gate and the target are missed. All 277 lidar-only cells are other structures
  inside the ~6 m check buffer (`src/audit.py`, `src/_audit.json`):
  - 207 S. Craig / Crepes Parisiennes way/173057615 (104 inside its outline, 11 just outside);
  - 203 S. Craig way/172658859 (70 inside, 19 just outside);
  - the big tree behind the house (u -244..-239.7, z 17-22.6), and on the street side S. Craig utility poles, wires
    and the street lamp (u -270..-267, z 8.6-20.8): 73;
  - none inside 205's own outline.
  So the neighbour/tree-masked tolerant IoU is 1.0. Export needs `--accept-iou` with that reason, like
  craig_311 / craig_317_319 / craig_407.
- Raw-point roof check (`src/audit.py`, every return over the model): 1,437 returns, 63 more than 1.5 m above (the
  rear tree crown); the rest median |res| 0.105 m, p95 0.63 m. The misfits > 0.6 m are the addition's railing
  (0.6-1.0 above the coping, facade detail), the rear tree's lower crown over the E hip, and one vent return.

## Facades (`src/facades.py`, re-runnable; re-execs massing.py first)

Evidence: Street View Sep 2026, three panos (all reference only, nothing saved):
- B6uiMNLp1wo66XhBBuBy5g, in front of 200 S Craig, heading 85: the addition head-on (69 px/m at the storefront).
- 5UmyRvj9aM2WVCXVyCvElA, in front of 201 S Craig, heading 130: the addition's N side and the house's N wall in the gap.
- KVnCdWYCXabL7d6R5pYEtA, 209 S Craig, heading 40: 207 hides the addition's S side and the house's S wall completely.

Plus the massing pass's Google 3D notes for the front gable. Render matches (EEVEE, `renders/facades/`, eye 1.6 m over the
DEM): `sv1_head_on_far.png`, `sv2_nw.png`, `sv3_sw.png`, `entry_close.png`, `overview_nw_high.png`.

Street (W) face of the addition, s = 153.15 - v:
- **N pier:** buff brick, s 0..0.55.
- **Storefront:** a 4 x 4 window, s 0.55..4.55 (v 152.60..148.60), sill 6.95, head 10.00. Silver frames (MAT_MullionSilver)
  over a buff-brick base.
- **Entrance recess:** s 4.55..6.75 (v 148.60..146.40), 0.65 m deep. This is a real notch in the massing; the lidar
  canopy / recess-head returns at z 10.0-10.1 run back to u -265.50. Red reveals. On the door plane: a 3-light
  sidelight, then a red panel with `SIGN_2` "205", then a glass door (head 8.82) in a dark red frame with a transom.
  The floor and landing are at 6.62.
- **Canopy:** dark, z 9.82..9.98, projecting 0.30 m to u -266.55. A fascia (9.78..10.16) carries `SIGN_1`
  "Carnegie Mellon University". There is a downlight at the S pier.
- **S pier:** buff brick, s 6.75..7.60, full height to the cornice.
- **Upper storey:** red vertical-board cladding (MAT_CladdingRed, battens every 0.25 m), z 10.05..13.75. A ribbon
  window at s 0.82..5.68 (v 152.33..147.47), z 11.90..13.15, 4 lights with a transom bar at 12.40 and black frames.
- **Cornice:** a dark band (MAT_TrimDark), 13.75..14.32, round both corners.
- **Roof railing:** on the coping along the W, N and S edges. Light metal posts, rails and pickets, top 14.88 (lidar
  14.69-15.3). Coloured diamond panels: 9 on the W edge (N to S: blue, red, red, orange, orange, green, green, blue,
  blue, as in Street View); 7 each on the N and S edges.
- **Ramp:** a concrete ramp along the storefront, from the sidewalk at the N end (6.40) up to the landing (6.62). A
  light metal handrail runs on its outer edge, 1.30 m out.

N side of the addition:
- Buff brick. The cladding wraps 0.30 m round the NW corner. One dark-framed window, u -265.25..-264.35,
  z 11.90..13.40.
- Two glass-block lights 0.4 m above the ground (s 2.13..2.73 and 3.83..4.43 from the E end).
- The cornice band and railing continue along it.

House:
- Gable faces are grey shingle (MAT_Slate) with white rake boards and a white-trimmed attic window:
  - the front gable over the addition roof (seen in Google 3D);
  - both cross gables (windows ASSUMED).
- The N wall has three bays of 1-over-1 white sashes on two floors, at u -257.90, -252.75 and -248.40, z 8.00..10.15
  and 11.35..13.50. They have stone sills and lintels. All ASSUMED: like the twin 203; the wall is only glimpsed in
  the gap.
- The rear (E) wall has two bays on two floors, a back door (sill 7.40) on a 3-step concrete stoop, and white
  downspouts. All ASSUMED: it is hidden by the big tree.
- The S wall is left plain massing brick: it is a 0.7 m slot behind 207's three-storey wall and is never seen.
- Ridge caps on the front gable and cross gables. None on the main ridge: the massing ridge, 18.60, already sits on
  the highest raw returns. There is a vent mast to 18.33 at u -255.5, v 151, from the one lidar return.
- No roof hatch or plant on the addition: its lidar roof is flat to 0.01 m.

Materials (14): MAT_BrickRed, MAT_BuffBrick, MAT_Slate, MAT_TrimWhite, MAT_RoofMembrane, MAT_TrimDark, MAT_Glass,
MAT_MullionSilver, MAT_Concrete (shared values), MAT_CladdingRed, MAT_DiamondBlue / Red / Orange / Green.

Collections:
- `CRAIG_205_FACADE_W/N/E/S`, `_ENTRY`, `_ROOFS`
- `_TRIM_DETAIL`, `_RAIL_DETAIL`, `_SIGN_DETAIL` (all `cm_collide = 0`)

Stats: 3,888 triangles. SHADOW 196 / 3000, COLLIDER 2,878 / 16000.

Lidar check after the facades:
- roof_residual_median_abs 0.043, p95 0.121, bias -0.002: unchanged.
- cells_model_only_beyond_1m 0.
- iou_lidar_tolerant 0.4244, up from 0.4181. lidar-only cells 274: the canopy now covers 3 street-side cells.
- `src/audit.py` re-run: 115 cells are 207 / Crêpes, 89 are 203, 70 are the rear tree, poles and wires. None is
  inside 205's outline.
- iou_osm fell from 0.884 to 0.868, because the canopy projects past the OSM outline.
- Raw-point check: 1,458 returns, 63 rear-tree; the rest median |res| 0.109 m, p95 0.625 m.
- Export still needs `--accept-iou`, with the reason above.

Notes for review / export:
- Sign styles: `data/signs.json` is shared and was not edited. SIGN_1 and SIGN_2 use the default light sans letters.
  The real canopy lettering is a white serif. At integrate, a `craig_205` entry (`"font": "serif"`,
  `"colour": "#f2f2f2"`) would match it.
- The ramp and handrail are part of the hero, in `ENTRY` and `TRIM_DETAIL`. A landscape pass for S. Craig St should not
  add another ramp here.
- The N cross gable stops at v 152.85, the middle of the gap. 203's lane models the rest.

## Re-run 2026-12-11 (massing pass, this workflow run)

The massing and facades from the previous run were reused unchanged: `src/massing.py` / `src/facades.py` are the
sources, and the .blend already holds their output. Re-checked: `hero.mjs verify` gives the same numbers (median 0.043,
p95 0.121, model-only cells 0, iou_lidar_tolerant 0.4244 with 274 lidar-only cells, all neighbours / tree / poles per
`src/_audit.json`: 207 Crepes 115, 203 89, open ground 70, none inside 205's outline). `hero.mjs stats` ok: 3,888 tris,
SHADOW 196, COLLIDER 2,878. Export needs `--accept-iou` with the neighbour/tree reason. 203 (craig_203) is being
modelled in this run: its N-side cross-gable half should meet this model at v 152.85 (G frame).

## Re-run 2026-12-11 (facades pass, this workflow run)

The previous run's facades were reused unchanged; no new Street View / Chrome survey and no new renders (the
`renders/facades/` matches against the three Sep 2026 panos still stand). Checked headless: `CRAIG_205` holds
`_MASSING` (15), `_FACADE_W/N/E/S`, `_ENTRY`, `_ROOFS`, `_TRIM_DETAIL`, `_RAIL_DETAIL`, `_SIGN_DETAIL`; SIGN_1
"Carnegie Mellon University", SIGN_2 "205"; 14 materials. `hero.mjs verify`: identical to the earlier facades run
(median 0.043, p95 0.121, bias -0.002, model-only 0, iou_lidar_tolerant 0.4244, lidar-only 274 = 207 Crepes /
203 / rear tree + poles, iou_osm 0.8679). `hero.mjs stats` ok: 3,888 tris, SHADOW 196 / 3000, COLLIDER 2,878 / 16000.
Export still needs `--accept-iou` with the neighbour/tree reason. The N cross gable still stops at v 152.85 for craig_203.

## Export pass 2026-12-11 (review fixes)

See REVIEW.md "Fixes after review". In short: storefront 3 x 4, white siding on the front gable, its wall strip and the S
cross gable (`MAT_SidingWhite`), a paired front attic window, the ribbon window extended to v 147.08, SIGN_2 at z 9.10..9.32,
a silver flue at u -259.5 / v 152.0, and the S coping 1 cm proud. The S attic window is gone.
**For craig_203:** the N cross gable of 205 ends at grid v 152.85 in a plain slate seam with no window or rakes. 203's lane
continues this cross gable (ridge u -252.75, z 17.70, ~45 deg sides) from v 152.85 into its own roof, with no gable face
at the seam.
Exported: `public/models/craig_205.glb` (146.9 kB, 15 primitives, 3,794 tris), manifest `data/heroes/craig_205.json`
(IoU waiver, 3 viewpoints, no hideProcedural).
