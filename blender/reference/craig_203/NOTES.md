# 203 S. Craig St. (OSM way/172658859), `craig_203`: massing notes

CMU-owned house, ~102 m2 footprint (OSM), ~12 m to the ridge above grade. OSM tags: building=house, addr 203 South
Craig Street. East side of S. Craig St between Fifth Ave and Forbes Ave: the street front faces west.
- 205 S. Craig (craig_205, its twin/row partner, modelled in this run) is the next house S, across a ~0.3 m gap at
  the eaves.
- 201 S. Craig (way/173057992, a 3-4 storey flat-roofed brick block, roof ~17.3) is ~1 m N. It is private: it stays
  procedural. Don't hide it.

The building is an old 2.5-storey house:
- The street wall is yellow-painted brick. The decorated front gable is yellow clapboard with dark charcoal trim.
- The side and rear walls are dark red brick.
- The roof is brown asphalt shingle, with three brick chimneys on the N side.
- The front yard is a paved parking pad, which held two cars in Sep 2026. There is no porch: the flat lidar returns at
  z 8.3 (u -264.5..-261.75, v 158.8..160) are car roofs.

Massing: `src/massing.py` (re-runnable, saves the .blend, runs the lidar check). Probes, all read-only:
- `src/grid.py`: height grids in G. Usage: `python src/grid.py min|max|med|rng|n cell u0 u1 v0 v1 [zlo zhi]`.
- `src/prof.py`: profile along one axis inside a strip. Usage: `python src/prof.py u|v lo hi bin s0 s1 [zlo zhi]`.
  The output columns are `x n= k min a p50 b max c`.
- `src/fit.py` (importable `box`, `fit`, `fit3`, `inter`) and `src/fits.py`: every roof-plane fit used below.
- `src/stacks.py`: chimney returns above the N plane.
- `src/audit.py`: run in Blender. Classifies the verify check's lidar-only cells by owner (writes `src/_audit.json`),
  then does a raw-point roof check against the model.
- `src/_pts.npy`: the lidar points from ref.json.

## Frame

- World: X east, Y north, Z = NAVD88 - 272 m. DEM ring 1.5 m out: 6.62-6.82 (sidewalk ~6.5-6.7). `Z_BASE` 6.32.
- Grid G = world rotated +4.957 deg CCW. This is the same grid as craig_205, so the two models can be compared
  number for number:
  - `u = x cos + y sin`, `v = -x sin + y cos`
  - `x = u cos - v sin`, `y = u sin + v cos`
  - +u = east (rear), -u = the S. Craig St front, +v = north (201). All tables below are in G.
- OSM outline in G: u -260.31..-245.80, v 154.14..161.38. Against the lidar:
  - The measured N wall (161.05) is 0.33 m S of the OSM N edge.
  - The roof reaches u -261.0 at the street and -245.85 at the rear.
  - 205's outline ends at v 153.21; 201's starts at v 162.16.

## Measured (USGS 3DEP 2024 lidar, 17,248 returns in ref.json)

| Part | Plane / edge | Returns, fit |
|---|---|---|
| main S slope | z = -163.452 + 1.1550 v (u -257.3..-254.6) / -158.768 + 1.1244 v (u -250.4..-248), 49 deg; 3D fit z = -167.407 - 0.0209 u + 1.1460 v | 53 / 42, med abs res 0.036 / 0.051 |
| main N slope | z = 203.772 - 1.1715 v / 200.127 - 1.1481 v, 49 deg; 3D z = 205.422 + 0.0137 u - 1.1599 v | 79 / 60, 0.028 / 0.038 |
| main ridge | v 157.84-157.94. The planes meet at 18.81-18.86; raw ridge returns are 18.66-18.74 (rounded cap). Set to 18.80 at v 157.88 | |
| W hip | z = 283.701 + 1.0317 u (46 deg): eave (14.90) at u -260.54, ridge end at -256.76 | 17, 0.025 |
| E hip | z = -240.324 - 1.0378 u (46 deg): eave at u -245.93, ridge end at -249.73. Box gutter to -245.85 | 16, 0.035 |
| S eave | The S plane reaches 14.90 at v 154.42, then a flat strip at 14.75-14.94 out to v 152.95. The open gap to 205 is v 152.65-152.95 (wall returns to z 9.4); 205's N eave is at 152.65 | prof.py |
| N eave | The N plane reaches 14.90 at v 161.22, then a flat 14.77-14.90 out to v 161.75. The gap to 201 is 161.75-162.15 | prof.py |
| N wall | Wall returns at z 9.4-12.75 at v 160.8-161.2 (seen under the eave): wall at v 161.05, so the eave overhangs 0.7 m | prof.py |
| front gable | S slope 1.15 from the ridge at v 158.85, z 17.66 (raw peak 17.66-17.67 at v 158.84-158.97) to 14.90 at v 156.45, then a flat edge to 156.25. Its N slope is the main N plane (z 17.68 at v 158.85; fit 202.558 - 1.1638 v, 30 returns, 0.022). Face/rake returns reach u -261.0..-261.1 | 23 / 30 |
| rear gable | Over the S half of the rear. S: z = -160.918 + 1.1378 v; N: z = 192.402 - 1.1131 v, giving ridge v 156.97, z 17.68. Returns reach u -246.0. The N half of the rear is the E hip (z 15.6-16 at v 159.5-160.5, u -247) | 21 / 25, 0.045 / 0.018 |
| cross gable S1 | 205's N cross gable runs on across the gap to v 153.75: ridge u -252.75, z 17.6-17.77 (max per 0.4 m slice) | max-return slices |
| dip | v 153.8-154.2: max 16.5 between the two S cross gables (a valley or cricket) | |
| cross gable S2 | 203's own: ridge u -252.10, z 17.5-17.58 at v 154.2-156.2; sides 1.0 (fit E side z = -220.287 - 0.9434 u). Dies into the main S slope at v ~156.6 | 26 / 36 |
| cross gable N | Ridge u -253.2, z 17.5-17.9 at v 159-161; sides 1.0 (16.5 at u -254.5 and 16.0 at -251.5, both at v 161). Runs from the main N slope (v ~158.6) to the N eave line 161.75 | prof.py |
| chimney C1 | u -258.65..-257.25, v 160.35..161.10, top 18.23-18.41 (Street View: brick, just N of the front gable) | 18 returns |
| chimney C2 | u -253.40..-252.35, v 160.90..161.55, top 19.30-19.48, at the face of the N cross gable | 13 |
| chimney C3 | u -248.85..-248.00, v 160.55..161.20, top 17.4-17.75 | 12 |

Trees: the big tree behind 205 (u -245..-242, v 148-152, z to 22.6) reaches the rear corner of 203. Nothing else
overhangs 203's roof (`rng` grid: under 0.6 m everywhere except at the chimneys and the eave gaps).

## Objects (collection `CRAIG_203_MASSING`, 14 meshes, 200 triangles)

| Object | Extent (G) | z | Notes |
|---|---|---|---|
| M_Main_Walls | u -260.70..-246.15, v 153.70..161.05 | 6.32 .. 14.62 | MAT_BrickRed; the W (street) face is MAT_PaintedBrickYellow |
| M_Main_Roof | eaves u -260.54..-245.93, v 154.42..161.22; ridge u -256.76..-249.73 at v 157.88 | 14.62 .. 18.80 | ridge along u, hipped at both ends, closed: soffit 14.62, fascia to 14.90. MAT_RoofShingleBrown + MAT_TrimCharcoal |
| M_Eave_S / _N / _W / _E | S v 152.95..154.44; N 161.20..161.75; W u -260.85..-260.52; E -245.95..-245.85 | 14.62 .. 14.85 | box eaves / gutters |
| M_FrontGable_Roof | u -260.95 (rake)..-257.50 (buried), v 156.25..161.22 | 14.62 .. 17.66 | ridge v 158.85; end cap (gable face) MAT_SidingYellow |
| M_RearGable_Roof | u -250.00 (buried)..-245.90, v 154.45..159.47 | 14.62 .. 17.68 | ridge v 156.97; E gable face at the rear |
| M_CrossGable_S1 | u -255.55..-249.95, v 152.95..153.80 | 14.62 .. 17.70 | ridge u -252.75 = craig_205 M_CrossGable_N (which stops at v 152.85) |
| M_CrossGable_S2 | u -254.73..-249.47, v 153.80..157.00 | 14.62 .. 17.53 | ridge u -252.10; S gable face at v 153.80 |
| M_CrossGable_N | u -256.10..-250.30, v 158.60..161.75 | 14.62 .. 17.80 | ridge u -253.20; N gable face on the N eave line |
| M_Chimney_1 / _2 / _3 | see table above | 14.62 .. 18.38 / 19.45 / 17.70 | MAT_BrickRed |

World coordinates of key points:

| Point | x | y | z |
|---|---|---|---|
| street wall centre | -273.32 | 134.26 | |
| street wall SW corner | -273.01 | 130.60 | |
| street wall NW corner | -273.64 | 137.92 | |
| rear SE corner | -258.51 | 131.86 | |
| rear NE corner | -259.15 | 139.18 | |
| front gable apex | -273.70 | 135.71 | 17.66 |
| entrance (S bay) | -273.12 | 131.89 | |
| rear gable apex | -258.54 | 135.14 | 17.68 |
| chimney C1 | -270.87 | 137.81 | |
| chimney C2 | -265.88 | 138.74 | |
| chimney C3 | -261.37 | 138.83 | |

## Facade notes (Street View Sep 2026; reference only, nothing saved)

Panos:
- 5UmyRvj9aM2WVCXVyCvElA, in front of 201 S Craig, headings 60-85: the street front head-on, the N wall in the gap.
- B6uiMNLp1wo66XhBBuBy5g, in front of 200 S Craig, heading 50: the street front from the SW, with the stoop.

Google Maps 3D obliques did not load at this spot during the survey (they showed the wrong block or untextured
tiles), so the roof colour and the rear are from Street View only.

Street (W) wall, u -260.70, v 153.70-161.05:
- **Material:** yellow-painted brick (the brick courses show through the paint), with a dark charcoal base course
  at the plinth.
- **Floors:** raised first floor ~1.0 m above the sidewalk. Approximate levels: first floor ~7.6, second ~10.9,
  attic ~14.3. The eave / cornice is at 14.62-14.90.
- **Ground floor, N half:** one wide window, a single large pane (blind down). It has a dark charcoal flat lintel
  cap (a projecting hood) and a sill. Centre about v 159.0.
- **Ground floor, S bay:** the entrance, about v 154.3-155.8. A glass door marked "203" in a dark frame, with a
  sidelight / transom. Above it a dark charcoal lintel cap with a small light.
  - Concrete stoop: 4-5 steps up from the sidewalk, with black metal handrails on both sides.
  - The address "203" is on the door glass. It could be a `SIGN_1` panel with text "203", as on 205.
- **Second floor:** three 1-over-1 double-hung windows, evenly spaced across the wall (centres about v 155.0,
  157.4 and 159.8). Each has white frames, a dark charcoal hood cap (a flat lintel with a small cornice) and a dark
  sill.
- **Cornice:** a dark charcoal band at the eave line with paired brackets under the front gable's returns.

Front gable, over v 156.25-161.22:
- Yellow clapboard face with dark charcoal rake boards (bargeboard) and short eave returns.
- One small single-sash attic window (dark frame), centred under the apex.
- The apex is N of the facade centre: ridge v 158.85, while the wall centre is 157.4.

S of the gable (v 153.7-156.25), the street wall rises to the eave and the hipped main roof shows behind it in
brown shingle.

N wall (seen in the ~1 m gap to 201):
- Dark red brick, plain.
- Chimney C1 rises from just behind the street wall at the N side. In Street View it is a narrow brick stack above
  the eave, left of the gable.

S wall: hidden by 205 (the eaves are 0.3 m apart). Rear (E): not visible from the street. Assume brick, two rows
of windows, as on 205.

## Uncertainties

- **S wall position (v 153.70):** assumed. There is the same 0.7 m eave overhang as on the measured N side, and the
  OSM width is kept. The flat S eave strip (152.95-154.42, 1.45 m wide) is wider than any normal gutter. It may be
  a built-in gutter plus a bellcast eave, or a flat between the houses; it is modelled as a box eave at 14.85.
- **Street and rear walls:** the street wall (u -260.70) is set from the rake returns at -261.0 and the flush gable
  in Street View. The rear wall (-246.15) is 0.3 m inside the gutter. Neither has wall returns.
- **S cross gables:** S1 continues 205's gable (ridge -252.75, 17.70). S2 is 203's own, offset 0.65 m E and 0.17 m
  lower, with a dip between them at v 153.8-154.2. The model leaves the dip filled, so raw returns there are 0.6-1.1
  m below the model.
- **Roof colour:** brown asphalt shingle from Street View. On 205 the roof is grey slate. If the facade pass finds
  it grey in better imagery, swap MAT_RoofShingleBrown.
- **Chimney C2 (19.45):** rises at the N cross gable's face. Its v extent (to 161.55) runs past the N wall line
  (161.05), so it may be an exterior stack on the N wall. That is not visible from the street.

## Lidar check (`node scripts/hero.mjs verify craig_203`)

- roof_residual_median_abs 0.136 m (target <= 0.15), p95 0.291 (<= 1.0), bias -0.127. The model reads low on the
  ridge cells: the DSM takes each 1 m cell's maximum, the model is sampled at the cell centre, and the raw ridge cap
  is 18.66-18.74.
- cells_model_only_beyond_1m 0. iou_osm 0.773.
- iou_lidar_tolerant 0.4675: the gate and the target are missed. All 205 lidar-only cells are other structures in
  the ~6 m check buffer (`src/audit.py`, `src/_audit.json`):
  - 201 S. Craig way/173057992: 111 inside its outline, 3 just outside;
  - 205 S. Craig way/172944549: 69 inside, 9 just outside;
  - open ground: the big tree behind 205 (u -244..-243, z 17-22): 13;
  - none inside 203's own outline.
  So the neighbour/tree-masked tolerant IoU is 1.0. Export needs `--accept-iou` with that reason, like craig_205.
- Raw-point roof check (`src/audit.py`, every return over the model): 1,314 returns, 2 tree-like. The rest have
  median |res| 0.071 m, p90 0.35, p95 0.82, bias +0.012. The misfits > 0.6 m are:
  - returns on the chimney sides (C1, C2, C3);
  - the dip between the S cross gables (u -253..-251, v 154);
  - one C2 cap return.

## For the facade pass

- Keep M_CrossGable_S1's ridge (u -252.75, z 17.70) as it is: it continues craig_205's N cross gable across the gap.
  205's model stops at v 152.85; this one starts at 152.95.
- Materials (5): MAT_BrickRed (same value as craig_205), MAT_PaintedBrickYellow, MAT_SidingYellow,
  MAT_RoofShingleBrown (shared value), MAT_TrimCharcoal.
- The front parking pad and the stoop are site work. The stoop belongs in the hero's ENTRY, as on 205; the pad and
  the cars are landscape.

## Facades (`src/facades.py`, re-runnable; re-execs massing.py first)

Run: `blender -b blender/craig_203.blend --python blender/reference/craig_203/src/facades.py`. It rebuilds every child
collection of CRAIG_203 except the massing, adds box UVs, prints stats, runs the lidar check and saves. Each detailed wall
is a skin 0.10 m proud of its massing face with the openings recessed to the glass (0.03), so the massing stays the
shadow / collider source. Helpers are copied from craig_205/src/facades.py. Backup of the pre-facade file:
`src/_pre_facades.blend.bak`.

Evidence: Street View Sep 2026, three views, checked this pass inside a render-lock slot (reference only, nothing saved):
- 5UmyRvj9aM2WVCXVyCvElA heading 80 (from the NW, over 201's front) and heading 88 (nearly head-on);
- B6uiMNLp1wo66XhBBuBy5g heading 55 (from the SW, with the stoop and the hip roof S of the gable).
Matching renders (EEVEE, eye 1.6 m over the DEM; `renders/facades/`): `sv_5UmyR_h80.png`, `sv_5UmyR_h88_headon.png`,
`sv_B6uiM_h55.png`, plus `entry_close.png`, `overview_nw_high.png`, `overview_se_high.png`, `roof_nw.png`, `roof_sw.png`.
The SW view confirms the massing: the front gable covers only the N ~57% of the front (S foot ~v 156-156.5) and the brown
hip roof shows behind the cornice S of it.

Street (W) wall, s = 161.05 - v:
- **Material:** mustard-painted brick (MAT_PaintedBrickYellow, made more saturated this pass to match Street View) over a
  charcoal base course up to 7.45, just under the door sill.
- **Cornice:** a charcoal band (14.25-14.62) with a bed moulding. Two pairs of tapered brackets (13.95-14.62, s 0.10 / 0.34
  and 4.32 / 4.56) sit under the front gable's eave returns.
- **Ground floor, N half:** one wide single-pane window, centre v 158.50, 1.90 m wide, 8.25-10.40. It has a white frame,
  a charcoal hood cap (lintel plus a small cornice) and a charcoal sill, with a small light at the hood's S end.
  - The massing notes said centre v 159.0 and ~1.6 m. All three views put it further S and wider: it runs from the
    N upper window's S edge into the middle upper window.
- **Entrance, v 154.30-155.80, sill 7.60 (FF), head 10.40:** the head is on the same hood line as the ground window.
  - The opening holds a sidelight (N, with a dark kick panel), a dark mullion, then a glass door (S) with dark stiles
    and rails, and a transom over both (bar at 9.95).
  - `SIGN_1` text "203" is a 0.40 x 0.25 panel on the door glass at 9.15-9.40: upper half of the door, as in SV.
  - Above: a charcoal hood cap, with a small camera box just S of it.
- **Stoop (ENTRY):**
  - Concrete, v 154.05-156.05: a 1.0 m landing at 7.60, then 4 steps of 0.28 (rise 0.186) down to grade 6.67 at
    u -262.82.
  - Black (charcoal) handrails on both sides: posts at the wall, the landing edge and the foot, with a top rail and a
    mid rail. They are in TRIM_DETAIL, `cm_collide = 0`.
  - All of it is under 2 m, so the lidar check doesn't see it.
- **Second floor:** three white 1-over-1 sashes, 0.86 m wide, 11.50-13.45, centres v 159.80 / 157.40 / 155.00. Each has a
  charcoal hood cap and sill.
- **Front gable face (u -260.99):**
  - mustard clapboard (MAT_SidingYellow) with lap lines every 0.20 m, broken round the window;
  - a charcoal frieze board (14.62-14.84);
  - charcoal rake boards;
  - short charcoal eave returns at both feet;
  - one single-sash attic window 0.90 x 0.87 (14.98-15.85) under the apex (v 158.85), with a dark frame, casing and
    head. SV shows it nearly square, just over the frieze, and not taller than wide as first assumed.

N wall (gap to 201): plain red brick at the front (SV). ASSUMED:
- two bays of white 1-over-1 sashes on both floors (u -255.00 and -250.60, stone sills / lintels, as craig_205);
- an exterior chimney breast for C2 (u -253.40..-252.35, out to v 161.55) from the ground to the soffit, with a footing
  and a concrete wash. The lidar stack sits 0.5 m past the measured wall line, so it must be carried on something;
- a charcoal downspout at the rear corner.

S wall (1.35 m slot to 205, never seen): ASSUMED windows in craig_205's N-wall bays (u -252.75 and -248.40, both floors)
plus a stair-landing window over the entrance hall (u -257.20, 11.10-12.60). There is a downspout at the front corner.

Rear (E) wall: ASSUMED, as craig_205's rear:
- windows at v 155.00 and 159.60 on the ground floor, and at v 155.00 / 157.30 / 159.60 upstairs;
- a back door at v 157.30 (sill 7.60) on a 3-step concrete stoop;
- downspouts at both corners.

The rear gable face gets siding, rakes, a frieze and an attic window as the front (ASSUMED).

Cross gables:
- The N face (v 161.75) gets siding, rakes and a frieze. It has no window, because it faces 201's wall 0.4 m away.
- S1's S cap (v 152.95) is the seam with craig_205's N cross gable, so it gets plain roofing.
- S1's N cap and S2's S cap (both at v 153.80) also get roofing. The massing's yellow siding caps showed as slivers
  where S1 rises above S2 on its W side and S2 runs past S1 on its E side. The lidar dip there is a valley, not a wall.

Roofs:
- Asphalt ridge caps on the front gable (to its meeting with the W hip, u -257.86), the rear gable (to the E hip,
  u -248.64) and all three cross gables. There is none on the main ridge: 18.80 already sits on the raw ridge returns.
- Each chimney gets a corbelled brick band (top -0.42 to -0.26) and a concrete cap (top -0.08 to +0.02).
- No flue pots, which would rise further above the lidar.
- MAT_RoofShingleBrown keeps its shared value (devonshire_1033 uses the same name). It renders a little redder than the
  mid-brown in Street View.

Materials (8): MAT_BrickRed, MAT_PaintedBrickYellow, MAT_SidingYellow, MAT_RoofShingleBrown, MAT_TrimCharcoal, MAT_Glass,
MAT_TrimWhite, MAT_Concrete. The last three use the values shared with craig_205.

Collections:
- `CRAIG_203_FACADE_W/N/S/E`, `_ENTRY`, `_ROOFS`
- `_TRIM_DETAIL` and `_SIGN_DETAIL` (both `cm_collide = 0`)

Stats (`hero.mjs stats`): ok, 2,394 triangles, 8 materials. SHADOW 200 / 3000, COLLIDER 1,353 / 16000.

Lidar check after the facades (`hero.mjs verify craig_203`):
- roof_residual_median_abs 0.136 and p95 0.291, unchanged.
- bias -0.040, from -0.127: the ridge caps.
- cells_model_only_beyond_1m 0.
- cells_lidar_only_beyond_1m 204, from 205.
- iou_lidar_tolerant 0.4701, from 0.4675.
- iou_osm 0.7669, from 0.7727: the stoop projects past the OSM outline.
- model_max_z 19.47: the C2 cap, +0.02.

The only gate missed is still the IoU, for the reason in "Lidar check" (201, 205 and the rear tree), so export needs
`--accept-iou` as before.

Notes for review / export:
- Sign style: SIGN_1 uses the default light sans letters. The real "203" is light vinyl numerals on the door glass, so
  the default fits; `data/signs.json` was not edited.
- The stoop and handrails are part of the hero (ENTRY / TRIM_DETAIL). The parking pad and the cars are landscape.
- The roof stays brown (MAT_RoofShingleBrown). Both SV views show brown asphalt on 203's hip, not 205's grey slate.
