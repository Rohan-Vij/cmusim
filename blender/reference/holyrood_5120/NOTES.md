# 5120 Holyrood Road (`holyrood_5120`, OSM way/544174207): massing notes for the facade pass

CMU-owned estate house (1915, brick, use unknown) on the S side of Holyrood Rd, at the corner of Parish Ln (Parish Ln
runs along its W side), N of Forbes Ave / Beeler St. The house number "5120" is the Google label on the roof. No
published sources were found (web search, CMU master building list 2019): describe it from lidar and the Google 3D
obliques only, and don't invent a name, use or architect. Never record residents' names.

**Correction to the brief:** the OSM footprint is **601 m²**, not ~1037 m² (that figure probably counted both storeys
or the whole lot). The lidar puts the main eaves 7.1 m and the roof deck 10.8 m above grade, and the chimney tops
12.6 m. That matches the "~13 m" in the brief only at the chimneys. The OSM outline is accurate to about 0.3 m on the
walls, but its 3.3 m notch in the S front is wrong: the real recess is 3.15 m deep (wall v -7.80, not -7.40), and the
one-storey garden room fills it.

## Frame

- World: X east, Y north, Z = NAVD88 - 272. Heights below are `h = Z - 47.0`.
- Grid G (all scripts): origin O = (562.0, 40.0), rotated **-13.2 deg**: `u = dx cos + dy sin` (+u = **ESE**, along
  the long axis), `v = -dx sin + dy cos` (+v = **NNE**, toward Holyrood Rd = the entrance front).
  World from grid: `x = 562 + u cos(-13.2) - v sin(-13.2)`, `y = 40 + u sin(-13.2) + v cos(-13.2)` (`G()` in massing.py).
- Bare earth: 47.1-47.3 around the main block (46.8-47.0 along Holyrood Rd), 46.0-46.2 at the garage and gazebo. The
  lawn S and SE of the pavilion falls steeply, to 45.4 at v -6 and to 42-44 at v -12..-16, u > 14.
- Scripts: `src/prof.py` (points to grid -> `_pts.npy`), `src/fmap.py` / `src/hmap.py` (height maps, `med|max|min|n|sd`),
  `src/dem.py` (bare earth), `src/iou_cells.py` (sorts the verify's lidar-only cells into tree or structure, writes
  `_cells.json`), `src/massing.py` (the model + verify + save).

## Measured volumes (grid G; lidar USGS 3DEP 2024)

| Element | u | v | h (Z = 47 + h) | Evidence |
|---|---|---|---|---|
| Main block walls | W -20.45, E 4.65 (25.1 m) | N 5.72, S -10.95 at the end pavilions (16.7 m) | base Z 46.59 | wall-return stacks: W 304 returns, N 242, S 192. E: the roof slope reaches the cornice at u 4.65 |
| Garden-front recess (between the end pavilions) | -14.05 .. -2.15 (11.9 m) | wall -7.80 (3.15 m deep) | | recess slope fit a 6.97 + 0.98 d from v -8.3. Pavilions' inner cornice edges at u -13.45 / -2.75 |
| Box cornice (white) | 0.60 m out from every wall | | top 7.20, fascia 0.35 | flat 7.1-7.2 band at the edges on all four sides |
| Hipped slate roof | eave line = walls | | 7.46 at the wall line, pitch **0.96** (43.8 deg) | line fits: N a 7.46 p 0.961 (409 returns, med \|res\| 0.036), W 7.45 / 0.986, E 7.54 / 0.956 |
| Flat roof deck (membrane) | -16.87 .. 1.07 | -4.22 .. 2.14 | 10.90 (p25 10.84, p75 11.00) | |
| End pavilions' roofs | W -20.45..-14.05, E -2.15..4.65 | -10.95 .. 5.72 | hips to ridges 10.53 (W) / 10.72 (E), below the deck | they merge into the main hip, with valleys on the recess side |
| Dormers N (3) | centres -12.60 / -7.91 / -3.27, 1.7 m wide | face 5.45, back into the roof ~3.6 | eave 9.05, top 9.38 (low hipped tops) | returns 0.35 m and more above the slope: u -13.50..-11.69 / -8.80..-7.02 / -4.18..-2.36, top p50 9.27 |
| Dormers S (3, on the recess slope) | centres -11.27 / -7.81 / -4.40 | face -7.62 | same | u -12.13..-10.40 / -8.66..-6.95 / -5.25..-3.54 |
| Chimneys (brick) | W -20.75..-19.42, E 3.59..4.92, SW -14.77..-13.22, SE -2.41..-1.00 | W/E 1.0..3.4 (on the end walls), SW/SE -6.77..-4.37 | tops 12.60-12.65 | cap returns |
| Vent stack | -14.23..-13.57 | -3.98..-2.98 | 12.20 | 10 returns beside the SW chimney |
| HVAC row on the deck | -9.05..-3.05 | -2.60..-1.15 | 11.60 (returns 11.4-12.0) | four round fan units in the top view. Modelled as one block (`M_Deck_HVAC`) |
| N portico (flat white roof) | -10.60..-6.10 (centre -8.35) | 5.72..7.42 | top 4.03, soffit ~3.45 (assumed) | returns 3.95-4.06 |
| Garden room / conservatory (white, flat roof) | walls -14.00..-1.50, roof edge -14.25..-1.25 | walls to -15.70, roof edge -15.95, back = recess wall | roof 3.91 (edges 4.0-4.1) | returns 3.88-3.98. Skylights in the top view |
| Canopy on the main E wall over the terrace | 4.65..5.80 | -6.45..-0.10 | 3.86 (3.74-3.97) | returns under the E cornice |
| Service wing walls (L) | W part 3.90..10.10, E part to 14.63 | W part 0.99..11.00, E part 2.70..9.24 | base Z 45.82 | returns: N 11.00, S 0.99, E 14.63, N of the E part 9.24 |
| Service wing roofs (slate, hipped) | eave rects W 3.5..10.5, E 3.5..15.0 | W 0.6..11.4, E 2.3..9.65 | eave 6.00, soffit 5.75, pitch 0.78; ridges 8.73 (along v at u 7.0) and 8.87 (along u at v 5.98) | ridge returns 8.7-8.9 |
| Service-wing chimney | 9.23..10.66 | 2.83..4.41 | 11.45 | |
| One-storey link (flat) | 10.10..22.60 | 0.10..1.55 (to 2.70 for u < 14.63) | roof 2.75. A wall / parapet at v 1.55-1.90 rises to 3.60 | sd 0 flat returns 2.5-2.8, a uniform 3.5-3.7 band at v 1.75 |
| Garage (doors face NNE, on v 6.30) | walls 14.63..22.40, eave 15.0..22.7 | walls 1.90..6.30, eave to 6.60 | eave 2.00, apex 3.50 at u 18.6-20.0, v 2.5 | slopes 0.33-0.40. Apex is off-centre to the S |
| SE pavilion (2 storeys on the falling ground) | walls 16.30..22.90, eave 16.0..23.2 | walls -6.00..-0.40, eave -6.30..-0.10 | eave 4.75, ridge 5.90 (u 19.1..20.1, v -3.2), pitch 0.37 | |
| Low flat roof S of the pavilion | 16.30..20.00 | -8.00..-6.00 | 2.72 | flat sd-0 returns. **Uncertain**: porch roof or deck |
| Gazebo / carport (detached, NE of the garage) | 11.5..14.5 | 12.0..15.2 | eave 2.05, top 3.00 | sparse roof returns 2.5-3.0 plus DSM cells. Plan approximate |

Key world points: main block corners NW (543.40, 50.24), NE (567.83, 44.51), SE (564.03, 28.28), SW (539.59,
34.01). Recess corners W (546.54, 35.61), E (558.13, 32.90). Main entrance (portico axis on the N wall) (555.18,
47.48), portico front (555.56, 49.13). Conservatory S face centre (550.87, 26.48). Service wing N face centre (571.33,
49.11), NE corner (578.35, 45.66). Garage door face centre (581.45, 41.91). SE pavilion centre (580.35, 32.41).
Gazebo (577.76, 50.27). Terrace centre (571.45, 34.29).

## Massing objects (`HOLYROOD_5120_MASSING`, 31 objects, 596 triangles, all closed)

`M_Main_Body` (U-shaped prism to 7.20), `M_Main_Cornice`, `M_Main_Roof` (main rectangle to the recess wall,
truncated at the deck, membrane top), `M_Main_Roof_BayW` and `M_Main_Roof_BayE` (the end pavilions' hips, which union
with the main roof), `M_Dormer_N1-3`, `M_Dormer_S1-3`, `M_Chimney_W/E/SW/SE/EW`, `M_Vent_SW`, `M_Deck_HVAC`,
`M_Portico_Roof` (slab only), `M_Conservatory`, `M_Canopy_E` (slab only), `M_EastWing_Body`, `M_EastWing_Roof_W`,
`M_EastWing_Roof_E`, `M_Link`, `M_Garage_Body`, `M_Garage_Roof`, `M_Pavilion_Body`, `M_Pavilion_Roof`,
`M_Pavilion_Porch`, `M_Gazebo`.
Materials: `MAT_BrickRed`, `MAT_Slate`, `MAT_TrimWhite`, `MAT_RoofMembrane`.

## Lidar check

`hero.mjs verify`: roof residual median 0.10 m, p95 0.38 m, bias -0.06; `cells_model_only_beyond_1m` 0;
`iou_lidar_tolerant` 0.773 (254 lidar-only cells). **All 254 lidar-only cells are vegetation**: 236 have an in-cell
point range of 1-11.6 m (tree crowns), and the other 18 sit inside the same clusters:
- the big trees on the falling lawn S and SE of the terrace and pavilion (u 4-26, v -17..-8, crowns 5-16 m; a
  dense lower crown at u 7-11, v -12.7..-10.3 is flat to 0.3-0.8 m in a cell, but the obliques show a tree there),
- trees E of the pavilion and garage (u 24-28),
- the tree at the main block's NE corner (u 0-2.5, v 7.7-10.6),
- the tall clipped hedges and the tree along Parish Ln / Holyrood Rd NW of the house (u -23..-16, v 7-12).
None of them is structure, so the export needs `--accept-iou "trees and clipped hedges round the house: all 254
lidar-only cells are vegetation (in-cell range 1-11.6 m); cells_model_only_beyond_1m 0"`.

## Elevations (Google 3D obliques from 8 headings, Nov 2026 view; Google imagery is reference only)

- **Style and materials**: Georgian revival. Dark red-brown brick (`MAT_BrickRed`) on all
  walls of the main block, service wing, garage and pavilion. White painted wood or stone trim (`MAT_TrimWhite`): box
  cornice with modillions, window frames and probably keystone lintels, dormer faces and cheeks, the portico, and
  the garden room. Dark grey slate on all hipped roofs (`MAT_Slate`). Grey membrane on the flat deck and the flat
  roofs (`MAT_RoofMembrane`).
- **Floor heights (estimates)**: ground floor about Z 47.6 (2-3 steps up at the portico; ground 47.1), second floor
  about Z 51.2, eave plate under the cornice Z 54.2. Two storeys of about 3.5 m, then an attic lit by the dormers.
- **N front (to Holyrood Rd, wall v 5.72), 7 bays**: a centre door in a white **portico** (u -10.6..-6.1, flat
  entablature at h 3.45-4.03 on four columns or pilasters, pediment unclear), with steps down to a circular forecourt
  drive and a formal parterre (grass panels in a grid of paving, to the N edge at the street). Ground-floor windows:
  tall 6/6 or 8/8 sashes. Upper floor: matching sashes over each bay. Three hipped dormers above, over bays 2, 4
  and 6 (u -12.6 / -7.9 / -3.3). Chimneys on the W and E end walls.
- **S garden front (v -10.95 at the end pavilions, -7.80 in the recess)**: the two end pavilions project 3.15 m. Each
  has tall windows on both floors (French doors likely at ground level). The recess holds the **white one-storey garden
  room** (u -14.0..-1.5, to v -15.7). It has a flat roof with three or four skylights and a continuous run of tall
  arched or French windows on its S and side faces, and a paved terrace and steps in front of it down to the lawn.
  Three hipped dormers sit on the recess slope above (u -11.3 / -7.8 / -4.4), and two chimneys rise from the slope
  behind the pavilions (u -14.0 and -1.7).
- **W side (Parish Ln, wall u -20.45)**: a plain brick end wall of about 5 bays with the W chimney breast centred
  near v 2.1. It is screened by a tall hedge along Parish Ln.
- **E side**: the main block's E wall faces the paved **terrace at grade** (u 5.3..16, v -6.9..0.1, white low walls or
  parapets, outdoor furniture), under a narrow white **canopy** (h 3.6-3.9) along the wall. The **service wing**
  is two storeys of brick with hipped slate roofs. Its W part projects N toward Holyrood Rd (to v 11.0) with a hip
  end, and its E part runs to u 14.63. There is a chimney on its S slope. A one-storey flat **link** runs along the
  terrace's N side. The **garage** has two white panel doors facing NNE onto the service drive from Holyrood Rd. The
  **SE pavilion** is two storeys of brick with a low pyramid-like hipped roof and windows on its E and S faces. A
  small dark **gazebo or carport** with a hipped roof stands detached in the service yard NE of the garage.
- **Uncertainties**: the portico's column count and whether it has a pediment, and the exact window rhythm (bays
  estimated from the dormers and chimneys). The garage roof's S half meets a wall or parapet at v 1.55-1.90 (h 3.6);
  its apex is off-centre. The flat roof S of the pavilion (porch or deck) is uncertain, and so is the gazebo plan.
  The main block's E wall (4.65) comes from the roof slope and the cornice, not from wall returns, which the canopy
  hides. The facade axis of the N front (portico centre -8.35) is 0.45 m W of the roof's axis (-7.9).

## Facades (facade pass, 2026-12-10)

Script: `src/facades.py`. It re-runs `massing.py`, rebuilds every other child collection of `HOLYROOD_5120`, adds box
UVs (1 unit = 1 m), runs the lidar check and saves. It is re-runnable. The `massing.py` it builds on is backed up as
`src/massing_prefacades.py.bak`.

**Evidence** (reference only, nothing saved or traced; Holyrood Rd has no Google car coverage, so these are user
photospheres, Dec 2023):
- At the Holyrood Rd / Parish Ln corner by the tall hedges, NW of the house: the N front obliquely, then the W end.
- On Parish Ln, over the brick garden wall with urn piers: the W end square-on.
- On Holyrood Rd at the service drive, NE of the house: the garage, the service wing, the carport and the N front
  from the E.
- Google 3D oblique from the SSW and the top view: the garden front, the garden room and its skylights, the deck fans.
- Matching model views: `renders/sv_nw.png`, `sv_w.png`, `sv_ne.png` (eye 1.6 m over the DEM, EEVEE) and
  `renders/obl_ssw.png`.

**What the street views settled:**
- **N front: five bays**, not seven: u -16.85, -12.60, the portico bay -8.35, the stair bay -3.60 and 0.55. 6/6
  sashes in white frames with **black shutters**: ground floor 1.15 x 2.25 m (Z 48.05-50.30), upper floor 1.05 x 1.75 m
  (Z 51.70-53.45, heads just under the cornice). The dormers sit over bays -12.6 / portico / -3.6.
- **Portico: flat, no pediment.** Two square corner piers and two round columns flank the door, with pilasters on
  the wall. The dark door has a glazed transom, and a narrow sidelight window stands each side under the portico.
  Floor Z 47.55, two steps down to the drive.
- **Stair window** E of the portico: tall and round-headed, sill about Z 49.4 and crown 53.4, with a keystone.
- **W end: five bays** (upper row measured at v 4.15 / 0.40 / -2.15 / -5.75 / -8.75; the ground row is behind conifers,
  two seen, assumed the same). Two light downspouts at v about -0.9 and -7.0. The W chimney rises from the roof behind
  the cornice, with no breast on the wall.
- **Cornice:** a white box cornice with modillions on all sides (bed moulding + modillion blocks every ~0.5 m).
- **Garage:** two white raised-panel doors (2.8 m) with a brick pier between them, under the low slate hip.
- **The "gazebo" is an open carport**: a dark hipped canopy on four slender posts over a parked car. `massing.py`
  now builds `M_Gazebo` that way (posts + canopy, `MAT_DarkBronze`), and the roof fit is unchanged.

**Massing changes in this pass (`massing.py`):** `M_Gazebo` as above, plus `MAT_DarkBronze` added to its material
table. A trial that split `M_Deck_HVAC` into four octagonal fans worsened the roof p95 (0.38 -> 0.39), so the housing
block stays and the four round fan grilles sit on it as trim.

**Modelled:**
- Every exposed wall gets a 0.12 m skin with recessed openings (glass on the massing face): brick on the house, wing,
  link, garage and pavilion, white on the garden room.
- Main block: the N front as above, and the W end with five bays on both floors.
- Main block S front: each end pavilion has two bays, French doors below and sashes above. The recess wall has three
  upper sashes under the S dormers, and the pavilions' inner walls are plain brick.
- Main block E wall over the terrace: two French doors under the canopy, a sash at the S end, three upper sashes.
- Garden room: white piers with pilaster faces, 7 glazed bays on the S face and 3 on each side (floor 47.40, heads
  50.05, transom bars), a frieze band under the roof slab, a white coping, and four raised skylights (top view).
- Service wing: two French doors + two sashes over the terrace, sashes on the N projection (2 per floor) and its W
  face, a service door with a step on the E part's N face, and sashes on its E face above the garage.
- Link: two French doors to the terrace and a white coping.
- SE pavilion: upper-storey sashes on the E and S faces, lower-storey windows where the ground falls (S face), and a
  door + sash on the W (terrace) face.
- Roofs: glazed 6/6 dormer windows, corbelled chimney caps with a cement wash, a white curb round the deck membrane,
  and the four dark fan grilles on the HVAC housing.
- Non-colliding detail (`HOLYROOD_5120_TRIM_DETAIL`): frames, muntins, sills, shutters, modillions, downspouts, caps,
  and the portico lantern.
- No signs: no legible wording was seen (no house-number plate in the views).

**Assumed (not seen at eye level), +-0.3 m:** the S and E window positions (from the oblique), every opening on the
service wing / link / pavilion, the garage E face (plain), the terrace French doors, and the sill / head levels
scaled from the photospheres. The terrace's low white walls and the garden-room terrace and steps are left to the
landscape pass.

**Result:** 16,682 triangles (massing 632, facades + roofs 1,910, trim detail 14,140), 7 materials (`MAT_BrickRed`,
`MAT_Slate`, `MAT_TrimWhite`, `MAT_RoofMembrane`, `MAT_DarkBronze`, `MAT_GlassDark`, `MAT_Concrete`). `hero.mjs
stats` ok: SHADOW 632/3000, COLLIDER 8,852/16,000. `hero.mjs verify`: roof median 0.10, **p95 0.36** (was 0.38),
bias -0.06, `cells_model_only_beyond_1m` 0, `iou_lidar_tolerant` 0.773 (unchanged; the vegetation waiver above still
applies), model max Z 59.66 vs DSM 59.76.
