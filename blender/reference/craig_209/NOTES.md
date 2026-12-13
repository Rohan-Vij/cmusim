# 209 S. Craig St. (OSM way/173057616), `craig_209`: massing notes

Not CMU (`cmu:false`). OSM: building=yes, addr 209 South Craig Street, no name, 99 m2. East side of S. Craig St between
Fifth Ave and Winthrop St; the street front faces west. It is the second of a row of four attached flat-roofed brick
row houses: 207 (craig_207 hero, Crepes Parisiennes) N, then 209, then 211 (way/173057617, procedural) S, then the
Winthrop corner (way/173057618, "Michael J. Feigel, DMD"). Zebina Way (alley) is behind.

Tenant: **not confirmed from imagery.** Chrome was unusable in this pass (every tab reported 0x0 / script timeouts,
so no Google 3D obliques and no Street View were seen). Web listings: Yelp and several directories list
**Mark/Anthony Hair Salon** at 209 S Craig St (412-682-3670); a Keller Williams sale listing (MLS 1762462, updated
2026-09-05, $795,000) says the first and second floors were *previously* used as a hair salon and the whole building
is for sale or lease. So in late 2026 the storefront may be vacant, or the salon may still be there. **The facade pass
must check Street View (Sep 2026 panos, e.g. KVnCdWYCXabL7d6R5pYEtA right in front of 209, used by craig_207) for the
sign / vacancy before writing any SIGN text.** If it is vacant, use a `(...)` note or a "For Lease" sign only if it
can be read.

Architect / year: not found (19th-c. Oakland row house with a later storefront, the twin of 207's front). Height from
lidar: front roof 16.2-16.3 over sidewalk 6.05 = 10.2 m; two brick storeys + a slate mansard storey on the street.

Massing: `src/massing.py` (re-runnable, saves the .blend, runs the lidar check). Probes, all read-only:
- `src/grid.py`: height grids in G. `python blender/reference/craig_209/src/grid.py min|max|med|rng|n cell u0 u1 v0 v1 [zlo zhi]`.
- `src/prof.py`: profile along one axis inside a strip. `python .../prof.py u|v lo hi bin s0 s1 [zlo zhi]`.
- `src/fit.py`: the least-squares roof fits quoted below.
- `src/audit.py` (run in Blender): classifies the verify check's lidar-only cells by owner (`src/_audit.json`), then a
  raw-point roof check against the model.
- `src/_pts.npy`: the lidar points from ref.json.

## Frame

- World: X east, Y north, Z = NAVD88 - 272 m. DEM ring 1.5 m out: 5.56-6.22 (sidewalk ~6.05; the rear yard dips to
  5.4-5.8 at the S end). `Z_BASE` 5.26.
- Grid G = world rotated +5.07 deg CCW, **identical to craig_207's frame**, so the shared party wall is the same line:
  - `u = x cos + y sin`, `v = -x sin + y cos`; `x = u cos - v sin`, `y = u sin + v cos`
  - +u = east (rear, Zebina Way), -u = the S. Craig St front, +v = north (207). All tables below are in G.
- OSM outline in G: u -265.61..-249.51, v 133.80..139.92 (a rectangle).

## Measured (USGS 3DEP 2024 lidar, 16,583 returns in ref.json)

| Part | Measure | Evidence |
|---|---|---|
| N side | party wall with 207 at v 139.92 (= craig_207 V_S); roofs run on across it | grid.py |
| S side | party wall with 211 at v 133.80 (OSM); both chimneys straddle it | chimney returns |
| street front | cornice ledge z 13.72 from u -266.30 to -265.70, identical to 207; brick face set at u -265.98 like 207 | prof.py u |
| mansard | same as 207: foot 13.75 at u -265.65, top 16.17 at u -264.32 (62 deg) | prof.py u |
| dormer | gabled, v 136.70..137.90 (centre 137.30, a little N of the house centre 136.86), front face u -265.58, eaves 15.30, ridge 15.85 | 7 returns 0.6-1.3 m above the mansard plane |
| main flat roof | z = -700.468 - 5.50362 u - 0.010576 u^2 + 0.00594 v (376 returns, med abs res 0.029): 16.17 at the mansard top, crown 16.35 at u -260.19, 16.16 at u -256.02 | fit.py |
| roof ridge / skylight curb | u -260.15..-259.35, v 135.40..138.70, top 16.52 (34 returns 16.46-16.58, 0.12-0.23 above the fit) | raw points |
| roof hatch | u -258.25..-257.10, v 136.65..137.70, top 16.48 (13 returns) | raw points |
| small vent | u -262.05, v 137.6-138.0, top 16.6 (3 returns): facade detail | raw points |
| chimney A | u -262.75..-261.95, v 133.35..134.32 (straddles the S party wall), top 17.32 (11 returns 17.10-17.36) | raw points |
| chimney B | u -258.15..-257.25, v 133.40..134.48 (straddles), top 17.45 (14 returns 17.29-17.58) | raw points |
| S ell flat | u -256.02..-252.85, v 133.80..136.10, z 16.36 (40 returns, med abs res 0.04); the main roof runs on into it 0.2 m higher | fit.py |
| S ell pitch 1 | z = -157.739 - 0.67095 u + 0.03185 v (40 returns, med abs res 0.026): 16.21 at u -252.85 down to 14.16 at -249.85 (34 deg, falls E) | fit.py |
| S ell pitch 2 | z = -72.3147 - 0.34594 u (27 returns, med abs res 0.013): 14.16 at -249.85 to 13.44 at the eave u -247.90 (19 deg) | fit.py |
| S ell N edge | v 136.10 (16.39 max in the 136.00 bin, 14.29 in the 136.25 bin); the slope continues S across the party wall into 211 | grid.py |
| N shed | u -256.02..-250.05, v 136.10..139.92; z = -64.4794 + 0.53942 v - 0.019059 u (105 returns, med abs res 0.04): 15.82 at the 207 wall, 13.76 at the ell wall (falls S, 28 deg). Mirror of 207's shed (falls N): a butterfly over the party wall | fit.py |
| rear-edge strip | returns fall from 16.2 at u -256.15 to the shed plane by u -255.35 (S end 15.34 at -255.76, 14.80 at -255.54); modelled as a slope from 16.05 at u -256.02 | raw points |
| shed bump | 3 returns 15.40-15.44 at u -254.6, v 138.3-138.4, 0.42 above the shed (skylight or hatch?) | raw points |
| shed rear parapet | u -250.55..-250.05: flat top 15.92 over v 138.0..139.92 (11 returns 15.65-15.96); S of 138.0 the shed plane + 0.2 | raw points |
| rear low addition | u -250.05..-247.90, v 136.10..139.92, flat 9.53 (66 returns, med abs res 0.04); NOT in the OSM outline | fit.py |
| rooftop unit on it | u -249.5..-249.0, v 137.0..137.5, 10.2-10.3 (AC unit?), facade detail | grid.py |
| yard beyond | u -247.9..-245.5: mixed 8.1-9.9 returns (yard clutter / a lower shed, not modelled); 10-11 m beyond u -245.5 (fences, trees, 4609 Winthrop) | grid.py |

## Objects (collection `CRAIG_209_MASSING`, 12 meshes, 176 triangles)

| Object | Extent (G) | z | Notes |
|---|---|---|---|
| M_Main | u -265.98..-256.02, v 133.80..139.92 | 5.26 .. 16.35 | prism along v: brick walls to 13.75, a trim ledge, slate mansard face (u -265.65..-264.32), crowned membrane roof |
| M_Cornice | u -266.32..-265.96, full width | 13.20 .. 13.75 | cream box cornice (MAT_TrimWhite); brackets / dentils are facade detail |
| M_Chimney_A | u -262.75..-261.95, v 133.80..134.32 | 15.98 .. 17.32 | brick, 209 half only |
| M_Chimney_B | u -258.15..-257.25, v 133.80..134.48 | 16.00 .. 17.45 | brick, 209 half only |
| M_RoofRidge | u -260.15..-259.35, v 135.40..138.70 | .. 16.52 | membrane; likely a skylight curb or ridge vent (not seen in imagery) |
| M_RoofHatch | u -258.25..-257.10, v 136.65..137.70 | .. 16.48 | membrane |
| M_Dormer | u -265.58..-264.45, v 136.70..137.90 | 13.85 .. 15.85 | gable dormer: white-trim cheeks/face, slate roof |
| M_Ell_S | u -256.04..-247.90, v 133.80..136.10 | 5.26 .. 16.36 | flat run-on, then the two-pitch lean-to to the E eave 13.44 |
| M_Shed_N | u -256.04..-250.05, v 136.10..139.92 | 5.26 .. 16.05 | shed roof down to the S, steep strip at its W edge |
| M_Parapet_E_S / _N | u -250.55..-250.05, v 136.10..138.0 / 138.0..139.92 | to shed + 0.2 / 15.92 | rear brick parapet |
| M_Rear_Low | u -250.07..-247.90, v 136.10..139.92 | 5.26 .. 9.53 | one-storey rear addition (brick assumed) |

World coordinates (x, y): front centre at the brick face (-277.03, 112.82); front NW corner (-277.30, 115.87), SW corner
(-276.76, 109.77); dormer face (-276.67, 113.29, apex 15.85); chimney A (-273.17, 110.35, top 17.32), chimney B (-268.55,
110.84, top 17.45); roof ridge (-270.85, 113.56); hatch (-268.78, 113.86); ell eave SE (-258.75, 111.37) / NE (-258.96,
113.66); rear low addition NE corner (-259.30, 117.46); shed rear wall centre (-261.27, 115.36).

## For the facade pass

Imagery was not available in this pass, so everything below except the lidar geometry has to be confirmed in Street View.

- **Street (W) face** (s = 139.92 - v, 6.12 m wide). It is very probably the twin of 207's front: red running-bond
  brick (`MAT_BrickRed`), stone water table, two storeys to the 13.20 cornice, the cream box cornice with brackets
  (13.20-13.75, projecting 0.34 m), a slate mansard with the one gabled dormer (white trim, one sash), and three
  second-floor sash windows with cream lintels and sills (207's: 1.00 wide, sill 10.90, head 12.60). Check whether 209's
  ground floor is a storefront (hair salon) and where the door is.
- **Shared stoop: do not rebuild it.** craig_207 already models 209's half of the shared front landing: landing u
  -267.15..-265.55, v 138.80..139.92, top 6.68, then 2 treads (6.50, 6.32) down to the S to v 138.14, with a steel pipe
  rail (`MAT_MullionSilver`, cm_collide 0) on the street edge. 207's notes put 209's door next to 207's door at the N end
  of 209's front, in a stone door surround, up the same steps (door sill ~6.68, roughly v 139.9..138.8). Build 209's door
  to meet that landing (threshold 6.68-6.70) and leave the landing / steps / rail alone.
- **Sides:** both are party walls (207 N, 211 S); nothing to show except the chimney halves above the roof and the S
  ell's N wall / the shed's S end in the light well between them (v 136.10).
- **Rear (Zebina Way):** the shed's brick rear wall over the low addition with the parapet stepping down to the S at
  v 138.0; the S ell's E gable-end wall under the 19 deg eave at 13.44; the one-storey rear addition (roof 9.53, an AC
  unit on it near u -249.25, v 137.25). Materials unknown (brick assumed; 207's rear annex is tan siding).
- **Roofs:** dark rolled roofing (`MAT_RoofMembraneDark`) like 207. The ridge strip and hatch could be skylights.
- Materials (massing): BrickRed, Slate, RoofMembraneDark, TrimWhite (same names / values as craig_207). Reuse 207's
  facade names (Glass, WindowFrameGreen or a new trim colour, MullionSilver, TrimDark, Concrete) for the shared row.

## Uncertainties

- Tenant and every facade detail: no imagery was seen (see above).
- Brick face u -265.98 is inferred from 207 (cornice edge -266.30 minus the 0.34 m projection); OSM says -265.61.
- The rear-edge strip (u -256.02..-255.35 above the shed) is a guess at a steep transition that fits the returns.
- The S ell's lean-to continues across the 211 party wall; only the 209 part is built. Same for both chimneys.
- The rear low addition is outside the OSM outline; its E face (-247.90) is set at the ell's eave line, the last clean
  9.4-9.6 returns are at u -248.25. It may be a covered porch or a deck rather than an enclosed room.

## Lidar check (`node scripts/hero.mjs verify craig_209`, report `hero/verify.json`)

- roof_residual_median_abs 0.094 m, p95 0.22 m (23 compared cells), bias -0.094 (the 1 m max-surface DSM sits a little
  above the median returns on this flat roof). cells_model_only_beyond_1m 0. iou_osm 0.868. Model max 17.45 (chimney B),
  DSM max in the footprint 17.44.
- iou_lidar_tolerant 0.420: gate and target missed, as for craig_207 / craig_205. All 224 lidar-only cells are other
  structures inside the check buffer (`src/audit.py`, `src/_audit.json`): 207 S. Craig way/173057615 (102 inside + 10
  next to its outline), 211 S. Craig way/173057617 (73 + 8), the Winthrop corner way/173057618 (5), 205 S. Craig (2), and
  24 on open ground (S. Craig poles, wires, street trees, rear yard clutter). None inside 209's own outline. Export
  needs `--accept-iou` with that reason.
- Raw-point roof check (`src/audit.py`, every return over the model above z 12.5): 1,020 returns, 5 more than 1.5 m above
  (tree / wire); the rest median |res| 0.043 m, p90 0.226, bias 0.015. The misfits > 0.6 m are wall-face returns down
  the chimney sides at the party line (-0.8..-1.1), returns just below the rear-edge strip (-0.7..-0.8), the 0.42 m
  bump on the shed (+0.63) and two wall-face returns at the shed's rear (-1.2..-1.4).

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/craig_209.blend --python blender/reference/craig_209/src/facades.py` re-execs massing.py,
recolours the street cornice dark, rebuilds every other child collection of `CRAIG_209`, box-UVs, prints stats, runs the
lidar check and saves. Pre-pass backup: `src/_pre_facades.blend.bak`. Walls get a skin 0.12 m proud of the massing face
with the openings revealed back to the glass (0.03), so the massing stays the shadow / collider source and the roof fit
is unchanged. `src/render_ctx.py` renders a view with the craig_207 / craig_205 glbs imported for context (never saves).

### Evidence (reference only, nothing saved or traced)

- Street View **Sep 2026**, pano KVnCdWYCXabL7d6R5pYEtA, headings 75 / 80 / 85, fov 60-90. The camera stands on the far
  side of S. Craig, ~16 m out, opposite the 209/211 party line (the URL lat/lon puts it 7 m out; the image scale says
  ~16 m). Vertical calibration: a pitched-camera fit (pitch 12, eye 6.57, distance 16.2) on craig_207's second-floor
  sill 10.90 / head 12.60; it then gives the cornice bottom 13.28 (model 13.20) and the sidewalk 5.88 (DEM 6.0).
  Horizontal: ~73 px/m between the N party line (the joint of the twin door surrounds, green 207 / grey 209) and the dark
  downspout on the S party line, with the 12 deg pitch convergence corrected at the second floor.
- **Tenant: none.** The ground floor is vacant: a realtor's board "FOR SALE / Jean Ou / kw Steel City" stands in the S
  window (matches the Keller Williams listing, updated 2026-09-05). Mark/Anthony Hair Salon has gone; no salon sign.
- Rear: not visible from any public pano. Zebina Way (Nov 2020, O7RUa_1Z6vzTMUImc-D7-Q) sees only 207's deck and the
  white block building in front of 209's yard; Winthrop St (Nov 2024, HqMB4e7bWasaoYUjQIHGXA) sees 211 / the corner house
  and the tree. Google 3D obliques did not load to the right place in this session. Every rear opening is ASSUMED.

### Street (W) face, s = 139.92 - v (6.12 m)

- **Portal** (209's half of a twin portal centred on the 207 party wall; 207's half is green): grey-painted stone
  (`MAT_StoneGrey`, new) pilasters s 0.00..0.34 and 1.34..1.70 with bases and console capitals; architrave 9.24-9.39,
  frieze 9.39-9.82 with a small lamp, cornice 9.82-10.00, a dark cap sloping back to 10.20 (`MAT_TrimDark`).
  Door opening s 0.34..1.34 (v 139.58..138.58), sill 6.68 (= 207's landing), head 9.24: one full-glass door in grey
  aluminium (`MAT_MullionGrey`), transom bar 8.96, "209" in gold on the transom glass (`SIGN_2`). Black mailbox on the S
  pilaster (7.95-8.25). Concrete threshold 6.62-6.70.
- **Shop windows** s 2.45..3.49 and 4.48..5.64, sill 7.54, head 9.43: single fixed panes in grey aluminium (the S one with
  a rail at 8.16 where the board ends); light grey stone sills (0.11) and thin lintels (0.10), `MAT_Concrete`.
  `SIGN_1` = the realtor's board inside the S window, 8.22-9.33.
- **Water table**: stone (`MAT_Concrete`) to 6.73, 0.03 proud of the brick skin, cut at the door; two glass-block
  basement lights (`MAT_GlassBlock`, s 2.55..3.39 and 4.62..5.50, sidewalk + 0.03 to 6.50) with block joints, and a small
  grey vent at the foot of the S one.
- **Second floor**: three white 1-over-1 replacement sashes (`MAT_TrimWhite` frames), 1.02 wide, centres s 1.20 / 3.17 /
  5.17, sill 10.90, head 12.60 (level with 207's), grey stone sills and 0.20 m lintels.
- **Cornice**: dark grey sheet metal, unlike 207's cream one: the massing `M_Cornice` and the ledge face on top of the
  wall (`M_Main` slot 3) are recoloured `MAT_TrimDark` by facades.py; end brackets and a bed moulding (12.88-13.20) added.
  The real one is dented / holed near the S end (not modelled).
- **Downspout**: dark, s 5.95..6.06 on the S party line, cornice to sidewalk, with a shoe.
- **Mansard**: slate (massing); the white gabled dormer (lidar position, s 2.02..3.22) with a white 1-over-1 sash in white
  casing and rake boards; a white leader pipe down the slate at s 5.88.
- The arched gangway just S of the downspout (and the bricked-up window over it) belongs to **211**: its brick and the
  dentil frieze of 211's cornice run over it. Not modelled here.

### Rear (E) and roofs (ASSUMED openings, brick as the massing)

- One plane at u -247.90: the S ell's end wall (v 133.80..136.10, to the 13.44 eave, white fascia / gutter) with two
  1-over-1 sashes (7.10-8.65, 10.45-12.05, ASSUMED); the one-storey addition (v 136.10..139.92, to 9.53, concrete coping)
  with a back door on a concrete step (s 2.85..3.80 = v 136.65..137.60, ASSUMED) and one sash (ASSUMED).
- Shed rear wall (u -250.05) above the addition roof: brick skin to the parapet line (shed + 0.2 S of v 138.0, flat 15.92
  N of it) with one small sash at v 138.25..138.95, 10.95-12.35 (ASSUMED).
- Roofs: stone caps on the two chimney halves (top +0.02 over the lidar tops), concrete copings on the rear parapet
  (sloped and flat), a galvanised lid on the roof hatch (16.48-16.52), the small vent stack on the main roof (16.6,
  lidar), a metal hood on the shed's 0.42 m bump (15.42, lidar), the AC unit on the addition roof (10.22, lidar). The
  raised strip across the main roof (16.52) stays plain membrane (skylight or ridge vent: not seen).

Collections: `FACADE_W` (street skin, portal, sills, lintels, water table, cornice brackets, dormer face), `FACADE_E`
(rear skins, fascia, coping, back step), `ENTRY` (threshold block), `ROOFS` (caps, copings, hatch lid, hood, AC),
`TRIM_DETAIL` (frames, door, glass-block joints, lamp, mailbox, downspout, leader pipe, vent; cm_collide 0),
`SIGN_DETAIL` (SIGN_1, SIGN_2).

Materials (11): BrickRed, Slate, RoofMembraneDark, TrimWhite (massing) + Glass, MullionGrey, MullionSilver, TrimDark,
Concrete, GlassBlock (shared names / values) + StoneGrey (new: the grey-painted door surround).

### Entrances

| Entrance | Faces | Where (G / world) | Sill | Approach |
|---|---|---|---|---|
| Main (vacant storefront / upper floors) | S. Craig St sidewalk (W) | door s 0.34..1.34 = v 139.58..138.58 at u -265.98 (skin -266.10); world centre (-277.23, 115.03) | 6.68 (207's landing), threshold 6.70 | craig_207's shared stoop: landing u -267.15..-265.55, v 138.80..139.92 (+ 207's own N of 139.92), top 6.68; 2 treads 6.50 / 6.32 down to the S to v 138.14, sidewalk 5.97-6.07; galvanised pipe rail on the street edge. A concrete threshold block in this model (v 138.50..138.80, u -266.50..-265.98, top 6.68, one 0.18 riser over 207's first tread) carries the landing under the door's S jamb. Walk in from the S foot of the steps (u -266.6, v 137.9 = world (-277.74, 113.80)) heading N, or from 207's N steps. |
| Rear (ASSUMED) | the back yard / Zebina Way (E) | addition E face u -247.90, v 136.65..137.60; world (-259.05, 114.68) | grade ~6.1 + 0.17 | one concrete step 0.52 deep |

### Landscape hand-off

- The stoop is craig_207's (both halves); nothing to add unless 207's landing is extended (below).
- The gangway arch S of 209's downspout is 211's (way/173057617; craig_211 lane): a ~1.0 m arched passage through 211's
  N end at about v 132.6..133.6, its floor at the sidewalk, leading to the rear yards.
- The rear yard between the addition (u -247.90) and the Zebina Way building: low sheds / clutter (lidar 8.1-9.9) and
  fences, not modelled.

### Sign style wishes (for `data/signs.json` at integrate; not edited by this lane)

- SIGN_1: `FOR SALE\n^Jean Ou\n^^kw Steel City`: realtor board, white `sans-bold` "FOR SALE" on a black header band in
  reality, the rest dark text on white: `colour #1a1a1a`, `background #f2f2ee`, align center. Temporary (Sep 2026).
- SIGN_2: `209`: gold `serif` (#c9a54a) on the dark transom glass, background none, align center.

### Least certain

- **Door vs 207's landing**: the door measured to s 1.34 (v 138.58); 207's model ends the shared landing at v 138.80 with
  its first tread below. The real landing seems to run to about the S pilaster (s ~1.6, v ~138.3) before the steps go
  down; the threshold block bridges the gap without rebuilding 207's stoop. If 207 is re-exported, extending its 209 half
  to v ~138.3 would be truer (then the block can go).
- **Portal heights vs 207**: this pass's calibration puts the twin portal's head at 9.24 and its cornice top at 10.0-10.2;
  craig_207 put the same shared entablature at 9.05 / 9.68 / 9.98 (linear scale from the cornice datum, which reads the
  lower storey ~0.2 m short under a pitched camera). The two halves meet at v 139.92 with a ~0.2-0.3 m step.
- Window positions +-0.15 m (one pano, pitched); dormer position is the lidar's (Street View suggests it may sit ~0.3 m
  further S).
- Every rear opening and the rear fascia are assumed; the rear might be partly porch / deck.

### Lidar check after the facades

roof_residual_median_abs 0.094, p95 0.22, bias -0.094 (unchanged), cells_model_only_beyond_1m 0, iou_osm 0.861,
iou_lidar_tolerant 0.422 (was 0.420; the same neighbour / street cells as the massing audit, needs `--accept-iou`),
model_max_z 17.47 (chimney B cap; lidar 17.45, DSM 17.44). Stats ok: 1432 tris, 11 materials, SHADOW 176 / 3000,
COLLIDER 948 / 16000, signs SIGN_1, SIGN_2.

### Render check (`renders/f_w.png`, `f_sw.png`, `f_stoop.png`, `f_door.png`, `f_e.png`; eye 1.6 m over REF_terrain, 207 / 205 glbs imported by `src/render_ctx.py`; cameras in `renders/_views.txt`)

- f_w (head-on from the far kerb, like pano KVnCd h85): bay rhythm, portal, windows, water table, dark cornice, dormer and
  downspout match the pano. The step between 207's lower portal entablature and 209's is visible at the party line (see
  "Least certain").
- f_stoop / f_door (from the N steps and the S kerb): the door sits on 207's landing, the threshold block covers the S
  jamb, 207's galvanised rail runs in front; mailbox and lamp read.
- f_sw (from the S on the sidewalk): the S end shows the bare massing side until 211 is modelled.
- f_e (rear yard): assumed openings only.
- Note for render_view.py: pass an absolute `--out` path; a relative one is written under `C:\` (moved back here).
