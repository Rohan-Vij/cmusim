# Bellefield Boiler Plant (`bellefield_boiler_plant`, OSM way/302715370): massing notes

**Not CMU.** The manifest must carry `"cmu": false` (data/heroes/README.md): this is the shared Oakland steam plant
(owned by a consortium of Pitt, UPMC, CMU, the Carnegie Museums, the City and the Pittsburgh Public Schools).
OSM tags: `power=generator`, `generator:source=gas`, `alt_name=The Cloud Factory`.

## Facts (published)

- Built 1907 to heat the Carnegie Institute, designed by Longfellow, Alden & Harlow (Romanesque Revival).
  Steam service extended to Pitt (Cathedral of Learning) in the 1930s. Coal burning ended 1 July 2009; gas since.
- Stacks: the 1907 brick chimney (150 ft) was taken down in 2010. The one stack left is the **1966 concrete
  stack, 255 ft**. The lidar lip is 54.36, or 76.4 m above the east grade (-22 to -23.6), which matches 255 ft (77.7 m).
- Site: Junction Hollow, behind (south-east of) the Carnegie Museum of Natural History, between the museum hill
  (west) and S Neville St / the rail cut (east). Schenley Drive's bridge passes just south of the south gable.
- Source: https://en.wikipedia.org/wiki/Bellefield_Boiler_Plant

## Frame and grade

Frame P: `TH = 68.95 deg` from east, i.e. the ridge axis, found by a least-squares fit of the gable returns.
OSM's outline is about 0.5 deg off and about 0.5 m out, so use the lidar lines below.
`u = x cos + y sin` (NNE, along the hall), `v = -x sin + y cos` (WNW, across). `x = u cos - v sin`, `y = u sin + v cos`.
**East (low v)** faces S Neville St / the yard. **West (high v)** faces the wooded museum slope.

Grade: about -23.6 along the whole east side (yard). The west wall stands against a retaining slope: DEM -19 to -20
at the wall, rising to -10 by v 199. Every volume starts at `BASE = -24.0`.

World corners (x, y): hall SE (-310.03, -347.70), hall SW (-329.44, -340.23), hall NE (-290.04, -295.76),
north block NE (-285.37, -281.70), north block NW (-301.19, -275.61). Stack centre (-308.40, -287.95).

## Volumes (`BELLEFIELD_BOILER_PLANT_MASSING`, built by `src/massing.py`, 29 objects, 520 tris)

| Object | u | v | z | What |
|---|---|---|---|---|
| M_Hall | -435.85 .. -391.5 | 164.45 .. 185.25 | eaves -1.65, gable 0.30/m (16.7 deg), ridge 1.47 | boiler house |
| M_HallNotch | -391.5 .. -380.2 | 164.45 .. 182.3 | same roof | NW end: the west wall steps in by the stack |
| M_Monitor | -435.2 .. -381.4 | 172.2 .. 177.3 | eaves 2.72, ridge 3.02 | ridge ventilator / clerestory monitor |
| M_MonitorW | -396 .. -383 | 177.2 .. 178.3 | 2.6 | raised strip beside the monitor (vent / duct) |
| M_RoofBoxSW | -435.0 .. -429.6 | 177 .. 181 | 1.3 | small white penthouse on the west slope, south end |
| M_NorthBlock | -380.2 .. -365.4 | 165.15 .. 182.1 | -6.1 flat | north block (about 17.5 m) |
| M_FanDeck | -380.2 .. -366.6 | 170.3 .. 177.2 | 1.9 | cooling-fan housing: 6 large fans (2 rows of 3) on top |
| M_EastBox / Upper | -411.7 .. -401.0 / -410.3 .. -402.8 | 147.2 / 150.9 .. 164.65 | -15.5 / -14.0 | 2-storey east annex (OSM bump) |
| M_E_Shed | -422.0 .. -417.8 | 158.8 .. 164.55 | -18.5 | shed on the east wall |
| M_E_PipeRack | -435.6 .. -433.2 | 143.5 .. 164.55 | -18.4 .. -17.1 | steam line running east from the south end on a trestle |
| M_S_Dock / Porch / DockW / WallW | south of u -435.85 | | -20.4 / -18.8 / -20.6 / -17.0 | low dock, SE vestibule, SW block, slope walls |
| M_W_BoxS / BoxM / Low | -429.5..-425.5 / -417.5..-411.5 / -425.5..-419.6 | 185.15 .. 193.5 | -5.7 / -5.0 / -15.0 | west-side boxes |
| M_W_StepA..D | -411.5 .. -398.8 | 185.15 .. 199.5 | -3.0 / -4.0 / -5.8 / -5.0 | stepped block on the slope; a grey steel pipe bridge leaves it WNW into the trees (seen in obliques) |
| M_W_LeanTo | -401.6 .. -383.8 | 185.15 .. 188.6 | -14.2 | low lean-to along the west wall |
| M_W_BoxN / Shed / NorthAnnex | | | -10.3 / -15.6 / -12.3 | small west-side service sheds near the stack |
| M_NE_Low | -366.2 .. -362.6 | 155 .. 166.5 | -15.5 | low annex or stair at the NE corner (**uncertain**) |
| M_Stack | centre (-308.40, -287.95) | | -24 .. 54.36 | 1966 concrete stack, r = 2.80 - 0.0125 (z - 2): 3.13 at the base, 2.15 at the lip; 24 segments |
| M_StackGallery | same | r 4.1 | 15.0 .. 15.6 | service gallery ring (lidar r 3.8 to 4.1 at z 15 to 16, rail returns to 19) |

## For the facade pass

- **Hall walls:** buff / tan brick, heavily weathered and soot-darkened (reads grey-tan in the obliques). The style
  is Romanesque Revival. Wall height is about 22 m from the east grade (-23.6) to the eaves (-1.65). It is one tall
  boiler hall inside, with no floor plates showing on the outside.
  - **East elevation (S Neville St, v 164.45):** about 11 bays. An upper row of tall **round-arched windows** with the
    spring line roughly two-thirds up the wall, and a lower row of tall rectangular windows (dark, many boarded or
    louvred). Pilaster strips between the bays, and a corbel / cornice band at the eaves. The east annex (M_EastBox)
    covers bays 7 to 9 from the south. A silver cylindrical tank and a shed stand by its south side.
  - **South gable (u -435.85), facing Schenley Drive:** a pedimented gable end. The raking cornice follows the
    0.30 roof slope and the monitor shows above it. Three round-arched windows in the upper zone, smaller windows and
    a door below. The vestibule M_S_Porch is at its SE corner, the dock M_S_Dock in front, and the steam-line trestle
    leaves eastward at about z -17.
  - **West elevation:** mostly hidden by the lean-to, the service boxes and the hillside trees. Model it plainer.
  - **North block:** brick, flat roof at -6.1 with a parapet. The fan housing is a steel frame with louvred or
    grilled sides and 6 large round fan shrouds on top (about 3.5 m diameter each, 2 rows of 3).
- **Roof:** corrugated metal, grey-tan (`MAT_MetalRoof`). The monitor along the whole ridge has louvred or
  glazed sides about 1.6 to 2.3 m tall (from the hall roof at 0.4 to 0.7 up to the monitor eaves at 2.72).
  The white penthouse M_RoofBoxSW is at the south end of the west slope.
- **Stack:** light grey concrete (`MAT_Concrete`), a plain slightly tapered cylinder with a dark (soot) band at the top
  2 to 3 m and a steel service gallery with a railing at z 15 to 19. A steel breeching duct and a framed structure
  join it to the north block at about z -6 to 0 (returns of -8 to +8 round the base at v 177 to 186). Add those as
  detail with `cm_collide = 0` where thin.
- **Lettering:** none seen on any elevation in the obliques. If a real sign turns up, use real font glyphs on a
  `SIGN_<n>` panel (never strokes or boxes), or give the panel a `(...)` note if the wording can't be read.
- **Materials used so far:** MAT_BuffBrick, MAT_MetalRoof, MAT_RoofMembrane, MAT_MetalPanel, MAT_Concrete, MAT_SteelGalv.

## Lidar fit (`node scripts/hero.mjs verify bellefield_boiler_plant`)

`iou_lidar_tolerant` 0.9792, `roof_residual_median_abs` 0.094 m, `roof_residual_p95_abs` 0.255 m,
`cells_model_only_beyond_1m` 0, `targets_missed` []. The 46 lidar-only cells are:

- trees NE of the north block (u -366 to -359, v 176 to 188; DSM up to +1.8, irregular);
- a **steam plume** over the east annex (u -417 to -411, v 158 to 164, returns z 2 to 8, sparse and blown east:
  "The Cloud Factory"), which is not a solid;
- hillside walls and trees at the SW corner and on the west slope.

## Uncertainties

- The west-side service structures (M_W_*) and M_NE_Low are taken from flat lidar returns and the obliques only.
  Their walls, materials and heights above the sloping grade are rough. The pipe bridge west of M_W_StepA..C is
  steel framing in the obliques (left out: thin).
- The OSM outline steps in at v 182.3 north of u -391.5. The lidar agrees (no roof returns there), but it's unclear
  whether that corner is open or a lower roof hidden under the breeching.
- The eave overhang isn't resolved. The volumes run to the eave lines, so set the facade wall planes about
  0.3 to 0.5 m in where a cornice projects.

## Integration reminders (not this pass)

- Manifest: `"cmu": false`. Sources: the Wikipedia page above.
- After integration: `uv run --project pipeline python pipeline/tree_hero_clash.py --hero bellefield_boiler_plant --fix`,
  then `uv run python build_landscape.py` in pipeline/, re-check, and commit the tree fix.

## Facades (`src/facades.py`, re-runnable: re-execs massing.py, rebuilds every non-massing child collection, UVs, verify, save)

**Imagery:** Street View Mar 2025 (reference only, nothing saved): the east yard gate on S Neville St looking WNW
(camera about u -398, v 135), the south end of S Neville St looking NNW at the SE corner (about u -458, v 144) and Boundary St
looking WSW at the north block and the stack (about u -361, v 126). Matching `render_view.py` cameras, eye 1.6 m above
`REF_terrain`: `renders/facades/sv1_east.png`, `sv2_se.png`, `sv3_ne.png`, plus close-ups `close_se_eave.png`,
`close_annex.png`, `close_corbels_wb.png` and `aerial_se.png`.

**Correction to the massing notes:** the hall and the north block are brick **painted off-white**. It reads cream on the
shaded south gable and white in the sun; it is not bare buff brick. New material `MAT_PaintedBrickWhite` (0.85, 0.84, 0.80).
The 2-storey east annex and the east shed are tan brick (`MAT_BuffBrick`). The slope walls (`M_S_WallW`) are concrete. The stack reads
white-grey (`MAT_Concrete` 0.78), with no soot band visible in 2025.

**How the walls are built:** the massing hall (`M_Hall`, `M_HallNotch`) and `M_NorthBlock` are rebuilt with their skinned walls pushed in
by `IN = PROJ + D = 0.20 + 0.35`. A 0.35 m masonry skin with real reveals stands in front, with its outer face 0.20 m inside the lidar
eave line. The corbel table's frieze and the concrete coping project the 0.20 m back out to the lidar line. Roof slopes are unchanged (`roof_z`).
The notch's west wall (v 182.3, by the stack) is not skinned. `M_E_PipeRack` (a solid box) is replaced by
`M_E_PipeDeck`, a 0.2 m grating deck that stays a shadow source, plus two 0.9 m insulated pipes and four steel portals in `F_E_Annex`.

| Elevation | What is modelled |
|---|---|
| East, hall (v 164.65) | 11 bays at 5.0 m (centres `U_S + 2.9 + 5k`). Upper row: round-arched 2-light windows 2.0 x 3.8 m (sill -9.8, crown -6.0, white frames, projecting sills); bays 10 and 11 (north) are **blind** arches. Lower row: steel sash 4 x 6 lights, 3.2 m wide, segmental head (sill -19.0, crown -12.3); bay 1 is a tall blind round-arched recess; bays 5 to 7 are behind the annex. Louvred openings at grade, bays 8 to 11. Two downspouts. |
| East, north block (v 165.35) | 2 lower windows like the hall's at u -376.6 / -369.4, a grade louvre, and its own corbel table under the -6.1 roof. |
| North block north (u -365.6) | 2 rectangular 3 x 2 windows at z -12 to -10 (**uncertain**: seen only obliquely from Boundary St). Corbel table. |
| West, hall (v 185.05) | Plain skin with upper arched windows only at bays 1, 3 and 9, where the service blocks leave them clear. **Uncertain**: hidden in every view; symmetry with the east assumed. |
| South gable (u -435.65) | 3 arched windows up (v centre ± 4), 2 lower steel-sash windows (± 5), a centre door. Raking frieze, coping and brackets up both rakes; a frieze along the eave line ties the corners together. |
| Corbel table | Long narrow brackets (0.2 wide, 0.55 pitch, 0.15 proud) from -3.25 to -2.4, under a frieze band -2.4 to -1.95 (0.2 proud) and concrete coping -1.65 to -1.48. North block: brackets -7.65 to -6.85, band -6.85 to -6.45, coping -6.1 to -5.95. This matches the SV "row of long brackets" at the top of every wall. |
| East annex | Dark flat roof edge overhanging 0.8 m (lidar returns reach v ~146.4; 1.1 m made a model-only cell). An upper door at u -404.4 to -403.2 (z -18.5 to -16.35), reached by a 16-riser steel stair rising north along the east face to a 3 m landing, with rails. A louvre at grade. 2 x 2 windows on the north face. Two galvanised steam vents rise from the raised roof to z 0.2 and 1.2 (the lidar plume at z 2 to 8 drifts from these). A cream tank at u -416.6, v 154.6, 2.2 m tall (the lidar's ~2.4 m blob). |
| Roofs | Monitor: louvred long sides with posts every ~3 m and 6 slats. Fan housing: two tiers of louvred panels in a white frame on E, W and N, 6 fan shrouds (r 1.75) with dark fan discs, and a pipe rail at +1.0. Ridge caps beyond the monitor ends. A door on the SW penthouse. |
| Stack | White railing (2 rails, 12 posts) on the z 15 gallery, and ladder rails on the east face from the north-block roof to the gallery. |

**Sign:** `SIGN_1` is on the annex's east face under the roof edge, left of the upper door: u -411.0 to -405.6, z -17.75 to -16.45,
with text `BELLEFIELD\nBOILER PLANT`. The plate is the wall's own material (`MAT_BuffBrick`), so only the runtime's real font glyphs show. The SV letters are
**dark grey capitals applied straight onto the wall** (no panel). At integrate, give it a `data/signs.json` style (dark grey
text, background none). That file is shared, so this lane did not touch it. The "654" street number by the lower door is not modelled.

**Collections:** `_FACADE_E` (`F_E_Hall`, `F_E_NorthBlock`, `F_E_Annex`), `_FACADE_N`, `_FACADE_W`, `_FACADE_S`, `_ROOFS`. Non-colliding
detail (`cm_collide = 0`) is in `_WINDOW_DETAIL` (sash bars, louvre slats), `_STAIR_DETAIL` (rails, stringers, annex window frames),
`_ROOF_DETAIL` (monitor posts and slats, fan-housing frame and rail), `_STACK_DETAIL` and `_SIGNS`.

**Numbers:** 11,185 triangles in 46 objects with 11 materials (`MAT_BuffBrick`, `MAT_Concrete`, `MAT_Glass`, `MAT_Louvre`, `MAT_MetalPanel`,
`MAT_MetalRoof`, `MAT_MullionDark`, `MAT_PaintedBrickWhite`, `MAT_RoofMembrane`, `MAT_SteelGalv`, `MAT_WhiteMetal`).
SHADOW is 520/3000 (from the massing) and COLLIDER is 5,475/16,000. Verify: `iou_lidar_tolerant` 0.9793 (massing 0.9792),
median 0.094 m, p95 0.255 m, model-only 0, lidar-only 46 (unchanged), `targets_missed` [].

**Known simplifications for the review:** the corbel table uses plain rectangular brackets (SV: long brackets, no small arches
read at that distance). The steel sash is a regular 4 x 6 grid. The pipe bridge west of `M_W_StepA..C` and the breeching
between the stack and the hall-notch corner are not modelled (the stack's base already overlaps the notch corner by about 1 m). The ground
floor of the west side and all west-side service sheds are still plain massing.

## After the review (export pass)

- `M_Stack` stops at the flue floor `STACK_MOUTH` 53.9. `F_Stack_mouth` (STACK_DETAIL) adds the lip band (outer r 2.225,
  top 54.36; round 2: outer r 2.08), the open flue (r 1.65, sooted wall) and a dark floor. **Plume anchor:** stack mouth centre (−308.40, −287.95),
  z 54.36, flue r 1.65.
- New massing: `M_Breeching` (u −387…−381, v 182.25…186, z −11.8…−8.9), the duct from the notch corner into the stack;
  `M_NotchLow` (u −391.5…−387, v 182.2…185.15, top −17.2), the low roof in the notch.
- See REVIEW.md "Fixes after review" for the rest.

## After review round 2 (export pass, 2026-12-03)

- Stack radius refit to the lidar: `stack_r(z) = 2.69 - 0.0137 (z - 2)` (3.05 at the base, 1.97 at the lip); lip outer r 2.08.
  **Plume anchor:** stack mouth centre (-308.40, -287.95), z 54.36, flue r 1.65, outer lip r 2.08.
- New massing: `M_PipeBridgeN` (the elevated steel pipe bridge, u -377...-375, v 177.2...200.5, z -1.6...-0.4, landing on the
  museum slope) and `M_RoofBoxW` (rooftop box on the west slope). `M_Monitor` now runs to u -379.0.
- The corbel table is now an arched corbel table (`F_CorbelTable`, non-colliding). See REVIEW.md "Fixes after review (round 2)".
