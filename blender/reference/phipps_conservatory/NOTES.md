# Phipps Conservatory (`phipps_conservatory`): massing notes

OSM: relation/2785563 (`building=glasshouse`, 10,232 m²). It already contains the whole complex; relation/18260908
(`building=greenhouse`, the Victorian range, 4,513 m²) lies entirely inside it and must go in the manifest's
`hideProcedural`. Not CMU: set `"cmu": false`. The Center for Sustainable Landscapes (way/392348779, SE of the
exhibit hall) is a separate hero and is **not** modelled here; neither are the Schenley Park Café (way/305687963),
Botany Hall (way/1581787346, the red-roofed brick house S of the SE cross wing) or the garden structures north of
the range (the low bar at v -283..-276 is a garden pergola/hedge outside the outline).

Script: `src/massing.py` (re-runnable, runs the lidar check, saves). Helpers: `src/prof2.py` (p90 profiles),
`src/dsmstat.py`, `src/ground.py`, `src/scratch_pg.py` (ridge period), `src/frameview.py` / `src/cells_plot.py`
(rasters in `renders/`), `src/verify_cells.py` (dumps verify's lidar-only / model-only cells).

## Frame
Frame P, TH = 43.0 deg from east (OSM edges of the production range and the Victorian spine: 42.9-43.0 deg).
`u = x cos + y sin` (SW -> NE), `v = -x sin + y cos` (SE -> NW); `x = u cos - v sin`, `y = u sin + v cos`.
**The Victorian front faces +u** (NE, toward Schenley Drive, the Welcome Center dome and the oval lawn/fountain
plaza); the production range, Tropical Forest Conservatory and exhibit hall are at -u (SW, toward the wooded slope
down to Junction Hollow / Frew St). Grade ~12.8 around the Victorian range (DEM 12.3-14.0), falling to 7.7-9.5 at
the SW behind the TFC and exhibit hall.

## Lidar fit (hero/verify.json)
- roof residual median 0.144 m, p95 0.632 m, bias -0.03 (targets hold)
- `iou_lidar_tolerant` 0.861: **waived** (`--accept-iou`). Phipps sits in planted gardens ringed by trees: ~1,720 of
  the 1,732 lidar-only cells beyond 1 m are tree crowns *outside* the outline inside the 6 m verify band
  (red blobs in `renders/cells.png`). Inside the outline only ~10 lidar-only cells remain (edge cells: a pergola frame
  at the N corner u -640, v -274; the TFC arc corner; one cell at the SE cross-wing/spine corner), so the
  building-only IoU is ~0.998.
- `cells_model_only_beyond_1m` 4: the exhibit hall's east edge (u -644.2..-644.6, v -393..-404). Its flat roof
  (14.75, DSM flat median 14.80) stands only 2.2 m above the east grade (the hall is cut into the slope), between
  the kit's 2.0 m model / 2.5 m lidar coverage thresholds. The wall is at the OSM line and the roof returns reach
  u -643.5, so the geometry was left as measured.
- The glass lets many returns through to the planting: every roof here follows the **p90** of the returns, not the
  median. The worst residual cells are production-range ridge/gutter phase cells (±1 m on a 3.06 m sawtooth).

## Volumes (`PHIPPS_CONSERVATORY_MASSING`, 30 objects, 2,704 tris; SHADOW 2,198 / COLLIDER 2,198)
All glasshouse volumes are lofts of plan contours (a curvilinear roof = stack of shrinking stadiums; tiered hip =
stack of chamfered rectangles; domes = stacks of polygons). Bases go below grade (Victorian 11.0, production 10.5,
TFC/exhibit hall 7.0).

### Victorian range (Lord & Burnham, 1893), curvilinear iron-and-glass
| object | plan (frame P) | roof |
|---|---|---|
| `M_FrontSpine` | along v, centre u -595.15, walls u -599.8 / -590.5 (9.3 m), v -423.3..-303.5 (flat ends inside the crossings) | eave 15.0 at the walls, curvilinear to ridge 18.65 |
| `M_CrossNW` | along u -628.3..-561.1, centre v -303.5, 11 m wide, **semicircular (apsidal) ends** | eave 14.8, ridge 18.62 |
| `M_CrossSE` | along u -628.3..-560.9, centre v -423.3, 11.4 m wide, apsidal ends | eave 14.8, ridge 18.62 |
| `M_DomeNW` / `M_DomeSE` | octagonal domes over the crossings, centres (-595.4, -303.5) / (-595.4, -423.4), r 5.0 | 18.7 at r 5 -> 23.55 top |
| `M_PorchNW(+Stub)` / `M_PorchSE(+Stub)` | low glazed porches on the outer side of each crossing, u -602.7..-586.7, chamfered, a 3.8 m stub on the axis | 16.8 / 17.4 (lidar HAG 3-4.8; low confidence) |
| `M_PalmCourt` | u -604.4..-585.6, v -383.3..-343.3, chamfered corners 3 m | tiered hip: eave 19.2, 22.6 / 23.6 / 24.6 / 26.6 / 27.6 / 28.8 tiers, clerestory ridge 31.6 on v -374.5..-352 (u ±0.7 about -595.0) |
| `M_Vestibule` | masonry entrance block in front of the Palm Court, u -585.7..-578.5, v -370.5..-354.5 | flat 17.9 (DSM 18.06) |
| `M_WelcomeDome` | Welcome Center (2005) glass dome, 16-gon, centre (-571.0, -362.6), r 7.0 (the OSM circle r 7.6 is too big) | 14.8 at the rim, step at r 3 (upper tier 20.5), top 22.8-23.0 |
| `M_RearNW` / `M_RearSE` | rear spine along v, centre u -619.05, 9.6 m; NW piece v -353.7..-326.8 (apsidal NW end), SE piece v -398.4..-371.3 (apsidal SE end) | eave 16.0, near-straight gable to ridge 18.7 |
| `M_RearCentre` | hipped central rear house, u -631.8..-606.1, v -371.3..-353.7, chamfers 2.6 | eave 18.6 -> ridge 23.8 along u (-626.5..-612.5) |
| `M_RearCrossSE` | rear cross wing along u -626.2..-599.8 (apsidal W end, flat E end into the spine), centre v -409.3, 11.2 m | eave 15.0, ridge 18.7 |
| `M_LinkW`, `M_LinkPC` | flat links RC -> TFC side (u -637.6..-631.8, 16.1) and RC -> Palm Court (u -606.3..-604.2, 17.3) | flat |

The Victorian plan is two parallel N-S rows joined by cross wings: front row = spine + two apsidal cross wings with
octagonal crossing domes, Palm Court in the middle; rear row = rear spine pieces + central hipped house + SE rear
cross wing. The courts between the rows are open gardens (outdoor/sunken gardens), **not** roofed.

### Tropical Forest Conservatory (2006) and exhibit hall
- `M_TropicalForest`: plan = circular arc (centre u -647.8, v -367.4, R 21.6, apex u -669.4 at v -367.4) closed
  by v -388.4 (S), v -348.6 (N, against the production range) and u -637.6 (E). Roof = **one plane** falling NE:
  `z = 27.1 - 0.262 (u + 669.5)` (27.1 at the arc apex, 18.7 at the east wall); the profile across v is flat
  (25.0 at u -659, 21.2 at u -645). The arc wall is a tall vertical curved glass wall (imagery from the S), up to
  ~19 m above the SW grade.
- `M_ExhibitHall`: low flat-roofed hall S of the TFC (OSM plan, convex W wall, u -660.5..-643.1, v -413.5..-388.4);
  roof 14.75 covered with **solar panels** (imagery); glass curtain wall on the curved W/SW face, the lower level
  exposed on the SW where grade drops to ~8-9.
- `M_LinkTFC`: flat strip u -643.1..-637.6, v -388.4..-383.6, 15.2.

### Production greenhouses (SW, behind)
- `M_Production1..4`: Venlo-type gutter-connected range, **ridges along u**, period 3.06 m, ridges at
  `v = -296.25 + k * 3.06` (z 19.0), gutters half way (18.15). West wall steps (lidar, OSM is ~2 m further W):
  u -686.4 (v -348.6..-323.2), -689.4 (-323.2..-314.2), -693.0 (-314.2..-304.8), -696.3 (-304.8..-294.0).
  Ridged glass runs east to u -640.5.
- `M_ProductionService`: flat white service strip with PV along the east side, u -640.5..-633.2, v -348.6..-286.5, 18.4.
- `M_ProductionHeader`: taller house across the range, u -689.0..-640.5, v -294.0..-285.3, flat 21.45 in the massing
  (DSM flat median 21.42; the facade pass should give it its own ridges/gutters, period unknown, probably 3.06 too).
- `M_ProductionNorthW/E` + `M_ProductionNorthCorner`: north range v -285.3..-272.7 (u -677.4..-656) / -275.0
  (u -656..-641.5), ridged 18.95/18.2; corner box to u -639.4 for v -285.3..-280.8. An open steel frame / pergola
  stands in the OSM corner u -656..-641, v -275..-272.7 (no roof returns). OSM's NW corner (u -690.8..-677.4,
  v -286.5..-282) has no structure in the lidar and is left out.

## Materials (massing names; reuse them in the facade pass)
- `MAT_ConservatoryVaultGlass` - Victorian and Welcome Center glazing (contains *Glass* and *Vault* so night lighting
  treats it as vault glazing). The panes read milky / pale green-white in imagery (shade wash), with **white-painted
  iron and wood glazing bars** at close spacing (~0.6 m) and heavier ribs on the curvilinear eaves and domes.
- `MAT_GreenhouseGlass` - production range (milky Venlo glass, aluminium bars, white gutters).
- `MAT_TFCGlass` - TFC (clearer, larger panes, light grey aluminium structure; the curved wall has horizontal bands).
- `MAT_Limestone` - front vestibule (light buff stone, flat roof).
- `MAT_RoofMembrane` - white flat roofs (service strip, links); `MAT_SolarPanel` - exhibit hall roof.

## For the facade pass
- Glass is the hard part. Keep the massing volumes as the opaque shadow/collider source, and build the visible
  skin as glass with **ironwork** on top: (1) glazing bars as thin strips or a single "bars" mesh per wing following
  the roof profile (`MAT_PaintedIronWhite` / `MAT_MullionWhite`, opaque), (2) ribs at ~2.4-3 m centres on the wings
  and 8 ribs + a lantern/finial on each octagonal dome, (3) a low masonry/painted kneewall at the base of the
  Victorian walls (~0.8-1.0 m; glass walls rise to the eave at ~2.2 m above grade, then the curvilinear roof). Put
  bars/ribs in a `PHIPPS_CONSERVATORY_IRON_DETAIL` collection (cm_collide 0). Respect ≤ 60k tris and ≤ 8 visual
  meshes after pack (one primitive per material): consider making the massing faces themselves carry the glass
  material (as now) and adding only one iron mesh per area.
- Palm Court: the lidar shows a wide hipped lower roof, an inner tier and a narrow tall clerestory ridge (31.6). In
  the NE oblique it reads as a big tiered glass hall with a white-framed lantern/clerestory and a gabled front over
  the vestibule.
- Entrances: the public entrance is the Welcome Center on the NE lawn (the dome sits in a sunken entry court; the
  lobby is partly below grade, at ~12.0); the vestibule `M_Vestibule` joins it to the Palm Court. Secondary doors at
  the porches at the ends of the front spine.
- Lettering: no sign wording was verified on the obliques. If a sign is added, use a `SIGN_<n>` panel with the real
  wording only when legible in Street View, else a `(...)` note. Real font glyphs only.
- Uncertain: porch heights; the exact Palm Court tier geometry; the production header's ridge layout; whether
  `M_LinkW` is glazed or opaque; the Welcome Center step at r 3 (upper tier vs. oculus ring).

## Sources
- OSM relation/2785563 and relation/18260908 (architect tag: Lord & Burnham).
- USGS 3DEP lidar (ref.json): every height, wall line and profile above.
- https://en.wikipedia.org/wiki/Phipps_Conservatory_and_Botanical_Gardens (1893 Lord & Burnham glasshouse; 2005
  Welcome Center; 2006 Tropical Forest Conservatory and production greenhouses).
- Google Maps 3D obliques (reference only, not saved): headings 0 / 135 / 225 / 315 + top-down, 2026-12-03.

## Facades (pass 2)
Script: `src/facades.py` (re-runnable; re-runs `src/massing.py` without verify/save while recording every volume's
plan rings, builds the detail, box UVs, runs the lidar check, saves; ~5 min headless, most of it the clipping tests).
Camera spots for checks: `src/views.py` (eye 1.6 m over the DEM) -> `renders/facades/*.png`.

Approach for the glass: the 30 massing volumes stay as they are and *are* the glazing (materials unchanged in name;
`MAT_ConservatoryVaultGlass` darkened to (0.50, 0.60, 0.58) so the white ironwork reads against it, TFC glass
(0.42, 0.52, 0.54), production glass (0.70, 0.75, 0.74)). They remain the shadow source and the collider surfaces.
On top of them, generated from the recorded rings so every bar follows the lidar-fitted surfaces exactly:
- `PHIPPS_CONSERVATORY_IRON_DETAIL` (collection `cm_collide = 0`), all `MAT_WhiteMetal` (white-painted iron/aluminium):
  - `I_Victorian`: sash bars 6 cm wide at ~0.8 m up every face (wall + curvilinear roof, constant fraction across the
    loft rings); heavier ribs (12 x 10 cm, half sunk into the glass) every ~3.2 m and on every polygon corner (apses,
    chamfers, tiers); eave gutter (22 cm) on ring 0, a purlin at mid-roof, ridge cap. Domes: 8 corner ribs + 3 bars
    per facet + a purlin on every ring. Palm Court / rear centre: a purlin on every tier ring.
  - `I_WelcomeDome`: 16 ribs + one bar per facet, a ring on each of the 10 rings.
  - `I_TropicalForest`: curved and straight walls: mullions 1.8 m, horizontal bands 2.2 m; roof grid (rafters along
    the fall every 2.0 m, purlins every 3.0 m) on the plane; 45 cm white roof-edge fascia; exhibit hall curtain wall
    (mullions 1.5 m, bands 2.6 m) on the walls standing > 0.5 m over grade; link strip bars.
  - `I_Production`: Venlo bars down the slopes every ~1.25 m, ridge strips, white gutters (22 cm) at every valley and
    eave; end/side walls with mullions (0.8 m on the ends, 1.53 m on the sides) and rails at 0.6 / 2.4 m over grade;
    header house and service strip walls barred, header's flat glass roof on a 1.53 x 4.35 m grid.
  - Every bar is clipped against the other volumes (a segment whose midpoint, nudged 0.12 m out, is inside another
    volume is dropped: no bars inside the crossings, under the domes, in the spine through the Palm Court) and cut into
    straight pieces <= 2.4 m with 1.6 cm gaps. That is deliberate: straight vertical/horizontal pieces are facade
    relief to `kit/proxies.py` and are dropped from the collider, and pieces above the walk zone are < 2.6 m "specks"
    it drops, so the glass volumes stay exact in `COLLIDER_` (16k budget; 15,726 used, upper part not collapsed).
- `FACADE_VICTORIAN` (`F_Victorian`): a stone kneewall (`MAT_Limestone`, 14 cm proud, top = bilinear DEM + 0.75 m,
  sampled every <= 3 m, clipped like the bars) under every Victorian glass wall; glazed double doors (dark frame
  `MAT_MullionDark`, 1.8 x 2.4 m) in the outer ends of the NW and SE porch stubs at the local grade; the limestone
  vestibule's plinth, cornice, parapet and coping on its three exposed faces.
- `FACADE_WELCOME` (`F_WelcomeCenter`): stone base ring (DEM + 0.6) and glazed double doors (2.4 x 2.3 m) on the
  dome's +u (front lawn / Schenley Drive) facet.
- `ROOFS` (`R_ExhibitHall`): white fascia round the exhibit hall roof; 8 rows of PV panels (1.1 m deep, 14.70 ->
  14.92, tilted SW) so the panel tops average the DSM's 14.80 (a steeper first try, 14.85 -> 15.25, pushed the roof
  residual median to 0.157 and was lowered).
- No `SIGN_` panels: no wording could be verified (the Chrome Street View session was lost to another lane twice;
  the massing lane's obliques showed nothing legible). Lettering, if added later, must be a `SIGN_<n>` panel with the
  real wording (real font glyphs via the runtime), else a `(...)` note.

Materials (8, one primitive each after pack): `MAT_ConservatoryVaultGlass`, `MAT_GreenhouseGlass`, `MAT_TFCGlass`,
`MAT_Limestone`, `MAT_RoofMembrane`, `MAT_SolarPanel`, `MAT_WhiteMetal`, `MAT_MullionDark`. (`MAT_Concrete` is
defined by massing.py but unused.) A 9th material would exceed the 8-mesh budget.

Budgets (`node scripts/hero.mjs stats phipps_conservatory`, ok): 57,874 visual triangles (I_Victorian 31.8k,
I_Production 11.5k, I_TropicalForest 8.0k, I_WelcomeDome 2.4k, massing 2.7k, facades/roofs 1.4k); SHADOW 2,198 / 3,000;
COLLIDER 15,726 / 16,000 (walk zone 11,388 exact + upper 4,338). Headroom is only ~2k triangles: if the review adds
geometry, widen the Victorian bar spacing (`loft_iron(..., 0.8, 3.2)` -> 0.9 saves ~3k) or the Venlo spacing.

Lidar check (`hero.mjs verify --accept-iou`, ok): roof residual median 0.145 (massing 0.144), p95 0.622 (0.632), bias
-0.025, `iou_lidar_tolerant` 0.865 (0.861; waived, trees), `cells_model_only_beyond_1m` 4 (unchanged: exhibit hall E
edge, see above). The bars stand 1.5-6 cm proud of the glass, so they do not move the roof fit.

Uncertain / for the review:
- Real kneewall material and height (stone vs. painted brick; 0.75 m assumed) and the Welcome Center entrance layout
  (doors assumed on the +u facet at grade; the lobby is partly sunken).
- Bar spacing is a representative 0.8 m (Lord & Burnham sash bars are closer, ~0.5 m); rib spacing 3.2 m.
- PV row pitch/orientation on the exhibit hall, TFC band spacing, production header ridges (still flat, as massing).
- Street View comparison was not possible this pass (tab group closed by another lane); the renders in
  `renders/facades/` (front, nw, nw_eevee, se, sw_tfc, dome_close, aerial) were checked against the massing lane's
  oblique notes only.

## Entrance fix (2026-12-12): the lobby facade on the sunken court
The first review fix put the dome on a 15.3 "terrace" over a 24-gon limestone storey with the doors at lawn grade
(12.7). Re-checked against the 2024 LAZ (USGS 3DEP, class-split points), Street View (Jun 2013, in the court) and
Google 3D:
- The returns at 15.3-15.4 lie only at r 6.4-7.2 about the dome: that is the dome's eave ring. Bare ground (12.6-12.7)
  starts at r 7.6 all round. The dome stands **on the lawn / terrace** on a short vertical glazed drum: `M_WelcomeDome`
  ring 0 is now r 7.0 at 15.3 with the drum from 12.4 (just under grade), plus a low stone plinth (`F_WelcomeEntrance`).
- The **lobby is under the terrace**. It opens onto the round sunken entry court NE of the dome: floor 8.40-8.50 (class-1
  returns, so the DEM is interpolated over it), centre (-155.35, -641.55), wall face r 9.55 (circle fit of the
  8.45 -> 12.7 step), parapet top 12.8-12.97, canopy returns 11.4-11.7 on the axis (bearing 228, toward the dome).
  Street View: a curved cream facade with six segmental-arched glazed openings (three a side), dark bronze frames with
  three lights and a transom at the springing, raised stone archivolts; on the axis a glazed entrance between two
  projecting stone piers (two single glass doors with pull handles, a fixed centre light, sidelights and a transom)
  under a frosted-glass canopy on radiating dark fins; a cornice, the parapet and a dark picket railing on top.
- Massing: `M_WelcomeLobby` (annular sector r 9.85-12.6, bearings 133-323 deg, 7.85-12.72, bottom cap removed) and
  `M_WelcomeParapet` (r 9.45-10.10, 12.40-12.97). The old `M_WelcomeBase`, the 12.7 door, its canopy and arches and the
  15.3 deck railing are gone.
- Facade (`src/facades.py`, WELCOME CENTER section): `F_WelcomeCenter` (collides) = the wall skin at r 9.55 with the
  arched and entrance openings, reveals to the glazing plane r 9.80, the entrance piers (r 9.40); `F_WelcomeEntrance`
  (cm_collide 0) = glazing (MAT_ConservatoryVaultGlass), frames / mullions / fins / railing (MAT_MullionDark),
  archivolts, imposts and cornice (MAT_Limestone), the canopy (r 7.0-9.40, top 11.58, bearings 228 +- 13.8).
  Door sill = court floor 8.45; the doors stand 2 cm in front of the lobby block, so the player stops at the glass.
- The twin curved stairs, the outer court walls, the aisle bands and the cafe tables are landscape
  (data/landscape/phipps.json); the floor is held by terrain patches phipps_welcome_court (8.45, r 11.2) and
  phipps_welcome_court_mouth (4.6 % rise toward the NE mouth) in data/terrain_patches.json.
- Budgets: 57,196 visual tris, 8 materials / 8 meshes, SHADOW 2,538 / 3,000, COLLIDER 15,783 / 16,000 (walk zone 12,338
  exact, upper 3,445 decimated; the upper part was 4,338 before). Lidar check unchanged: roof median 0.09, p95 0.41,
  IoU 0.864 (waived, trees), model-only cells 4 (exhibit hall E edge).
- Uncertain: the exact number of door leaves behind the glare (two single doors read), arch count beyond the third
  bay hidden by umbrellas (three a side assumed, symmetric), railing picket spacing (0.4 m modelled; the real pickets
  are closer), whether the dome has doors onto the terrace (none modelled).
