# Phipps Center for Sustainable Landscapes (`phipps_csl`): massing notes

OSM: way/392348779 (`building=yes`, "Center for Sustainable Landscapes", 1,036 m²). **Not CMU**: the manifest
needs `"cmu": false` (data/heroes/README.md). Phipps Conservatory's net-zero education, research and office building
(The Design Alliance Architects, opened 2012; Living Building Challenge, LEED Platinum, WELL Platinum, SITES
Platinum). It is cut into the hill SW of the conservatory (hero `phipps_conservatory`, whose Tropical Forest wing and
exhibit hall stand just N/NE): the lagoon side (S/SW) is two storeys above the lower grade (0.2-0.5), the hill side
(N/NE) is at grade with the level-2 roof (upper grade 8.6-9.0 along the north edge). No other OSM building or part lies
inside the outline, so `hideProcedural` stays empty. Neighbours in ref.json: Phipps Conservatory relation/2785563
and relation/18260908 (separate hero), Botany Hall way/1581787346 (90 m E).

Published facts (PSU AE thesis "Building Statistics", 2012): 24,350 GSF, **3 storeys, all above grade**:
level 1 11,209 sf, level 2 11,151 sf, level 3 1,990 sf. Steel frame (W12/W16, HSS columns) on a concrete
foundation / retaining wall against the hill. Facade: **reclaimed barn siding** over battens; low-E 2/3-pane krypton
glazing; light shelves, louvres and overhangs, BAS-controlled moveable sunshades. Roof: TPO under a **green roof**
(edible / permaculture garden on part of it). Sources:
- https://engr.psu.edu/ae/thesis/portfolios/2012/DWZ5012/Building%20Statistics.html
- https://www.architecturalrecord.com/articles/7905-center-for-sustainable-landscapes
- https://phipps.conservatory.org/csl
- https://sustainablesites.org/phipps-center-sustainable-landscapes

Script: `src/massing.py` (re-runnable, runs the lidar check, saves). Helpers: `src/topview.py` (renders/dsm.png,
renders/pts.png, writes `src/_pts.npy`; needs `uv run --with matplotlib --with numpy`), `src/zmap.py` (world raster),
`src/frame.py` (`fp` = OSM outline in frame B, `ras` = raster in frame B), `src/mask.py` (char mask of a z band),
`src/prof.py` (percentile profiles), `src/verify_cells.py` (headless Blender: lidar-only / model-only cells to
renders/cells.json + building-only IoU), `src/cells_plot.py` (renders/cells.png).

## Frame
Frame B, TH = -31.0 deg from east (OSM long edges -31.0 / -31.1 deg):
`u = x cos + y sin` (WNW -> ESE along the bar), `v = -x sin + y cos` (SSW -> NNE).
`x = u cos - v sin`, `y = u sin + v cos`. **-v is the lagoon / south face** (all glass), +v is the hill.
The east parts follow the world axes instead: north-wing edges x -265.15, y -737.1, x -244.8 / -243.95 and the
roof monitor (x -253.6..-247.6, y -752.1..-745.6).

## Lidar fit (hero/verify.json)
- roof residual median **0.03 m**, p95 **0.20 m**, bias -0.01; `cells_model_only_beyond_1m` **0**.
- `iou_lidar_tolerant` **0.758: needs `--accept-iou` at export.** The CSL is ringed by tree crowns inside the
  verify's 6 m band, which the lidar can't separate (see `renders/cells.png`, red = lidar-only):
  a continuous row of trees 3-5 m off the south face (z 3-9.4, p10/p90 spread ~4 m at every u: vegetation, not a
  canopy), small trees / shrubs in the north court between the NW arm and the north wing (z 3-7.5, same spread),
  tall crowns on the hill N of the outline (11-16), and crowns E of the east wall (11-12).
  **Inside the OSM outline the tolerant IoU is 0.996** (1,017 cells, 4 lidar-only, 0 model-only); the 4 are crown
  overhang at the north wing's NE corner (x -250..-248, y -738..-737, DSM 11.3-12.7). Within 2 m of the outline
  it is 0.949 (65 lidar-only, all the south tree row and court planting).
  Suggested waiver: "tree crowns ring the CSL inside the 6 m verify band (south tree row 3-5 m off the glass face,
  court planting, hillside crowns); inside the outline the tolerant IoU is 0.996 with 0 model-only cells".

## Volumes (`PHIPPS_CSL_MASSING`, 11 objects, 176 tris; SHADOW 176 / COLLIDER 176)
Bases at -0.3 (below the lower grade); rooftop volumes start at 8.9 under the 9.0 green roof.

| object | plan | z | notes |
|---|---|---|---|
| `M_Bar` | frame u 129.6..180.0, v -790.55..-777.4 (50.4 x 13.15 m) | -0.3..9.0 | levels 1-2. Green roof 8.97-9.00 with a 9.2 parapet lip on the S and N edges. OSM S edge is -789.85 and W end 128.7: lidar puts the S wall at -790.55 and the W wall at 129.6 |
| `M_SunshadeS` / `M_SunshadeE` | S: u 128.8..180.8, v -792.0..-790.55; E end: u 180.0..180.8, v -790.55..-781 | 6.85..7.05 | the horizontal shading shelf "wrapped around the facade": 1.45 m deep, flat at 7.0 +- 0.05, overhangs the W end by 0.8 m and wraps the E end |
| `M_NorthWing` | world polygon: bar N edge u 153.8..180 -> u 153.8 to v -770.9 -> x -265.15 to y -737.1 -> x -244.8 to y -746.65 -> x -243.95 to y -750 -> bar E end (u 180, v -771.9) | -0.3..9.0 | the deep east half of levels 1-2, backed into the hill; its roof is at the upper grade (planted / paths). Lidar 9.0 ends at y -737.5..-738 (OSM -736.4) |
| `M_Level3` | frame W u 158.5, S v -779.35, E u 179.3 (to v -771.6), NE corner on world x -243.65 (to y -748.7), N edge along the monitor's N face (y -745.6) then v -770.3 back to u 158.5 | 8.9..12.85 | the 1,990 sf third floor; white TPO roof 12.80-12.91. Its floor is at the upper (hill-side) grade, so it is most likely the entrance / lobby level from the conservatory side (not confirmed) |
| `M_Monitor` | world x -253.6..-247.6, y -752.1..-745.6 (6.0 x 6.5) | 12.75..14.6 (N) -> 16.1 (S) | raised roof monitor flush with the level-3 N wall; roof one plane rising to the S (lidar 14.57 at y -745.8 .. 16.07 at y -751.8, flat across x), dark PV on it in imagery. N face likely clerestory glazing |
| `M_StairSE` | frame u 178.0..180.5, v -775.5..-771.9 (OSM notch u 178.6..180.0, v -775.15..-771.8) | -0.3..14.05 | stair / lift tower at the SE corner, lidar 13.7-14.0, rises 1.2 m over the level-3 roof |
| `M_ArmNW` | frame u 127.5..137.8, v -777.4..-772.9 (OSM N edge -772.3) | roof 9.85 (u 127.5..130.0), rising 0.65 m/m to 12.15 at u 133.55, flat to 137.8 | the NW arm on the court side; the sloped part reads as a stair / ramp up the hill (cascading white boxes in imagery) |
| `M_RoofHouse` | frame u 129.6..141.5, v -783.1..-780.3 | 8.9..11.7 | white rooftop box(es) on the bar's NW end (head house / mechanical) |
| `M_RoofHouse2` | frame u 129.6..134.4, v -780.3..-777.4 | 8.9..10.8 | lower white box N of it, against the arm |
| `M_RoofVent` | frame u 145.4..147.6, v -782.0..-779.5 | 8.9..10.25 | small rooftop box (skylight / vent) |

Bar corners in world (`W(u, v)` in massing.py): SW W(129.6, -790.55) = (-296.1, -744.4),
NW W(129.6, -777.4) = (-289.3, -733.1), SE W(180.0, -790.55) = (-252.9, -770.3), NE W(180.0, -777.4) = (-246.1, -759.1).

## For the facade pass
- **South / lagoon face (v -790.55, 50 m)**: two storeys of glazing (curtain wall, `*Glass*` material, e.g.
  `MAT_CSLGlass` already in the file) with mullions; floor line ~4.6; the 7.0 shelf crosses level 2 (light shelf /
  sunshade), plus BAS-controlled exterior sunshades / louvres. Imagery (SW oblique) reads as horizontal light bands
  over dark glass along the whole face. A dense tree row stands 3-5 m in front of it.
- **Ends and north face**: reclaimed barn siding (`MAT_WoodCladding`, weathered grey-brown; the W end reads dark
  charcoal grey in imagery) with punched windows; the W end shows 2 storeys plus the rooftop boxes.
- **Level 3 block**: siding + glazing; the monitor's N face is probably clerestory glazing; PV on the monitor roof.
- **Roofs**: `MAT_GreenRoof` on the bar and the north wing with paved paths (imagery: diagonal paths / beds on the
  bar roof), 9.2 parapet lip; white `MAT_RoofMembrane` on level 3, the rooftop boxes and the NW arm.
- Floor heights: level 1 ~0.4 -> level 2 ~4.6 -> roof 9.0; level 3 floor ~9.0 -> roof 12.85.
- Entrances: not confirmed. Likely the level-3 block from the hill-side grade (~8.9) and a level-1 entrance on the
  lagoon side / E end (paths and stairs run down the E side to the lagoon in imagery).
- Lettering: none seen in the obliques; any sign must be a `SIGN_<n>` panel with real wording (real font glyphs),
  or a `(...)` note.

## Uncertainties
- The NW arm's sloped roof (stair vs. ramp vs. stepped boxes) and the exact split of the NW rooftop boxes.
- The north wing's NE quarter (x -251..-244, y -746..-737): lidar is mixed with crowns (9-12); kept at the OSM outline
  and 9.0, which gives 0 model-only cells.
- Whether the 7.0 shelf is solid (lidar is dense and flat: modelled solid) or a louvre.

## Integration reminders (from the workflow notes)
- Manifest: `"cmu": false`.
- After integration: `uv run --project pipeline python pipeline/tree_hero_clash.py --hero phipps_csl --fix`, then
  `uv run python build_landscape.py` in pipeline/, re-check, and commit the tree fix. Expect clashes with the south
  tree row (crowns over the 7.0 shelf) and the court planting.

## Facades (pass 2, `src/facades.py`)
Re-runnable: `blender -b blender/phipps_csl.blend --python blender/reference/phipps_csl/src/facades.py` (re-execs
massing.py without verify/save, rebuilds every other child collection, box UVs, lidar check, saves). 4,860 tris
(massing 176), 32 objects, 11 materials, SHADOW 176 / COLLIDER 3,052 tris; `hero.mjs stats` ok.

Lidar check after the pass (`hero/verify.json`): roof median 0.03 m, p95 0.19 m (massing: 0.03 / 0.20), bias 0.00,
`cells_model_only_beyond_1m` 0, `iou_lidar_tolerant` 0.7676 (massing 0.7577; the copings and fascias filled a few
edge cells). The IoU gate still needs `--accept-iou` (trees, see above). A first try with 0.35 m raised planting beds on
the green roof pushed p95 to 0.38 (the lidar reads the planted roof flat at 8.96-9.00), so the beds were dropped.

Imagery: Google Maps 3D obliques (SSW low, SSW high, WNW along the bar, ESE over the east end), one render-lock burst.
**No Street View exists on the Phipps grounds after construction** (the only pano near the lagoon is Jul 2007, a dirt
slope before the CSL), and no published photo was opened, so eye-level comparison was against the obliques only.
What the obliques show: the lagoon face reads as stacked horizontal light bands (roof fascia, the 7.0 shelf, a floor
band at ~4, a lower band near 3.5, a plinth) over dark glass; level 3, the NW rooftop boxes / arm and the stair tower are
white; the monitor roof is a dark panel grid (PV); the bar roof is planted with light paved paths, a perimeter walk
inside the south parapet, a diagonal path and a paved area before level 3. No legible lettering anywhere: no `SIGN_`.

Collections (children of `PHIPPS_CSL`):
| collection | objects | what |
|---|---|---|
| `FACADE_S` | `F_S_Bands`, `F_S_Glass` | lagoon curtain wall, 34 bays (1.48 m): glass 0.55-3.95 (L1), 4.75-6.85 (L2 vision), 7.05-8.25 (clerestory over the shelf); concrete plinth -0.3..0.55; aluminium floor fascia 3.95-4.75 and roof fascia / parapet 8.25-9.25 (both 0.14-0.16 m proud of the glass, ends run 0.16 m past the corners) |
| `CURTAIN_DETAIL` (cm_collide 0) | `F_S_Mullions` | mullions 6 x 12 cm per bay line, L1 transom at 2.65 |
| `SHADE_DETAIL` (cm_collide 0) | `F_S_Sunshade` | L1 exterior sunshade: 4 aluminium blades 0.22-1.03 m out at 3.55-3.66 with outriggers every 4 bays; aluminium nosing under the 7.0 shelf's edge |
| `FACADE_E` | `F_E_Bands`, `F_E_Siding`, `F_E_Glass` | the curtain wall wraps 9.55 m round the SE corner (to the shelf's east return, v -781) with the **entrance doors** (pair, 1.8 m, dark frames, grade 0.35) in its level-1 storefront; the rest of the bar's east end in barn siding (1 window per storey); the north wing's east faces in siding with windows only where the sill clears the DEM grade by 0.4 m (the hill rises to 9.0 there); the white stair tower with a full-height slot window on its east face and a coping at 14.05 |
| `FACADE_W` | `F_W_*` | the bar's west end in siding, 2 L1 + 3 L2 windows; the white NW arm (west face with a tall stair window, north face following the 9.85 -> 12.15 roof slope) |
| `FACADE_N` | `F_N_*` | the bar's north face on the court (grade 0.5): 4 + 4 windows 2.6 m wide (2 x 2 lights); the wing's west face, NW diagonal and north edge (grade 0.8 -> 9.0) in siding with grade-checked windows |
| `LEVEL3` | `F_L3_*` | white panel skin (0.08 m) of level 3: south ribbon of 8 windows 9.9-12.0, the 2nd one a **glazed door to the roof garden** (9.05-11.6); one window on the east face; punched windows on the north/west faces; coping 12.85-13.0; the monitor's clerestory band 13.05-14.35 on all four faces with mullions every ~1.5 m |
| `ROOFS` | `R_Roofs` | paved walk inside the south parapet (v -789.8..-788.6), diagonal path to level 3, level-3 terrace, a paved strip west of the vent box; coping on the rooftop boxes; 8 PV modules (2 x 4) on the monitor roof following its 14.6 -> 16.1 slope |
| `WINDOW_DETAIL` (cm_collide 0) | `F_*_Frames` | window frames, mullions, transoms, projecting sills, door frames and push bars |

Construction: the siding / white-panel walls are skins 0.15 m (siding) or 0.08 m (panel) proud of the massing face with
rectangular openings and real reveals; the glass sits 0.03 (0.02) m off the massing face, so windows are recessed
0.12 (0.06) m. Massing repaint: shelf (`M_Sunshade*`) aluminium; `M_Level3`, `M_Monitor`, `M_StairSE`, `M_ArmNW`,
`M_RoofHouse*` walls white panel. Materials (shared names): `MAT_GlassDark`, `MAT_AluminiumPanel`, `MAT_MullionSilver`,
`MAT_WoodCladding`, `MAT_WhitePanel`, `MAT_Concrete`, `MAT_MullionDark`, `MAT_Paving`, `MAT_GreenRoof`,
`MAT_RoofMembrane`, `MAT_SolarPanel` (`MAT_CSLGlass` from massing.py is no longer assigned).

Renders (`renders/fac_*.png`, EEVEE, `--hide-ref`, eye 1.6 m over the DEM): `fac_lagoon` (from the lagoon path SSW),
`fac_se` (SE, the entrance corner), `fac_court` (north court), `fac_nw` (NW, the arm and west end), `fac_oblique`
(high SSW, to compare with the Google oblique: the band rhythm and roof paths match).

Facade uncertainties (for the review):
- Window counts / sizes on the siding faces (west end, court, wing, level-3 north) are not from imagery (trees hide them
  in the obliques); they follow the storey lines and DEM grade.
- The entrance location (east end, lagoon level) and the level-3 roof-garden door are plausible, not confirmed.
- The level-1 sunshade (blades at ~3.6) reads as a light band in the oblique but its depth / blade count are guesses.
- The NW arm's stair window and the stair tower's slot window are guesses; the arm may be a stepped / ramped volume.
- No guard rail was modelled on the green roof (none visible in the obliques; the 9.25 parapet is low).

## After review (export pass)
The facades were rebuilt from published photos (see REVIEW.md, "Fixes after review"). The facade description above
is superseded: lagoon level 1 is fibre-cement panel with a clerestory under a 2.9 canopy, level 2 is wood with one ribbon
window, the SE level 1 is recessed under the wood box, there is a glazed stair and a concrete tower, level 3 is a
glass pavilion set 1 m inside the lidar roof edge, there is `SIGN_1`, and the roof has a guard rail. Massing gained
`M_BarL1`, `M_L3Roof` and `M_StairGlass`, and `M_Level3` is now the inset `L3_IN`.
