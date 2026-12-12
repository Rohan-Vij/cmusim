# Langley Hall (University of Pittsburgh): massing notes

OSM `way/154400674` (`building=university`, `name=Langley Hall`, `operator=University of Pittsburgh`,
`building:levels=4`, `roof:shape=flat`). **Not a CMU building: `cmu:false`.** It is the middle unit of Pitt's
Clapp / Langley / Crawford (CLC) complex for biological sciences and neuroscience. It runs NW–SE along the west side
of **Ruskin Ave**, between **Clapp Hall** (south, a hero, `clapp_hall`) and **Crawford Hall** (north,
`way/154400671`, procedural). The **Life Science Annex** (`way/154400668`, 2007, procedural) is built against its
SW face. Numbers come from the 2024 lidar (USGS 3DEP PA_17County_D24, Apr–May 2024), checked against Google 3D
obliques (headings 45, 135, 225, 315 and top-down) and Street View on Ruskin Ave (Aug 2021) and Tennyson Ave
(Sep 2022), all taken 2026-12-12. Google imagery was used as reference only.

## Building

- Construction began in **1959** with a $2.5 M General State Authority grant. It was completed in **1961** in the
  **International Style**, first as an annex to Clapp Hall, so its room numbers start with "A". A gas explosion on
  20 Jan 1977 destroyed part of it; it was rebuilt and reopened in **1982**. No architect was found (Clapp is by
  Trautwein & Howard, Crawford by Kuhn, Newcomer & Valentour).
- Biological Sciences uses floors 1, 2, 3 and 5. The **6th floor** (penthouse level) has a research greenhouse of
  **four bays** (original). It also holds **Langley Library**, the biology / neuroscience / psychology library
  (Google labels it on the SW wing).
- **2011**: a $2 M greenhouse (IDC Architects; Montgomery Smith contractor) on the sixth-level roof "above the
  Langley Hall bridge" where the building joins Clapp Hall, about 1,500 sf, in two zones.
- Form: a long 5-storey **bar** (19 m × 69 m) clad in **buff Indiana-limestone panels**. Its long façades have tall
  vertical window strips (dark spandrels) between plain limestone piers, interrupted at intervals by projecting
  **aluminium-clad vertical shafts** (grey metal). The base is a darker plinth with louvres along Ruskin Ave. On the
  roof is a penthouse level with two greenhouses, exhaust fans and plant. A **3-storey glazed bridge** joins Clapp
  over the Ruskin Ave service drive. A **low SW wing** (2 storeys, block A, plus a taller single storey, block B)
  faces the Tennyson Ave lawn.

Sources for the manifest:
- https://en.wikipedia.org/wiki/Clapp/Langley/Crawford_Complex (dates, explosion, greenhouses, library)
- https://pittnews.com/article/14008/archives/langley-greenhouse-sprouts-life-on-oakland-rooftop (original greenhouse, 1959)
- https://montgomerysmithinc.com/?p=471 (Langley Hall Rooftop Greenhouse, IDC Architects)
- https://calendar.pitt.edu/langley_hall

## Frames

- W = world: X east, Y north, Z = NAVD88 − 272.
- **G = building grid, rotated +42.9° (CCW) from world.** `x = u·cos − v·sin`, `y = u·sin + v·cos`
  (inverse `u = x·cos + y·sin`, `v = −x·sin + y·cos`). **+u = NE (Ruskin Ave)** and **+v = NW (toward Crawford)**.
  At 42.9° the NE roof edge holds u −361.6..−362.4 and the W parapet −380.4..−380.8 over 60 m. The Clapp hero uses
  43.2°, and its NW face is the same line as Langley's v 559.8.
- Elevation names: **NE = Ruskin Ave** (+u), **SW = Life Science Annex / SW wing / Tennyson Ave lawn** (−u),
  **SE = Clapp Hall / bridge** (−v), **NW = Crawford Hall** (+v).

## Ground (DEM, Z frame)

- Ruskin Ave (NE face, u −359): 11.1 at the bridge (v 565), 11.8 (v 578), 12.7 (v 590), 13.0 (v 605), 13.6 (v 620),
  14.0 (v 635), 14.3 (v 645). The street climbs north.
- Under the bridge (service drive, v 568): 11.2 across the whole width (u −380..−363).
- SW wing: 14.0 (W wall, v 600) to 14.5 (v 620–630); N side of wing A 14.2–14.8; N side of block B and the link
  14.9–15.1.
- Volume bases are DEM min − 1 m (bar 10.64, wings 12.28, B vault 13.54, B north 13.79, link 13.90), so nothing
  floats. The bridge floats on its soffit (15.0).

## Volumes (collection `LANGLEY_HALL_MASSING`, 572 tris, 43 objects)

All tops are lidar medians. Rooftop objects sit on the deck (base 30.75) or on their parent roof.

| Object | G extent (u; v) | Base → top (Z) | Notes |
|---|---|---|---|
| `M_Bar` | u −380.85..−361.90; v 577.30..646.30 | ground → **30.75** | main roof deck (raw 30.70–30.85). ~17–19.7 m over Ruskin Ave grade: 5 storeys + basement plinth |
| `M_Bar_ParapetW` | u −380.85..−380.40; v 577.3..644.5 | 30.75 → 31.75 | W parapet / coping (31.57–31.84) |
| `M_Bar_RoofBand` | u −365.30..−361.90; full length | 30.75 → **32.70** | raised band along the NE edge (light strip with four light boxes at intervals in the top-down; a duct chase / walkway behind the NE parapet). It continues onto Clapp's roof (32.6) |
| `M_NorthLink` | u −380.85..−365.30; v 644.50..646.30 | 30.75 → 35.40 | S end of the 35.4 connector block toward Crawford (lidar v 644.5..655; Crawford's outline starts at 646.3) |
| `M_Penthouse_S` | L: u −378.8..−365.3, v 577.9..588.3 + u −378.8..−369.3, v 588.3..591.3 | 30.75 → **33.80** | flat service penthouse + greenhouse headhouse (33.75–33.85) |
| `M_Penthouse_S_Upper` | u −377.3..−372.8; v 581.0..585.6 | 33.8 → 36.80 | elevator / AHU box (36.7–36.9, a stack to 39) |
| `M_Greenhouse` | walls u −378.70 / −370.00; v 591.30..622.60 | 30.75 → eaves 33.2, ridge **35.30** at u −374.35 | the original 4-bay research greenhouse: one long gable, ridge along v (1 m p90 33.45 / 35.3 / 33.45, pitch ~0.47 = 25°). Material `MAT_GreenhouseGlass` |
| `M_Penthouse_N` | u −374.6..−368.0; v 627.8..640.4 | 30.75 → 35.30 | north penthouse (35.4 / 35.2) |
| `M_Penthouse_N_Upper` | u −374.8..−369.5; v 635.4..640.4 | 30.75 → 36.45 | its tall end (36.45) |
| `M_Penthouse_N_Step` | u −372.3..−368.0; v 625.6..627.8 | 30.75 → 34.60 | lower step |
| `M_RoofW_1..5` | u −379.5..−376.6 (4,5: −380.2/−380.0..−376.3); v 624.4..640.0 | 30.75 → 33.07 / 33.62 / 32.27 / 35.30 / 32.13 | row of plant boxes on the W side of the north penthouse |
| `M_RoofN_1` | u −375.0..−370.8; v 641.0..644.5 | 30.75 → 34.0 | sloped plant / hatch (33.5–34.9) |
| `M_RoofN_2`, `_3` | u −369.5 (−367.3)..−365.3; v 640.5..644.5 / 637.4..640.5 | 30.75 → 32.10 / 32.40 | low plant curbs |
| `M_ExhaustFan_1..4` | u −367.3..−365.3; v 585.0–587.4, 598.2–600.4, 610.0–612.1, 621.6–624.0 | 30.75 → 35.40 | exhaust fan stacks (brown fan discs in the top-down, stacks to 36.3) on a 12 m module |
| `M_ExhaustUnit_1..3` | u −368.9..−365.3; v 601.0–606.0, 613.4–617.6, 628.4–632.4 | 30.75 → 33.45 | exhaust units between the fans |
| `M_ExhaustPlinth_1..4` | u −367.0..−365.3; v 595.2–598.2, 608.0–610.0, 619.4–621.6 (32.3), 625.0–628.4 (32.65) | 30.75 → 32.3 / 32.65 | fan plinths |
| `M_Bridge` | u −375.90..−366.00; v 559.80..577.90 | soffit **15.00** → eaves 34.10, ridge **36.28** at u −371.0 | the bridge to Clapp, open underneath (service drive, clear ~3.8 m over 11.2). The section is a pentagon: walls to 34.1, then the 2011 greenhouse gable (ridge along v). The bridge's own roof deck (30.4, seen through the glass) is inside the volume. Glazing bands at 15.0, 18.5, 22.0, 25.5, 27.5 (lidar returns off the NE face): 3 office floors at ~3.5 m + a top band |
| `M_WingA` | W wall skewed: u −408.97 (v 597.3) → −406.57 (v 634.0); E u −389.60; v 597.30..634.00; W bump u −411.8, v 607.9..614.9 | ground → **22.75** | 2-storey SW wing (deck 22.72, ~8 m over 14–14.8). The skew is real (lidar and OSM agree, 2.1 m over 32 m) |
| `M_WingA_ParapetE` / `_N` | 0.40 m on the E / N edges | 22.75 → 23.10 | parapet (23.05–23.16). The W parapet returns are also 23.1, so the facade pass should add the W/bump parapet |
| `M_WingA_AHU_1/2/2W/3` | u −403.4..−395.4 v 609–611; −404.2..−392.4 v 613–615.9; −407.0..−404.2 v 613.8–616; −402.2..−396.0 v 616–619.3 | 22.75 → 25.4 / 26.2 / 25.5 / 24.8 | rust-coloured AHUs on the wing roof (stacks to 27.2 on AHU_3) |
| `M_WingB` | u −389.60..−380.85; v 597.30..627.00 | ground → **19.78** | tall single storey between wing A and the bar (19.76–19.80) |
| `M_WingB_Strip` | u −383.3..−380.85; v 612.0..624.0 | 19.78 → 20.85 | raised strip against the bar |
| `M_WingB_Box` | u −389.7..−383.6; v 613.3..623.8 | 19.78 → 24.15 | plant room / clerestory box (24.13–24.21) |
| `M_WingB_Vault` | u −391.0..−380.85; v 627.0..633.4 | ground → crest **21.65** at v 631 | barrel vault (teal metal roof in the obliques), profile 19.85 / 20.67 / 21.25 / 21.56 / 21.65 / 21.58 / 21.45 / 21.30. `MAT_MetalRoof` |
| `M_WingB_North` | u −389.6..−383.3; v 633.4..638.9 | ground → 19.70 rising to 20.75 (N) | mono-pitch roof (0.2 slope), metal |
| `M_WingB_Link` | u −383.3..−380.85; v 633.4..638.9 | ground → 16.85 | 1-storey link along the bar's W wall (16.7–16.98), ~1.9 m over the 15.0 grade: an entrance canopy, areaway or stair head (check Street View in the facade pass) |

Materials: `MAT_Limestone` (shared with the Clapp hero), `MAT_RoofMembraneDark`, `MAT_MetalPanel`, `MAT_MetalRoof`,
`MAT_GreenhouseGlass` (shared with Phipps). The greenhouse volumes are glass, so the shadow proxy may drop them
(kit/proxies.py `_all_glass`). That is right for a glasshouse.

## Facade pass hints

- **NE (Ruskin Ave), 69 m**: limestone panels; vertical window strips 2 windows wide with dark spandrels, 5 storeys,
  between plain piers; projecting **aluminium-clad shafts** (about 1.5 m wide, full height, standing ~0.3 m proud,
  lidar wall returns to u −361.6) at intervals; a dark plinth with louvres at the base. Near the N end (by
  Crawford) there is a grey curtain-wall stair bay with a horizontal glazing grid. Survey the bay count from Street
  View (165 / 199 Ruskin Ave panos, Aug 2021).
- **Bridge (NE face u −366.0, set back 4 m from both buildings)**: 3 floors of continuous horizontal ribbon
  glazing in a grey metal-panel frame, a solid metal-panel band on top (27.5–30.4) under the glass greenhouse.
  Open service drive below, with a loading dock and dumpsters. Daylight shows through to the SW court.
- **SW face of the bar** above the wings (v 597–646, from 22.75 / 19.78 up to 30.75): the same pier-and-strip
  system. From v 577.3 to 597.3 it is hidden by the Life Science Annex.
- **Wing A**: 2 storeys, limestone, its W face toward the Tennyson Ave lawn (mature trees). Exterior stairs with
  rails climb the lawn to an entrance in the Street View from 142 Tennyson Ave. The main pedestrian entrance is
  probably on this side or in the court N of the wing (v 634–646). This is unverified.
- **Roof**: dark membrane; the light NE band; the greenhouses in milky glass with white frames.

## Verify (`hero.mjs verify`)

`roof_residual_median_abs` **0.06**, `roof_residual_p95_abs` **0.25**, bias −0.04, `cells_model_only_beyond_1m`
**0**, `iou_osm` 0.949, `iou_lidar_tolerant` **0.7585** (gate 0.95).

All 895 lidar-only cells lie **outside** the Langley outline. `src/iou_audit.py` writes
`renders/review/lidar_only.json`. The cells are: Life Science Annex 223, Clapp Hall 95, Crawford Hall 79 (attached
neighbours inside the 6 m verify buffer), 337 tree-like (the Ruskin Ave street trees and the Tennyson Ave lawn
trees), and 161 flat cells. The flat cells are:
- a set of three parallel 3 m strips at 17.2–17.6 (about 3 m over grade) W of wing A's NW corner, u −430..−408,
  v 625–640 (world ≈ (−731, 185)). It is a pergola / shade structure on the lawn and belongs to no OSM outline;
- the low 13.x roofs either side of the bridge (u −380, v 560; u −365, v 560–575), which the Clapp notes also
  list as unowned;
- flat-topped crowns of the Ruskin Ave trees, 1–3 m off the NE wall. The u-profile shows a clean gap at
  −361.5..−360.75, so the wall is not further out.

The export pass needs `--accept-iou "attached neighbours (Life Science Annex, Clapp, Crawford) and street/lawn
trees inside the 6 m verify buffer, plus an unowned pergola W of the SW wing; 0 lidar-only cells inside the
outline"`.

## Uncertainties

- The main entrance location (Tennyson Ave lawn stairs vs the N court vs Ruskin Ave) is not confirmed.
- The bridge soffit (15.0) comes from the lowest façade return. The service-drive clearance could be 0.3 m less.
- The N connector (35.4, v 644.5..655) straddles the Langley / Crawford outline line. It is modelled only to v 646.3.
- `M_WingB_Link` (16.85) is unexplained; check it on Street View.
- Small roof plant (stacks, rails, hatches above ~0.5 m) is left to the facade pass. The raw points are in
  `src/_pts.npy` (`src/fit_edges.py u-profile|v-profile|vrun`, `src/lidar_probe.py` with `TH=42.9`).

## Facades (pass 2, 2026-12-12)

Script: `src/facades.py` (re-runnable; it re-execs `massing.py` without saving, rebuilds every child collection of
`LANGLEY_HALL` except the massing, box UVs, runs the lidar check, saves). Evidence, viewed inside a render-lock burst
and used as reference only: Street View 165 / 199 Ruskin Ave (Aug 2021), the bridge from Ruskin Ave (Nov 2020,
Aug 2021), 142 / 148 / 179 Tennyson Ave (Sep 2022), Google top-down and 3D obliques of the court and wings.

### Massing changes made in this pass (`massing.py`)

- **NE wall plane is u −363.0**, not −361.9. The lidar wall returns at z 14–29 sit at u −362.9..−363.25 along the
  whole Ruskin Ave face. Only the roof band / fascia (29.8–32.7) and the shafts reach −361.9. `M_Bar` now stops at
  −363.0. New volumes: `M_Bar_Fascia` (u −363.0..−361.9, 29.8→30.75, dark metal; the band sits on it) and
  `M_Shaft_1..6` (1.6 m wide, ground→29.8, centres v 579.5 / 593.0 / 606.0 / 616.2 / 629.8 / 643.2 from the v-profile
  of returns at u −361.95..−361.2). The top-down coverage is unchanged.
- **`M_WingB_North` is the open entrance canopy** of the court entrance (Google 3D: a teal curved metal roof on white
  columns), not a room. It is now a roof slab with a 19.35 soffit (`MAT_WhitePanel` underside, `MAT_MetalRoof` top).
  Three white columns are in `facades.py`.
- Materials added to the massing: `MAT_MetalPanelDark` (fascia), `MAT_WhitePanel` (canopy).

### Elevations

- **NE (Ruskin Ave)**: buff limestone with 1.0 m window strips. Each strip has 5 storeys of a navy spandrel
  (`MAT_SpandrelGlassNavy`, floor → +1.2) under a light grey vision pane (`MAT_GlassGrey`), with an aluminium frame and
  transoms. Floors are F1 15.0 then every 2.9 m, and the strips stop at 29.5. Strip groups between the shafts are
  3/3/2/3/3 (pitch about 3.6 m, which matches Street View's 3 + 2 groups around v 606–616). The six shafts have a dark grey
  lower segment up to 14.85, five vertical ribs and joints every second storey. Under them runs a 13.95–14.85 louvre
  band (concrete piers on a 3 m module) that is dropped where the grade rises to it, over the pink exposed-aggregate
  plinth (`MAT_ExposedAggregate`). There is a stone sill course at 14.85. The roof band and fascia are dark grey
  (29.8–32.7) with a light coping. The N end (v 644.0..646.3) is the grey curtain-wall stair bay (4 × 10 grid).
- **SW face of the bar** (above wing B, the vault and the link, and down to the court at v 638.9..646.3): 14 strips at
  3.5 m pitch (v 599..644.5). Each strip starts at the first floor fully above the lower roof. There are no shafts on
  this side (Google 3D). The pink granite base is at court level, and the W parapet has a limestone coping.
- **SE end**: limestone over the pink aggregate plinth. A steel service door under the bridge (the SE end under
  the bridge was not seen clearly; it is a plausible placement).
- **Bridge** (NE and SW faces): light grey metal-panel box (`MAT_MetalPanel`, 15.0–30.4) with 3 rows of 10 square
  windows (15.9–17.3, 19.4–20.8, 22.9–24.3), panel joints, and 2 blank panel rows above. The greenhouse glass runs 30.4–34.1
  with white posts and beams, and white rafters and a ridge on the gable. The soffit over the service drive is a light
  panel.
- **Original greenhouse**: white frame of 24 bays with heavier posts every 6th (4 bays), rafters on both slopes, eave,
  sill and ridge beams (`GREENHOUSE_DETAIL`, no collide).
- **Wing A**: blank limestone on a pink granite base (top 15.35). Small dark vents at the base of both W faces. A W
  parapet and bump parapet were added (22.75→23.1), with light copings on all wing A parapets. N face: one small window
  (u −392.6, 19.4–20.8) near the E end.
- **Wing B**: the white ribbed-metal box (`MAT_WhitePanel`, ribs every 0.6 m) and the court storefront under the
  canopy.
- **Roof**: louvre panels on the penthouses, two roof doors, and dark fan heads on the four exhaust stacks.

### Entrances

| Entrance | Faces | uv | world xy | sill | grade (1.5 m out) | Built |
|---|---|---|---|---|---|---|
| **Main court entrance** (aluminium storefront, pair of glass doors, canopy on 3 white columns) | the court between wing A and Crawford, reached by the walk and stairs from Tennyson Ave | (−386.45, 633.40) | (−714.26, 200.93) | 15.05 | 15.03 | flush threshold, canopy over it |
| W entrance, wing A bump (pair of dark doors, glass transom, two lanterns) | the Tennyson Ave lawn | (−411.80, 611.40) | (−717.85, 167.56) | 15.00 | 14.25 | landing 1.4 m at the sill + risers of ≤0.30 down to the lawn (about 1.0 m drop), handrails |
| Side door, wing A N face (single steel door) | the court | (−403.80, 634.00) | (−727.38, 189.56) | 15.00 | 14.63 | landing 1.2 m, one step |
| Service door under the bridge (single steel door) | the service drive off Ruskin Ave | (−371.20, 577.30) | (−664.90, 170.21) | 11.86 | 11.71 | — |
| Roof doors (N penthouse W face; headhouse W face) | roof (not public) | (−374.6, 629.8); (−378.8, 589.8) | | 30.90 | | |

No door was seen on the Ruskin Ave face in the 165 / 199 Ruskin Ave panos. The building's Pitt address (4249 Fifth
Ave) is Clapp's, so the Fifth Ave doors are in Clapp. The main pedestrian entrance is the court entrance; this is
inferred from the canopy and the court walk, and no lettering was legible. **No `SIGN_` panels**: no legible
building lettering was seen.

### Landscape hand-off

- The court N of wing A (u −407..−381, v 634..646, paving at 15.0): the walk from Tennyson Ave with a stair and
  handrails up toward Crawford's plaza, planting beds, a lamp post and a small post sign. (148 Tennyson Ave pano)
- The Tennyson Ave lawn W of wing A (grade 14.3 at the wall to 12.6 at u −424), the lawn stair with handrails to the W
  bump entrance, and mature trees.
- The pergola / shade structure on the lawn W of wing A's NW corner (u −430..−408, v 625–640, three 3 m strips at
  17.2–17.6; see Verify).
- The Ruskin Ave lawn strip in front of the NE face: bike racks on a paved pad, Victorian lamp posts, and street trees.
- The service drive under the bridge (grade 10.3–11.6): loading dock with steps and rails at its SW end, dumpsters,
  bollards, the pink aggregate "Univ. Police EMERGENCY" phone enclosure and the grey louvred screen at Langley's SE
  corner on Ruskin Ave.

### Checks

- `hero.mjs verify`: `roof_residual_median_abs` 0.06, `roof_residual_p95_abs` 0.25, bias −0.036,
  `cells_model_only_beyond_1m` 0, `iou_osm` 0.9464, `iou_lidar_tolerant` **0.7614** (was 0.7585; it still needs
  the IoU waiver above).
- `hero.mjs stats`: 10,024 tris, 117 objects, 16 materials, shadow 656 / 3000, collider 4,858 / 16,000, ok.
- Renders: `renders/fac_ruskin165.png`, `fac_ruskin199.png`, `fac_bridge130.png`, `fac_tennyson148.png`,
  `fac_tennyson179.png` (eye 1.6 m over the DEM at the Street View pano positions), plus `fac_aerialNE.png` and `fac_aerialW.png`.

### Open points for review

- Storey heights: the strips use a 2.9 m rhythm from 15.0 to 29.5 to fit 5 rows under the fascia. The real floors
  may be taller, with the top row partly hidden behind the fascia.
- Shaft v positions come from lidar returns. The 616.2 one is 10 m from its neighbour, against about 13.5 m elsewhere,
  but the returns are clear.
- `M_WingB_Link` (16.85) is still unexplained (planter or areaway wall beside the canopy). It is plain limestone.
- The SE end under the bridge (service door) and the bridge's SW face were not seen directly; they mirror the NE face.
