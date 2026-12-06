# Carnegie Music Hall, `carnegie_music_hall`: massing notes (pass 1)

OSM `way/154257484`, 4400 Forbes Ave (operator Carnegie Institute, amenity theatre). **Not CMU** (`cmu:false`).
Only this outline is in scope: the Music Hall end of the Carnegie Institute, at the corner of Forbes Ave and
Schenley Drive Extension. It abuts two other lanes on the same complex: the **Carnegie Museum of Natural History**
(`way/154257481`) on the east and the **Carnegie Library** (`way/31899524`) on the south. The existing
`carnegie_museum_of_art` hero is further east and does not touch this outline.

## Facts (published)

- The Library and Music Hall building was dedicated on 5 Nov 1895. The 1907 expansion (Longfellow, Alden & Harlow) added
  the Halls of Sculpture and Architecture and the Music Hall's **marble foyer**. Sources describe "Venetian towers"
  on either side of the Music Hall entrance. The hall seats about 1,900 in a rose-and-gilt interior. A renovation of
  about $8–9 M finished in March 2024 (seats, HVAC, murals).
- Sources for the manifest:
  - https://carnegiemuseums.org/carnegie-magazine/spring-2024/restoring-a-palace-of-music
  - https://trustarts.org/venues/carnegie-music-hall
  - https://triblive.com/local/carnegie-museum-and-library-complex-in-oakland-turns-125-years-old-thursday
  - USGS 3DEP lidar (2024)

## Frame and lidar

Plan frame **TH = 18.5°** (CCW from east). This is the Carnegie Institute grid, the same frame as
`carnegie_museum_of_art` and `carnegie_natural_history`: **u** runs ENE along Forbes Ave and **v** runs NNW
(+v = the Forbes front). `x = u cos TH − v sin TH`, `y = u sin TH + v cos TH` (helper `W(u, v)` in `src/massing.py`).
The OSM outline is drawn about 1.3° off this grid: it fits TH 17.2. At 17.2 the auditorium's west eave drifts 0.75 m
along its length, while at 18.5 the eave and the NH wall are straight to 0.1 m. So OSM is up to 1.6 m out at the
corners: the NW notch is 2 m west of the real pavilion, and the west walls are 0.6–1.6 m inside OSM.
The ref stage's lidar covers the whole outline (the AOI now reaches x = −600), so no ref extension is needed, unlike the CMOA.

Every number is a robust plane fit on the points (`src/fit_planes.py`). The median |r| is 0.02–0.05 m on every roof face.

## Massing objects (`CARNEGIE_MUSIC_HALL_MASSING`, 14 objects, 200 tris)

| Object | Plan (u, v) | Heights (z, local) | Notes |
|---|---|---|---|
| `M_Pavilion` | u −512.6..−488.1 × v −4.7..8.5 | flat **20.31** (point median 20.28) | Forbes entrance pavilion, centre u −500.35. World front centre (−477.2, −150.7) |
| `M_PavPier_W/E` | u −512.6..−506.6 / −494.1..−488.1, to v **9.5** | 20.31 | the corner bays project 1 m (the "towers" flanking the entrance) |
| `M_StatueBase_W/E` | u −511.2..−507.0 / −494.2..−490.0 × v 2.5..8.0 | 22.6 | pedestals of the two **dark bronze sculpture groups** on the pavilion corners. Points reach 26–27 (the figures) |
| `M_PavRear` | u −514.3..−486.4 × v −4.7..2.9 | 20.2 | wider block behind the front |
| `M_PavAttic` | u −513.0..−488.0 × v −6.5..2.0 | 20.2 → 24.4 | attic under the hip |
| `M_PavHip` | over the attic | ridge **26.53** at v −2.42, u −508.4..−491.8 | hipped **skylit** roof over the foyer. Planes: N `25.161 − 0.5668 v`, S `27.956 + 0.5899 v`, W `310.192 + 0.5579 u`, E `−248.646 − 0.5595 u` |
| `M_Foyer` | u −523.9..−483.5 × v −26.0..−4.7 | cornice **20.2** | Forbes-range block (1907 foyer / stairs). The west face is 5 m proud of the auditorium. North face at v −4.7, west and east of the pavilion |
| `M_FoyerAttic` | u −521.0..−483.5 × v −25.0..−6.5 | 20.2 → 24.4 | the 20.2 cornice ledge runs 2.9 m wide on the west (u −523.9..−521.0) and 1.8 m on the north |
| `M_FoyerHip` | eaves N −6.39, S −24.43, W −519.96 (z 24.4) | ridge **29.63** at v −15.47, u −511.0..−490.8 | big hipped **skylit** roof. Planes: N `20.715 − 0.5765 v`, S `38.666 + 0.584 v`, W `327.642 + 0.5832 u`, E mirror (slope 0.5832 from the ridge end −490.8) |
| `M_RangeRoof` | u −492.0..−483.5 × v −24.5..−6.5 | ridge 28.42 at v −15.12 | the NH Forbes range roof inside this outline. The foyer's east hip face dies into it along a 45° line from (−489, −16) to (−483, −10). The section is copied from NH's `M_Front_W`, so the roof is continuous across the party line |
| `M_Auditorium` | u −518.9..−483.2 × v −62.9..−26.0 | eaves 16.97 (W), 18.12 (E gutter); ridge **25.94** at u −499.83 | the hall. Gable along v with planes W `260.807 + 0.4699 u`, E `−208.985 − 0.4700 u`. Plain pale metal roof (no glazing in the imagery) |
| `M_Monitor` | u −504.2..−495.5 × v −62.9..−25.0 | eave 25.12, ridge **27.15** at u −499.88 | raised ridge monitor / clerestory the full length of the hall, with vertical sides about 1.2 m above the main slopes. Planes W `263.661 + 0.4731 u`, E `−205.148 − 0.4647 u` |

Bases: DEM minimum under each part − 0.6.
Materials: `MAT_Sandstone` (0.62, 0.58, 0.50) and `MAT_MetalRoof` (0.42, 0.42, 0.40) **use the same values as
`carnegie_natural_history`**. `MAT_Bronze` is defined for the facade pass (sculpture groups) but is not used yet. Note for
integration: `carnegie_library_oakland` currently uses `MAT_Sandstone` (0.62, 0.55, 0.44), so the three Carnegie heroes
should agree on one value. The auditorium roof reads paler than the skylit hips in Google 3D. The facade pass may give
the hips a glazing band (`MAT_SkylightGlass`, as NH / Library use) and keep the auditorium plain metal.

## Joins with the parallel lanes

- **East (Natural History)**: the party line is **u = −483.5**, the same as NH's `PARTY_W`. The foyer hip, range stub,
  attic and foyer body are cut there. NH's `M_Front_W` continues the range roof from −483.5 with the same section
  (24.24 / 28.42 / 24.4). The auditorium ends at its own east eave gutter, **u −483.2** (lidar). East of it, NH's
  `M_WestStrip` (−483.8..−481.3, top 18.8) covers the 0.3 m overlap and the gutter strip up to NH's hall wall at
  u −479.4 to −481.3.
  Cornice levels match: 20.2 on both sides. The NH north face is at v −6.6 (FACE_W) but mine is at v −4.7: the lidar
  shows 20.2 returns out to v −4.5 for u −488..−479. That is a 1.9 m step at the party line on the Forbes face, which
  the facade pass or review should check in Street View.
- **South (Library)**: the auditorium's south gable end is at **v −62.9**. There the points leave the
  auditorium planes, and the library roof starts at 20.2–21.5 rising south (slope ~0.6). The OSM line is −61.6..−62.6. The
  south gable stands above the library roof, so its upper part is exposed (visible in the obliques). The foyer SW corner is at v −26.0,
  where the auditorium starts.
- Floor and cornice levels: the main cornice is 20.2 around the whole Forbes range, and the pavilion attic is 20.31. Ground is
  0.5–0.6 at the Forbes front (pavilion), 1.3 at the NE, 1.6 along the west face, 1.1–1.8 at the south end.

## Elevations (Google 3D obliques from 8 headings plus top-down, Dec 2026; reference only, nothing saved)

- **North / Forbes**: the entrance **pavilion** projects 13 m from the Forbes range. At the base are three arched entrance bays, with
  a loggia of paired columns above. The attic carries an inscription panel and two dark sculpture groups on the corner piers
  (the "towers"). Behind it rises the hipped skylit foyer roof, then the higher hipped skylit roof of the foyer block.
  East of the pavilion, the long Forbes range (NH lane) has a row of tall arched windows and a heavy cornice.
  Dippy the Dinosaur (statue) stands at the **NW** corner (about u −526.5, v 8.4, by Schenley Dr Ext; corrected in review) and is not part of the hero.
- **West (Schenley Dr Ext)**: the foyer block's west face has arched windows and the cornice at 20.2. The auditorium's
  long west wall is set back 5 m, with a row of tall arched windows high up, a lower row of smaller windows, and the cornice
  at about 17. Its roof is a plain pale metal gable with the ridge monitor. The library's west pavilion (hipped) is beyond.
- **South**: the auditorium's gable end rises above the library roof.
- **East**: no free face. The auditorium meets NH along a gutter at u −483.2, and NH's hall wall rises to 31 m.
- **Roofs**: both hips carry bands of glazing (skylight panels in a grid). The auditorium roof is plain.

## Lidar check (`node scripts/hero.mjs verify carnegie_music_hall`)

`roof_residual_median_abs` **0.198**, `roof_residual_p95_abs` **0.572**, `roof_bias_median` −0.196,
`cells_model_only_beyond_1m` **0**, `iou_lidar_tolerant` **0.8309**, `iou_lidar` 0.7626, `iou_osm` 0.8714,
248 cells compared. `gate_missed` [] (with the waiver), ok true. 3 targets missed:

1. **Roof median 0.198 (> 0.15)**: this is a DSM bias, not a model error. The model follows the point planes. The
   contractor's 1 m *max-surface* DSM is +0.256 / +0.241 m above those planes on the auditorium slopes (spread 0.04),
   which is the half-cell slope term 0.47 × 0.5 = 0.235. Only the 0.47 slopes and the flat tops pass verify's flat-cell
   filter. The pavilion top: points median 20.28, model 20.31, DSM 20.59. Other point-true pitched-roof heroes show the same
   bias (boss_house −0.21, henderson_house −0.19, carnegie_natural_history −0.15). Raising the roofs 0.2 m to chase the
   DSM would make them wrong.
2. **IoU 0.831 (< 0.97)**: `src/iou_cells.py` reproduces it exactly and attributes every one of the 564 lidar-only cells.
   None is inside the massing plan:

| cells | cause | inside OSM outline | z-std |
|---|---|---|---|
| 231 | the abutting Natural History (east of u −483.5; other lane) | 0 | 0.21 (roofs) |
| 171 | the abutting Library (south of v −62.9; other lane) | 0 | 0.17 (roofs) |
| 119 | Forbes Ave / Schenley Dr Ext street trees | 7 | 1.57 |
| 25 | trees along Schenley Dr Ext | 0 | 0.91 |
| 18 | the clipped hedge and trees at the NE corner (export pass: Dippy is at the NW corner, in the 119) | 0 | 0.29 |

The 7 cells inside OSM are a tree crown (points 7–11.6 m) in the strip where the skewed OSM notch overhangs the pavilion.
Without the two abutting buildings the tolerant IoU is about 0.94, and the rest is vegetation. **Superseded: the export pass re-counted these after the review fixes; see REVIEW.md "Fixes after review" for the waiver it used.** The massing pass's waiver was:

```
node scripts/hero.mjs verify carnegie_music_hall --accept-iou "All 564 lidar-only cells lie outside the massing plan and are not Music Hall structure (src/iou_cells.py): 231 the abutting Carnegie Museum of Natural History east of the party line u -483.5 (other lane), 171 the abutting Carnegie Library south of v -62.9 (other lane), 119 Forbes Ave / Schenley Dr Ext street trees (7 inside the OSM notch, which is drawn 1.3 deg off the Institute grid and overhangs the real pavilion face by 2 m: points 7-11.6 m, rough), 25 trees along Schenley Dr Ext, 18 Dippy the Dinosaur and trees at the NE corner. 0 model-only cells. Without the two abutting buildings the tolerant IoU is 0.94 and the rest is vegetation."
```

`hero.mjs stats`: 200 tris, 14 objects, 2 materials, SHADOW 200/3000, COLLIDER 200/16000, ok.

## Scripts (`src/`, run from `pipeline/` with `uv run python ...` unless Blender)

- `massing.py` (Blender): rebuilds `CARNEGIE_MUSIC_HALL_MASSING`, writes `src/_plan.json` and saves. The `convex()` helper cuts a
  box by roof half-spaces `z ≤ a + b·u|v`, so every roof is exactly the fitted planes.
- `fit_planes.py`: all plane fits and edge histograms quoted above.
- `lidar_grid.py u0 u1 v0 v1 [max|med|spread|n]`: 1 m point grid in the plan frame.
- `iou_cells.py`: attributes the lidar-only cells (after `massing.py`).
- `renders/massing_nw.png`, `renders/massing_se.png`: WORKBENCH checks of the massing.

## Uncertainties

1. **Pavilion depth and front**: the centre face is at v 8.5 and the corner piers at 9.5 (points). Whether the entrance
   arches are recessed in a porch (an open arcade under the loggia) needs Street View. The massing is solid to the front.
2. **Pavilion roof at 20.31**: this is the attic top. The space between the attic and the hip (v 2.0..2.9) is a 20.2 ledge.
   The sculpture groups are only pedestals at 22.6. The figures (to about 27) are facade detail.
3. **North face east of the pavilion** (v −4.7) disagrees with NH's −6.6 (see Joins).
4. **Light-well slot**: a ~1 m strip at v −5.5..−6.5 reads 14–15 m (lower than the 20.2 cornice) both west and east of the
   pavilion. It is probably a roof walk / gutter behind the cornice balustrade and is ignored in the massing.
5. Floor levels are not published. From the auditorium eave 17 and the cornice 20.2 over ground about 1, the hall is a single
   tall volume (balcony inside). The foyer block is probably 2–3 storeys behind the 20 m cornice. Use the window rows in
   Street View.
6. The NW corner of the OSM outline (the notch at u −516.6 and v up to 4.2) is not building. The real pavilion west face is
   at u −514.3 / −512.6.

## Facades (pass 2)

Script: `src/facades.py` (Blender, re-runnable). It re-execs `massing.py`, rebuilds every other child collection of
`CARNEGIE_MUSIC_HALL`, adds box UVs (1 unit = 1 m), runs the lidar check and saves. Method: the massing walls are the
ashlar. Everything is built outward of them (rustication slabs, string courses, pilasters, entablatures, surrounds), so
openings read as recessed behind their stone surrounds and the lidar-verified volumes are never cut.

**Massing change (this pass):** the pavilion's centre bay between the corner piers is an open **loggia**. `M_Pavilion` now
stops at the back wall **v 5.5** (`LOGGIA_V`). The piers run v 5.0..9.5. `M_PavBase` (rusticated ground storey, to the
balcony floor **8.8**) and `M_PavEntab` (entablature, **17.3**..20.31) span the bay to v 8.5. The roof surface the lidar sees
is unchanged. Massing now has 16 objects and 224 tris.

### Evidence (reference only, nothing saved or traced)

- Street View Sep 2026, Forbes Ave in front of the pavilion (pano at u −500.7, v 27.9, headings 135–165; a cherry-picker
  and banners were there):
  - Ground storey: banded rustication with three round-arched doorways (dark green double doors, grilled fanlights,
    keystones) at the top of a ~9-riser stair that runs between two big stone plinths. Each plinth carries a seated bronze.
  - Four lamp posts on the landing.
  - A balcony string course, then the loggia: **four free Corinthian columns** on pedestals with a balustrade between
    them, and **three arched windows** on the back wall with panels above.
  - Corner piers with paired pilasters and a tall panel.
  - Entablature whose frieze reads **"HANDEL BEETHOVEN MOZART"** (front), **"BACH"** (east return) and **"WAGNER"** (west
    return). "…AHMS" shows on the range frieze west of the pavilion: modelled as BRAHMS, the only composer that fits.
  - An attic balustrade in three bays between the corner dies, which carry the two bronze figure groups.
- User panos Mar/Apr 2024 from the Schenley Dr Ext lawn (by Dippy):
  - Foyer block west face: rusticated base with two wall lanterns, a carved balcony on brackets, three arched windows
    above, and the 20.2 cornice.
  - Auditorium west wall, set back 5 m: rusticated base with square windows and one door near the south end (bay 7 of 8
    from the north, with a lantern each side), a string course at ~7.8, and **eight round-arched two-light windows**, each
    with a pair of small lights under it. Cornice at the 17 m eave.
- Google satellite top-down (Dec 2026): the foyer hip is glazed in panels between ribs on every face. The pavilion hip and
  the auditorium gable + monitor are plain metal.
- Lidar (`src/lidar_grid.py`):
  - Attic balustrade top 22.4 over v 6–7.9 (the roof behind is 20.3).
  - Front plinths top 2.35 at u −511.6..−507.9 and −493.6..−490.4 (v 10..13.6). The seated figures reach 4.3 / 4.1.
  - Attic figure groups reach 27.0 at (u −509.6, v 6.8) and (−491.6, 6.8), with a lower mass (25.5) behind and to the side.

### What is modelled

| Collection | Content |
|---|---|
| `_FACADE` (collides) | stair (9 risers, landing 1.94 = door sill), plinths, door and window surrounds (jambs, archivolts, keystones, sills), string courses, pilasters, panels, entablatures and cornices (bed mould, corona, cyma), loggia columns (12-gon shafts with entasis, flared capitals, abaci, pedestals) and balcony balustrade rails, attic balustrade rails and dies, foyer balcony on brackets, auditorium door, gable copings (auditorium + monitor), attic caps; glass and doors (they sit 12 mm proud of the wall) |
| `_RUSTICATION_DETAIL` | banded rustication (0.6 m courses, 6 cm shadow joints, 35 mm proud), broken around every opening, on every ground storey |
| `_ORNAMENT_DETAIL` | dentils (0.36 m), balusters, window mullions/transoms, fanlight grilles, door meeting stiles, lanterns, landing lamp posts |
| `_ROOFS` | standing seams every 0.75 m on the auditorium and monitor slopes, monitor ridge cap, **90 skylight panes** on the foyer hip (`MAT_SkylightGlass`, 3 cm over the hip planes, 1.3 m strips in two rows, the 12 cm gaps read as ribs; 1.3 m solid margin at the eaves, 0.45 m off the hips). The pavilion hip and the NH range stub stay plain |
| `_SCULPTURE_DETAIL` | the two seated bronzes on the stair plinths and the two attic figure groups (standing figure + lower seated figure), low-poly blocks in `MAT_Bronze` sized to the lidar |
| `_SIGN_DETAIL` | `SIGN_1` "HANDEL      BEETHOVEN      MOZART" (front frieze), `SIGN_2` "BACH" (east return), `SIGN_3` "WAGNER" (west return), `SIGN_4` "BRAHMS" (range frieze west of the pavilion) |

Levels: Forbes sidewalk 0.45 at the stair foot, landing/doors 1.94, door arches to 6.1, balcony string 8.4–8.8, loggia windows
10.0–13.15, column capitals to 17.3, architrave to 18.2, frieze to 19.25, cornice 20.31 (pavilion) / 20.2 (range),
attic balustrade to 22.4. Foyer west: string 8.4–8.8, balcony 8.8–10.05, arched windows 10.7–14.15. Auditorium west:
ground 1.6, base to 7.6, string 7.6–8.0, small lights 8.65–9.45, arched windows 10.1–14.05, architrave band 15.1–15.45,
cornice to the eave 16.97.

Materials (6): `MAT_Sandstone`, `MAT_MetalRoof`, `MAT_Bronze` (from massing, NH values), `MAT_Glass` (0.11, 0.14, 0.15;
shared value), `MAT_SkylightGlass` (0.20, 0.26, 0.30; same as `carnegie_library_oakland`), `MAT_DoorGreen` (0.12, 0.24, 0.19;
shared value from baker_hall).

### Checks

- `hero.mjs stats`: **13,686 tris**, 25 objects, 6 materials, SHADOW 224/3000, COLLIDER 9,710/16,000, ok.
- `hero.mjs verify` (same waiver, updated count): roof_residual_median_abs **0.196**, p95 **0.46** (was 0.572),
  iou_lidar_tolerant **0.8395** (was 0.8309), iou_lidar 0.7877, cells_lidar_only_beyond_1m 537 (was 564),
  cells_model_only_beyond_1m 0, gate_missed [], ok true. The improvement comes from the attic balustrade, the figure
  groups and the plinths, which the lidar sees. Same two target misses as the massing pass, for the same reasons.
- Renders (EEVEE, `--hide-ref`, eye 1.6 m over the DEM, at the Street View pano spots):
  - `renders/fac_forbes.png`: the Forbes pano, u −500.7 v 27.9.
  - `renders/fac_nw.png`: the Schenley lawn pano by Dippy.
  - `renders/fac_west.png`: the lawn pano south-west of the auditorium.
  - `renders/fac_aerial.png`: aerial from the NW.

  Each one matches the bay counts, opening rhythm and levels of the views above.

### Notes for review and integration

1. **Frieze lettering style**: the four signs are carved Roman capitals in the stone. `data/signs.json` (a shared file, not
   edited by this lane) should give `SIGN_1..4` `font: "roman"` and `effect: "carved"`.
2. The **1.9 m step on the Forbes face** at the NH party line (mine at v −4.7, NH at −6.6) is still open. Only 2.9 m of this
   face (u −486.4..−483.5) is in this outline, and the Street View from the pavilion can't resolve it.
3. Lidar worst cells hint at two small massing errors, left as they are:
   - The foyer-attic north face reads 24.7 at v −5.8 for u ≈ −487, so it may be at v −5.5, not −6.5.
   - The foyer ridge may run ~2 m further east than −490.8 (29.3 in the points at u −488.3, v −15.9).
4. Assumed, not seen:
   - The blind panel (not a window) on the 9.6 m range face west of the pavilion and on the pavilion returns.
   - The pavilion-return ground storeys (no openings modelled).
   - The rear-block and foyer-south-return windows (one tall window each).
   - The south gable, left plain.
   - The monitor sides, left plain metal: their 1.2 m vertical faces may be louvres.
   - The statue forms are generic. The identity of the figures is not modelled.
5. Temporary items not modelled: event banners on the piers and the cherry-picker in the Sep 2026 views.
