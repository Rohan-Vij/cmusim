# Carnegie Museum of Art (Scaife Galleries), `carnegie_museum_of_art`: massing notes (pass 1)

OSM `way/31899525`, 4400 Forbes Ave. **Not CMU** (`cmu:false`). Only this outline is in scope: the 1974 Sarah Scaife
Galleries wing. The 1895/1907 Carnegie Institute and Library (relation 16196638) abuts it on the west and is not
modelled. That building is also missing from the sim (`public/data/buildings.json`), because it lies outside the AOI.

## Facts (published)

- Architect Edward Larrabee Barnes, opened 1974. The Sarah Mellon Scaife Foundation and the Scaife family paid for it.
  It more than doubled the museum's gallery space and added a theater, café, children's studio, offices and a bookstore
  (carnegiemuseums.org, "The Continuing History of the Scaife Galleries", Jul/Aug 2003).
- Clad in **Norwegian Larvikite**, a dark blue-grey stone with a feldspar shimmer. The galleries are **raised to an upper floor**
  and lit by roof lights. Dan Kiley designed the landscape: the open-air **Sculpture Court** (the planted
  courtyard) and **Fountain Plaza** on Forbes, home of Richard Serra's *Carnegie*. The museum's
  entrance is on Forbes Ave at Fountain Plaza (carnegieart.org/about/our-building).
- New skylights were added in 1984 and 2003. Today the seven roof monitors carry rows of solar panels (Google 3D
  top-down and obliques).

Sources for the manifest:
- https://carnegieart.org/about/our-building
- https://carnegiemuseums.org/magazine-archive/2003/julaug/feature2.html

## Frame and lidar

Plan frame `TH = 18.5°` (CCW from east): **u** runs ENE along Forbes Ave, **v** runs NNW (north = the Forbes front).
`x = u cos TH − v sin TH`, `y = u sin TH + v cos TH` (helper `W(u, v)` in `src/massing.py`).

**The sim AOI stops at x = −340** (AOI −300 plus the 40 m terrain pad). The museum outline runs to x = −381, so the
hero.mjs `ref` stage gave lidar only for the eastern two-thirds. `src/extend_ref.py` re-reads the raw USGS tiles in
`data/raw/lidar` (tile 17TNE589477 covers x −434..578) with the pipeline's own resampling and point filter, then rewrites
`ref.json` dsm/dem/points over x −406..−232. The DSM in the overlap matches the AOI patch to 6 mm, and the points go from 127k to 226k.
The AOI-clipped original is `ref_aoi.json`. **If `hero.mjs ref --force` is ever re-run, run `extend_ref.py` again**
(from `pipeline/`: `uv run python ../blender/reference/carnegie_museum_of_art/src/extend_ref.py`), otherwise verify
sees only x ≥ −340.
Consequence for the sim: REF_terrain, and therefore the sim terrain, ends at x = −340, so the west wing and the copper
gallery hang past the edge of the world terrain. Massing bases go down to the extended DEM.

The OSM outline is offset from the lidar by about 1.3 m to the north (Forbes face OSM v −2.8, lidar −4.1; south OSM −76.2..−77,
lidar −78.05). The sawtooth teeth are 2.4 m too far west, and the wing runs about 4 m into the Institute
(OSM u −402.75, the Institute's eave starts at −398.6).

## Massing objects (`CARNEGIE_MUSEUM_OF_ART_MASSING`, 25 objects, 420 tris)

| Object | Plan (u, v) | Heights (z, local) | Notes |
|---|---|---|---|
| `M_Slab` | wing u −398.6..−355.5 × v −24.4..sawtooth; main u −363.6..−296.6 × v −78.05..−4.1, minus 4 bays | flat roof **16.55** (points 16.45 wing .. 16.58 main; parapet edge reads 16.8–16.9) | one Larvikite block |
| sawtooth (part of `M_Slab`) | teeth steps at u −355.5 / −364.8 / −374.2 / −383.7 / −393.2; each tooth slants from v −7.0 (W) to v −4.45 (E); flat stub v −4.5 u −398.6..−393.2 | 9.6 → 16.55 | the **upper gallery floor only** (lidar returns 10–16 m follow the teeth) |
| `M_WingBase` | u −398.6..−355.5 × v −7.4..−4.45 | roof **9.6** | straight ground storey under the teeth: returns z 3.8–9.97 reach v −4.45 along the whole wing |
| `M_Skylight_1..7` | u −348.4..−305.0; centres v −67.0, −57.5, −47.75, −38.0, −28.2, −18.8, −9.6; half-width 2.65–2.85 | ridge 18.40–18.60 | A-frame roof monitors with solar panels on both slopes, ridge along u (tent fit, median abs residual 0.06) |
| `M_Gallery_S` | u −393.1..−362.4 × v −78.25..−62.2 | ridge **18.97** at v −70.36; eaves 16.81 (S), 16.88 (N) | green **copper** gable (plane fits: S 0.274, N 0.256 slope, median abs residual 0.04 / 0.03); west gable end against the Institute |
| `M_Bay_N` | u −355.5..−352.0 × v −14.5..−4.1 | sloped glass roof 9.5 at the face → 13.1 inside (0.35/m) | recessed glazed bay between wing and main block on Forbes: **most likely the Forbes / Fountain Plaza entrance** |
| `M_Bay_S` | u −355.5..−352.0 × v −78.05..−68.5 | 9.4 → 12.7 | the matching recessed glass joint on the south face, between the copper gallery and the main block (visible in obliques) |
| `M_Bay_NE`, `M_Bay_SE` | u −302.0..−298.1 × v −14.0..−4.1 / v −78.05..−68.2 | 9.5 / 9.4 at the N / S face → about 13 inside | glazed corner bays at both east corners, same sloped glazing |
| `M_BayRim_NE`, `M_BayRim_SE` | u −298.1..−296.6, same v | flat 9.55 | stone rim / beam on the east face in front of the corner bays (lidar flat 9.5 for 1.5 m) |
| `M_RTU_1..9` | see `RTUS` in `src/massing.py` | 17.5–18.4 | rooftop units (RTU_1 5.3 × 2.8 m next to the copper gable; the rest 1–4 m) |

Materials (all names shared with other heroes except the stone): `MAT_Larvikite` (new: dark blue-grey, about 0.20/0.21/0.23),
`MAT_RoofMembrane`, `MAT_SolarPanel`, `MAT_CopperRoof`, `MAT_Glass`, `MAT_MetalGrey`.

## Ground and floors

Ground falls about 4.5 m from Forbes to the south lot: Forbes face 2.5 (wing W end) .. 3.1 (main, NE corner); east face
mid-block 1.75; south face −1.3..−1.5 along its whole length; Sculpture Court floor about 1.3 (DEM).
- **Forbes / plaza level** at about 3.0 (north). The ground storey reaches **9.6**, the top of the glazed bays and of
  `M_WingBase`. The **gallery floor** sits above it, about 10 to the 16.55 roof, skylit through the monitors.
- On the **south** face the ground is about −1.4, so a lower level is exposed (about 4.4 m more wall). The obliques show a
  continuous dark glazed strip at the base of the south face and a ribbon of dark windows partway up. The south entrance
  (entrance plaza with a round planter, parking lot) is at the copper gallery / glass joint end.
- Floor-to-floor is unknown. Use about 4.5 m for the lower level (−1.4..3.0) and about 6.6 m for the ground storey
  (3.0..9.6). The gallery storey is windowless (top-lit).

## Elevations (Google 3D obliques, 8 headings + top-down; reference only)

- **North / Forbes (v −4.1 main, sawtooth wing)**: main block face is plain Larvikite, largely blank above a dark ground
  storey. The wing's upper floor is the sawtooth: 4 slanted Larvikite faces, each with a short **east-facing** step
  face 2.55 m wide (the step faces are the likely place for glazing; check Street View). The NE corner has the glazed bay
  with the stone rim. Fountain Plaza is in front (Serra's *Carnegie* stands near the NE corner of the wing, a clipped
  hedge runs at v about 0..+2 along the wing, a red/pink sculpture sits near the NW). These are landscaping, not the hero.
- **East (u −296.6, parking lot)**: plain stone; glazed corner bays at both ends; planting beds along the base.
- **South (v −78.05)**: Larvikite panels with vertical reveals about 6 m apart, a ribbon of small dark windows, a dark glazed
  base. Copper-roofed gallery block at the west end (its long south wall is plain stone). The glass joint `M_Bay_S`
  sits between them.
- **Sculpture Court (u −398.6..−363.6, v −62.2..−24.4, outside the outline)**: walled on N (wing), E (main block) and S (copper
  gallery) by Larvikite, and on W by the Institute's stone wall. Mature trees up to 15 m.
- **Roof**: grey membrane, 7 solar A-frames, RTUs. The copper gable is pale green patina.

## Lidar check (`node scripts/hero.mjs verify carnegie_museum_of_art`)

`roof_residual_median_abs` **0.08**, `roof_residual_p95_abs` **0.24**, `roof_bias_median` −0.07,
`cells_model_only_beyond_1m` **0**, `iou_lidar_tolerant` **0.857**, `iou_osm` 0.903, cells compared 3281.
`gate_missed` []. `targets_missed` is the IoU only, **waived** with `--accept-iou`. `src/iou_cells.py` reproduces the
tolerant IoU exactly (0.8570) and attributes every one of the 1083 lidar-only cells; none lies inside the massing plan:

| cells | cause | inside OSM outline |
|---|---|---|
| 406 | the abutting Carnegie Institute (out of scope; the OSM wing runs ~4 m into it) | 68 |
| 286 | Sculpture Court trees | 14 |
| 181 | Forbes Ave trees + Fountain Plaza hedge | 0 |
| 110 | trees along the east parking lot | 0 |
| 100 | shrub / small-tree crowns along the south face (HAG 2.5–5) | 0 |

Without the Institute the IoU would be 0.906, and the rest is vegetation. **The export pass must pass the same waiver**:

```
node scripts/hero.mjs verify carnegie_museum_of_art --accept-iou "All 1083 lidar-only cells lie outside the massing plan and are not museum structure (src/iou_cells.py): 406 the abutting 1895/1907 Carnegie Institute (out of scope; OSM runs ~4 m into it), 286 Sculpture Court trees, 181 Forbes Ave trees and the Fountain Plaza hedge, 110 trees along the east parking lot, 100 shrub crowns along the south face. 0 model-only cells; roof residual median 0.08 m."
```

## Scripts (`src/`)

- `extend_ref.py`: extends ref.json west of the AOI (see above). Run from `pipeline/`.
- `massing.py`: rebuilds `CARNEGIE_MUSEUM_OF_ART_MASSING` and saves; also writes `src/_plan.json`.
- `iou_cells.py`: attributes the lidar-only cells. Run from `pipeline/` after `massing.py`.
- `renders/massing_nw.png`, `renders/massing_se.png`: WORKBENCH checks of the massing.

## Uncertainties

1. **The west tooth and the stub** (u −398.6..−383.7) are under tree crowns in the lidar. They follow the OSM tooth
   pattern shifted by the measured offset, and the teeth east of u −384 are measured directly.
2. **Wing west end** at u −398.6: where the Institute's eave starts. The real party wall may be a little further west
   under the Institute's cornice.
3. The bays' **sloped glass** is measured on only a few returns (glass is specular). Whether the NE/SE corner bays are
   entrances or just glazed corners needs Street View. `M_Bay_N` at Fountain Plaza is the likely main entrance.
4. The skylight monitors are modelled as solid A-frames. Glazing under the solar panels, if any, is not visible.
5. Floor levels are inferred from the 9.6 m ground-storey roof and the terrain, not from drawings.
6. The copper gallery's west gable meets the Institute at u −393.1. Its relation to the 1907 building (a Barnes-era
   gallery or an older Institute gallery inside the OSM outline) is unconfirmed. The massing follows the lidar.

## Facades (pass 2, `src/facades.py`)

Run: `blender -b blender/carnegie_museum_of_art.blend --python blender/reference/carnegie_museum_of_art/src/facades.py`.
It re-execs `massing.py` (no save), rebuilds every child collection except `_MASSING`, adds box UVs, runs the lidar
check and saves. The pre-pass .blend is `src/_pre_facades.blend.bak`.

### Massing changes made in this pass (`src/massing.py`; the pre-pass script is `src/massing_prefacades.py.bak`)
- `M_Overhang_N` / `M_Overhang_E`: the stone mass cantilevers over a recessed, fully glazed ground storey on Forbes
  (u −352..−302, recess 2.4 m) and on the east face (v −68.2..−14.0, recess 1.5 m), soffit z 8.0.
- `M_Gallery_S` + `M_Gallery_S_Overhang`: the copper gallery is lifted the same way over a glazed south ground storey
  along its whole length (recess 3.0 m, soffit 6.3; estimated from the Apr 2024 south-lot pano).
- The S, NE and SE bays have Larvikite walls (low stone blocks in Street View) under their sloped glass roofs; only
  `M_Bay_N` (Forbes, behind Serra's *Carnegie*) stays glass.
- `MAT_Larvikite` is now (0.33, 0.30, 0.27): the cladding reads warm taupe-bronze in the 2024/2026 imagery.
- Massing is now 28 objects, 456 tris. The plan and roof are unchanged, so verify is unchanged.

### Evidence (reference only, nothing saved or traced)
- Street View Sep 2026, Forbes Ave opposite the main block (heading 175): small flush panels (about 1.6 × 1.1 m) on the
  stone mass, glazed recess below it (exhibition graphics and the café behind the glass), Serra's *Carnegie* at the
  wing joint, and dark windows in the sawtooth step faces.
- Street View Sep 2026, Forbes Ave at the wing (heading 190): the teeth are set back over the plain stone ground
  storey, with a sloped dark glazing strip at the foot of each tooth and panel courses about 1.2 m.
- Threshold 360 interior pano, Sep 2019 (the café): frameless full-height glass on Forbes under a stone soffit.
- User panos Apr 2024, SE and south lots: the east face is the same cantilevered mass over dark glass. On the south face,
  deep vertical reveals about 10 m apart, a continuous ribbon window tucked under the upper mass (z about 5.5–7.8), and
  one square window low in each bay. The copper gallery has a glazed south ground storey with the south entrance and
  museum lettering on the glass near its east end (not legible).

### What is modelled
- `_FACADE` (F_Facade_glazing): the glass walls in the three recesses and the Forbes glass bay. Doors: a pair in the Forbes
  bay, a pair in the Forbes recess at its west end (assumed: the Fountain Plaza entrance position is not confirmed),
  and a pair at the gallery's south entrance. Also the south ribbon window with its stone head lip, sill and piers,
  5 low square windows with head lips, 4 step-face windows on the sawtooth, and the stone head lips.
- `_JOINT_DETAIL` (F_Facade_detail, `cm_collide = 0`): the Larvikite panel joint grid (1.2 m courses from the roof
  down, 1.6 m verticals) as 3 cm dark strips on every exposed stone wall. Each strip piece inside another
  massing volume is dropped, and none sit behind the recess glass or across openings. Also the deep south reveals,
  curtain-wall frames and door stiles, solar-panel frames on the 7 A-frames, and standing seams (0.6 m) plus a ridge cap on the
  copper roof.
- `_ROOFS` (F_Roof_parapet_glazing): a 0.30 m stone parapet upstand on the whole slab outline (the lidar edge reads
  16.8–16.9 against the 16.55 roof), and the sloped glazing at the foot of each sawtooth tooth (9.72 → 10.95).
- `_SIGN_DETAIL`: `SIGN_1` is a note panel for the lettering on the south entrance glass, which is not legible.
- Materials (7 in total, all shared except the stone): MAT_Larvikite, MAT_RoofMembrane, MAT_SolarPanel, MAT_CopperRoof,
  MAT_Glass, MAT_MetalGrey, MAT_DarkBronze.

### Checks
- `hero.mjs stats`: 4944 tris (≤ 60k), 32 objects, 7 materials, SHADOW 456/3000, COLLIDER 3206/16000, ok.
- `hero.mjs verify` (with the waiver below): roof median 0.08, p95 0.24, bias −0.07, model-only 0, iou_lidar_tolerant
  0.8573 (was 0.857), iou_lidar 0.8054, iou_osm 0.9013, 1081 lidar-only cells, gate_missed [], ok true. No regression.
- Eye-level WORKBENCH renders in `renders/facades/` (forbes, wing, south, east) match the Street View layout. The thin
  dark lines on the ground in south.png and east.png come from the REF_terrain triangles, not the model.

### Waiver for the export pass (replaces the one above; same causes, 1081 cells after this pass)
```
node scripts/hero.mjs verify carnegie_museum_of_art --accept-iou "All lidar-only cells (1081 after the facades pass) lie outside the massing plan and are not museum structure (src/iou_cells.py): about 406 the abutting 1895/1907 Carnegie Institute (out of scope; OSM runs ~4 m into it), 286 Sculpture Court trees, 181 Forbes Ave trees and the Fountain Plaza hedge, 110 trees along the east parking lot, 100 shrub crowns along the south face. 0 model-only cells; roof residual median 0.08 m."
```

### Open points for review
1. The Forbes main-entrance doors are placed at the west end of the recess (u about −346), which is assumed. The
   café is behind the glass further east.
2. The gallery recess depth (3.0 m) and soffit (6.3) are estimates from one oblique pano, and its west end at the
   Institute was not seen.
3. The Sculpture Court walls (wing S, main block W, gallery N) were not visible from any street. They are plain stone
   with joints, and court-side glazing may exist.
4. The panel module is one grid (1.6 × 1.2). On the south face the real courses look longer and thinner.
5. The wing and the copper gallery stand past the sim terrain edge (x = −340), so the massing bases below grade show
   there. This is a known limit from the massing pass.

## Export pass (after review)

Review fixes are listed in REVIEW.md "Fixes after review". Massing is now 30 objects (880 tris): `M_Slab_Teeth` (the
sawtooth upper floor, on `M_WingBase` at 9.6) and `M_Gallery_S_N` (north half of the copper gallery) are new. West of
the sim terrain edge (x −340) the bases of `M_Slab`, `M_WingBase` and the copper gallery follow the DEM − 0.3
(`prism_dem` in `src/massing.py`). The glb is `public/models/carnegie_museum_of_art.glb`; the manifest is
`data/heroes/carnegie_museum_of_art.json` (cmu false, no other OSM ids hidden: the only building in that area of
buildings.json is this way). The integrate step should still extend the terrain west to about x −410 or accept the edge.
