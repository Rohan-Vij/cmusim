# Greek Quad house way/27630262 (Alpha Sigma Phi, 5031 Forbes Ave): massing notes (for the facade pass)

OSM way/27630262 (`building=yes`, no name or address tags). Collection `GREEK_HOUSE_27630262`, massing in
`GREEK_HOUSE_27630262_MASSING` (`src/massing.py`, re-runnable:
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630262.blend --python blender/reference/greek_house_27630262/src/massing.py`).
The script rebuilds the collection, runs the lidar check and saves. `ref.json` and the `.blend` were made fresh with
`hero.mjs ref` / `hero.mjs blend` at the start of this pass.

Analysis scripts (all in `src/`, numpy on `ref.json`, grid G below): `look.py` (max-z grid at any step / window, also
writes `_pts.npy`), `edges.py` (histogram of outermost roof points and wall-face returns across one side),
`bands.py` (per-metre roof-edge p98 and wall-return median along one side), `pick.py` (raw-point stats in a G box,
`list` prints the highest points), `lidar_only.py` (classifies every lidar-only cell of the IoU check, with a category
summary at the end).

## Identity (put this in the manifest name)

- **Alpha Sigma Phi.** Street View from Forbes Ave (Nov 2024, pano labelled 5032 Forbes Ave) shows large raised
  Greek letters **"ΑΣΦ"** (cream / light grey, ~0.6 m tall) on the cream stucco S face of the long block's E part,
  over the ground-floor storefront glazing. CMU Fraternity & Sorority Life history: "Fall 2021: Alpha Sigma Phi moves
  onto the Greek Quad".
- **Address 5031 Forbes Ave.** Google labels the Forbes Ave pano right in front of the wing "5031 Forbes Ave"
  (Sep 2022). CMU FSL history: Delta Gamma moved onto the Greek Quad into 5031 Forbes Avenue in July 2007, so this
  was the Delta Gamma house before Alpha Sigma Phi (the CMU Greek Quad housing page lists 5031 Forbes Ave among the
  Quad houses). No Google place pin on the building itself.
- Suggested manifest name: **"Alpha Sigma Phi House (Greek Quad)"** (or "Alpha Sigma Phi, 5031 Forbes Ave").
- Sources (published, for the manifest):
  - https://www.cmu.edu/fsl/about/history.html (Delta Gamma into 5031 Forbes Ave 2007; Alpha Sigma Phi onto the
    Quad fall 2021)
  - https://cmu.edu/housing/our-communities/greek-housing/greek-quad.html (Greek Quad addresses incl. 5031 Forbes)
- No architect / year found. Same family as the other Quad houses (way/27630035, 27630031): late-1950s / 1960s
  three-storey flat-roofed dormitory block in red brick, with later cream stucco (EIFS-like) panels.

## Site

On the N side of Forbes Ave between Morewood Pl (W) and Devon Rd (E), E of the Alumni House (way/27630034). The
wing points SSW to Forbes Ave across a lawn with big street trees; Morewood Pl runs up the W side (Carnegie Mellon
"Bramer House / Greek Quadrangle" sign at the corner); a parking lot and service area ("5035") lie N of the long
block; Devon Rd (cobbled, with a stone retaining wall, railing and a row of arborvitae against the E wall) on the E.
Grade (DEM): **18.4-18.6 along Forbes** in front of the wing's S end, 18.6-19.4 by the terraces either side of the
wing, **~20.0** along the long block's S, W and E sides, 19.4-19.7 on the N side.

## Google survey (one render-lock burst, viewed only, nothing saved)

Top-down 2D (118 m), one 3D oblique from the S (heading 0), Street View: Forbes Ave Sep 2022 (heading 23, wing S end,
tree in front), Forbes Ave Nov 2024 (headings 318-340 from the SE, letters), Devon Rd Nov 2020 (heading 250, E end
wall), Morewood Pl / Forbes Jun 2019 (heading 45-60, SW: W terrace), Morewood Pl Nov 2020 (heading 170, N side + NW
annex).

- **Overall:** 3 storeys, flat roof with a dark metal coping on a low parapet, no penthouse.
- **Materials:** red-brown face brick on the **wing's S end** (Forbes face plus its short side returns), the **E and
  W end walls** of the long block and the whole **N side**; **cream / beige stucco panels** on the **S faces of the
  long block** either side of the wing, and on the **wing's W and E side faces** behind the terraces (the 3D view
  shows cream on the wing E face and the main S face E part; the 2019 SW view shows cream above the W terrace).
- **Windows:** white / light aluminium sliders, ~1.4-1.6 x 1.1 m, many with window AC units, 3 rows on the stucco
  faces (on the main S face E part: 2-3 per floor); the N side has paired sliders in 3 rows (~6-8 per floor) with AC
  units; the E end wall is blank brick (a narrow vertical glazed strip at its S end, by the SE corner).
- **Wing S end (Forbes):** red brick, plain; a tall narrow **vertical stair glazing slot** (3 storeys, ~0.6 m wide)
  in the brick return at the SE corner of the wing where it widens (u ~333.6-334.2, v ~92.85), with a door at its
  foot; a matching slot on the W return is likely (not seen, tree). The raised parapet along this S front (Z 29.85)
  reads as a slightly taller brick band with the coping.
- **E of the wing:** a raised terrace in front of the main S face E part: ground-floor **storefront glazing** (dark
  frames) under the **ΑΣΦ** letters, white metal pipe railings, a brick plinth, shrubs / ornamental grasses and a red
  shrub along Forbes. Lidar: a flat surface 21.7-22.4 over u 334.2-339.8, v 92.6-95.0 plus a strip u 334.2-335.7,
  v 90-92.6 along the wing (no points >1.5 m above grade in the band v 95-98.95 right against the main S face).
  Probably a deck with a solid parapet or a flat canopy; not modelled here (facade pass / landscape).
- **W of the wing:** a raised terrace with white railings and a stair / ramp down to Morewood Pl, brick plinth,
  cream stucco wall with storefront glazing behind it (2019 view); lidar rail tops 22.2-22.5 at u 317-319.2,
  v 90.5-93.
- **N side:** red brick, 3 rows of windows, the **brick chimney** (wide, standing proud of the wall by 1.25 m and
  ~1.5 m above the roof), the **NW annex** (one-storey brick lean-to with a dark shed roof) beside a concrete stair
  with railings down to the N parking lot; dumpsters, a utility pole and AC units along the N wall.
- **E end (Devon Rd):** blank red brick gable-less wall with the coping; a security light near the top at the S
  corner; the **E lean-to** (lidar only, hidden by the arborvitae in the 2020 pano).
- **Roof (top-down / 3D):** light grey membrane, two brown **mushroom exhaust fans** near the wing junction, a long
  white **unit / duct run** along the E end, one small vent.

## Frame

Grid G: TH = **-23.7 deg** (clockwise from east).
- u = x cos + y sin runs ALONG the long block (larger u = ESE, toward Devon Rd).
- v = -x sin + y cos runs ACROSS it (larger v = NNE, away from Forbes Ave; the wing is at small v).
- Inverse: x = u cos - v sin, y = u sin + v cos.
At -23.7 deg every OSM edge is axis-parallel (bearings -23.7 / 66.2 deg). The OSM outline is ~0.6 m short of the
lidar on the wing's W side and ~0.4 m on the N side; the model follows the lidar.

## Massing (all heights Z = NAVD88 - 272)

| Object | Plan (G) | Z | Evidence |
|---|---|---|---|
| `M_Walls` (one concave prism, 16-gon) | long block u 311.20..342.25, v 98.95..111.10, end bays to v **111.50** over u 311.20-314.85 and 338.95-342.25; wing u 319.85..333.60 (v 92.85..98.95), its S end widened to u 319.30..334.20 for v 89.60..92.85 | ground - 1 (17.58) → **29.30** (membrane) | `bands.py`: W wall returns 311.2-311.4; E 342.0-342.3; S (both sides of the wing) 98.88-99.03; N 111.00-111.22, end bays 111.49-111.58 (`edges.py`: returns stop at u 314.6-314.8 / start at 339.0); wing W 319.79-319.97 / E 333.53-333.84, S end W 319.23-319.35 / E 334.17-334.32, step at v 92.9-93.0 both sides; wing S face 89.58-89.68. Membrane: 3619 points p50 29.29 (main), 1262 points p50 29.34 (wing). |
| `M_Parapet_01..15` | 0.30 m inside every wall line except the wing's S face | 29.25 → **29.50** | edge strips p95 29.46-29.52; brick with metal coping (top = `MAT_MetalPanel`) |
| `M_Parapet_S_Wing` | u 319.30-334.20, v 89.60-90.10 | → **29.85** | a raised band v 89.5-90.1 at 29.65-30.06 (p50 29.80) across the whole wing front |
| `M_Fan_W`, `M_Fan_E` | u 324.05-325.60 / 328.00-329.50, v 99.25-100.90 / 99.30-101.00 | → 30.80 | points 30.5-30.86; brown round mushroom fans in the top-down / 3D (round them in the facade pass) |
| `M_Vent_1` | u 324.60-325.20, v 103.40-103.90 | → 30.15 | 29.8-30.18 |
| `M_Unit_E1` / `M_Unit_E2` | u 337.70-339.65, v 104.60-107.90 / 107.90-111.25 | → 30.70 / 30.30 | 30.6-30.7 (S part), 30.1-30.35 (N part); white unit / duct run |
| `M_Chimney_N` | u 325.60-327.95, v 110.60-112.35 | ground → **30.85** | points 30.3-30.89, wall returns to v 112.25; Street View N side |
| `M_Annex_NW` | u 311.15-315.10, v 111.50-114.25 | ground → shed 22.00 (S) / 21.10 (N) | points 21.95 at v 111.85 falling to 21.1 at 114.2; brick lean-to with a dark roof (Nov 2020) |
| `M_LeanTo_E` | u 342.25-345.00, v 105.00-108.30 | ground → shed 23.10 (W) / 22.40 (E) | a solid plane (spread 0.07 m) falling E, look.py 0.25 m grid; grade 20.06; not seen (arborvitae) |

25 objects, 348 triangles. Materials: `MAT_BrickRed` (walls, parapets, chimney, annex, lean-to; shared name),
`MAT_RoofMembrane` (light grey flat roof), `MAT_MetalPanel` (coping tops, fans, unit, vent, shed roofs). The facade
pass adds the stucco panels (`MAT_Stucco`, shared with Donner House and way/27630035), glazing, the storefronts,
terraces, railings and the `SIGN_` for the letters (text `ΑΣΦ`).

**Floor levels (estimate):** roof membrane 29.30, coping 29.50. Grade ~20.0 around the long block; three storeys
from ~20.3: floor-to-floor ~2.9 m (20.3 / 23.2 / 26.1), roof structure ~0.3. At the wing's S end grade drops to
18.5, so its Forbes face shows ~1.8 m more brick (a plinth / partly exposed lower level). The terraces either side of
the wing sit at about the ground-floor level (storefront glazing on the deck); exact deck heights unknown (rail tops
22.2-22.5 W, flat 21.7-22.4 E).

Key world points (x, y):

| Point | x, y |
|---|---|
| Long block corners SW / SE / NE / NW | 324.73, -34.48 / 353.16, -46.96 / 358.20, -35.47 / 329.77, -22.99 |
| Wing S corners W / E | 328.39, -46.30 / 342.03, -52.29 |
| House centre | 340.55, -37.00 |
| Chimney (N wall) | 344.06, -29.26 |
| NW annex / E lean-to | 332.07, -22.47 / 357.47, -40.50 |
| Fans W / E, E unit | 337.64, -38.89 / 341.28, -40.44 / 353.51, -37.34 |
| E terrace / W terrace | 346.16, -49.84 / 328.22, -43.93 |
| ΑΣΦ letters (main S face E part, mid) | 349.27, -45.25 (face v 98.95, u ~335-341) |

## Lidar check (`hero.mjs verify`, report `hero/verify.json`)

- `roof_residual_median_abs` **0.05** (target 0.15), `roof_residual_p95_abs` **0.18** (target 1.0), bias -0.04,
  `cells_model_only_beyond_1m` **0**, 293 cells compared. Worst cells are DSM cells catching the E unit's edge
  (+0.5-1.0 m).
- `iou_lidar_tolerant` **0.797**, waived with `--accept-iou` (gate ok, target 0.97 missed). All lidar-only cells are
  not house structure (`lidar_only.py`, raw points per cell, ~177 cells):
  - 122 tree crowns: the big street trees along Forbes Ave S of the wing (u 316-334, v 83.8-89.4, z to 33, spread
    1-4 m) and the large tree W of the long block (u 306-310, v 98-113, z to 35);
  - 27 cells of the raised E terrace / deck by the wing (flat 21.7-22.4) and its shrubs;
  - 13 W ramp / deck railings and shrubs SW of the wing (z 22.3-23.8);
  - 11 other low shrubs / railings along Forbes; 4 DSM-only edge cells (no raw points).

## Not modelled (facade pass / landscape)

- The two terraces either side of the wing (decks, brick plinths, white pipe railings, stairs / ramps), the stucco
  panels, storefronts, windows, AC units, the stair glazing slots, the entrance doors and the ΑΣΦ letters.
- The N stair with railings by the annex, dumpsters, utility pole; the Devon Rd stone wall, railing and arborvitae.

## Uncertainties

- The E terrace object (flat 21.7-22.4) may be a deck or a flat canopy; the band v 95-98.95 behind it has no points
  above 1.5 m, so the storefront face is open to the sky there.
- The E lean-to is lidar-only (hidden by arborvitae in the only Devon Rd pano).
- Which faces are stucco vs brick on the wing's W side comes from one 2019 pano partly hidden by a tree.
- The letters' exact position along the main S face E part (u ~335-341) and their height (~22.6-23.2 over the
  storefront) are estimates from Street View.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630262.blend --python
blender/reference/greek_house_27630262/src/facades.py`. It re-runs massing.py, rebuilds every other child collection,
adds box UVs, runs the lidar check and saves. Every PLAN edge (CCW, right = outward) gets a skin 0.12 m proud of the
massing wall with 0.10 m window reveals. Skins extend past convex corners and are trimmed at concave ones. The wing's S
front skin and coping rise to 29.85 (the raised parapet), and so do the first 0.5 m of the wing's side faces.

Collections:
- `_FACADE_S/E/N/W`: skins and the W canopy.
- `_WINDOW_DETAIL`: frames, stiles, AC units, slot bars, vent, downspout, annex door. No collide.
- `_ROOFS`: dark coping on every parapet, chimney cap.
- `_ROOF_DETAIL`: round hoods on the two mushroom fans, louvres on the E unit.
- `_TERRACES`: plinths, decks, stairs, E canopy and posts.
- `_RAIL_DETAIL`: white pipe railings. No collide.
- `SIGN_DETAIL`.

Totals: 4,712 tris, 8 visual materials:
- from the massing: `MAT_BrickRed`, `MAT_RoofMembrane`, `MAT_MetalPanel`;
- new: `MAT_StuccoCream`, a cream EIFS stucco (linear 0.76/0.69/0.52). It is not Donner's white `MAT_Stucco` or the tan
  `MAT_StuccoTan` of way/27630035;
- shared: `MAT_GlassDark`, `MAT_DarkBronze`, `MAT_WhitePanel`, `MAT_Concrete`.

`MAT_SignPanel` appears on the plaque node only. The annex and E lean-to shed roofs now use `MAT_DarkBronze` (their roof
material was swapped in facades.py; the geometry is unchanged).

Street View this pass (reference only, nothing saved). Heights come from a rectilinear model calibrated on the coping
(29.5); the vfov in the URL is vertical.
- Forbes Ave "5032 Forbes Ave", Nov 2024: (40.444349, -79.941433), heading 2, vfov 40.
- Forbes / Devon, Nov 2024: (40.444330, -79.941321), heading 320.
- Forbes Ave "5031 Forbes Ave", Nov 2024: (40.444408, -79.941780), heading 30, vfov 35.
- Morewood Pl, Nov 2020: (40.444907, -79.941588), heading 200.
- Google 3D obliques from the S, SW, SE and N.

The Google place pin on the building still says "Delta Gamma", which is stale.

**Levels.** Window rows (sill, head):
- top **27.25-28.35**: measured 27.2-27.35 / 28.2-28.45 on both Forbes panos;
- middle **24.60-25.70**: measured 24.4-24.75 / 25.5-25.75;
- ground **21.90-23.00**: assumed, one floor-to-floor (2.7 m) lower.

Decks and court:
- W terrace deck **20.25**: plinth edge 20.2-20.25, rail top 21.1-21.15. The DSM rail tops are 21.0-21.1.
- E terrace deck **20.45**: rail top 21.5-21.55.
- E entrance court at the storefront **20.10**: DEM.

The ground floor is at about 20.3, so the terraces are at ground-floor level and stand 1-1.5 m above the Forbes lawn
(18.6-19.0).

| Elevation | Material | Openings |
|---|---|---|
| S face E part (u 333.6-342.25) | cream stucco, brick pier at the SE corner (0.35 m) | 3 white sliders per upper floor, 1.35 m wide, at u 334.55 / 337.45 / 340.35 (spacing 2.9 m, measured 333.8-335.1 / 336.6-338.1 / 339.5-340.9 after re-anchoring on the wing corner); AC units in the two E ones on both floors. Ground floor: one window at u 334.55 (assumed, trees), a dark 4-bay storefront u 335.9-340.3 (20.1-23.2, transom 22.6), a door onto the E deck at u 341.2 (assumed). Raised cream **"ΑΣΦ"** `SIGN_1` at u 337.1-339.7, z 23.4-24.3. Security light at the SE corner |
| S face W part (u 311.2-319.85) | cream stucco, brick pier at the SW corner | 3 sliders per upper floor at u 313.1 / 316.0 / 318.9 (2 seen, 1 behind the tree; mirrors the E part), AC units. Ground floor: a 4-bay storefront u 312.3-318.0 onto the W deck, the door at u 318.95 under a dark flat canopy (u 317.6-319.85, out 1.5 m, 22.65-22.95) with a lamp |
| Wing E face | N part cream stucco, S part brick | N part: 2 columns at v 94.3 / 97.2 (1.2 m), plus a ground window at v 97.2 (assumed). S part: the 3-storey stair glazing slot v 90.9-91.5, 22.45-28.6, and a white door at its foot at grade (v 90.65-91.75, ~19.05-21.15) |
| Wing W face | as the E face, mirrored | **Assumed mirror**: windows at v 94.3 / 97.2 and a slot on the S part. Not seen; the SW pano shows the face edge-on |
| Wing S end (Forbes) | red brick, raised parapet 29.85 | Blank. A small dark plaque `SIGN_2` (note only, not drawn) near the W corner at u 319.7-320.45, z 20.8-21.15 |
| E end (Devon Rd) | red brick | Blank, with a narrow glazed strip at the S end (v 99.35-99.85, 21.2-28.6; from the massing pass's Devon Rd pano note) |
| N side | red brick | 3 rows at u 316.6 / 319.8 + 321.2 (pair) / 324.4 W of the chimney and the mirror 329.2 / 332.4 + 333.8 / 337.0 E of it. A wider 3-pane ground window at u 321.2. AC units in 12 windows. Service door at u 330.7 (**assumed** position). Round exhaust vent (u 315.55, z 22.3) and downspout by the NW bay. One column of single windows on each end bay (u 313.0: top and middle only, the annex hides the ground row; u 340.6: 3 rows) |
| Chimney | red brick, dark cap | Skins on its 3 exposed faces |
| W end (Morewood Pl) | red brick | One column of 0.9 m windows at v 106.5, 3 rows (position ±1 m, oblique pano) |
| NW annex | brick, dark shed roof | White door on its W face (v 112.35-113.3) |

**Terraces.**
- **W terrace:** brick plinth and concrete deck at 20.25, u 306.5-319.85, v 91.9-98.95. It extends W past the house to
  the DSM rail tops at u 307. White pipe rails (1.05 m) run along its S and W edges. A landing at u 311.2-312.0 leads
  to an 8-riser stair that runs down E along the plinth's S face (v 90.6-91.85, u 312.0 -> 315.6) to the lawn path by
  the wing, at grade 18.81. The stair has an outer rail.
- **E terrace:** brick plinth and concrete deck at 20.45, u 340.5-346.8, v 88.8-98.95. In the Forbes panos the railing
  runs from u ~340.5 to past the E end wall. Rails run along its S edge and its W (court) edge, and 2 risers lead down
  W to the court at v 95.4-96.8.
- **E entrance canopy:** a dark flat slab, 22.0-22.3, on three posts. It covers u 333.7-339.4, v 92.85-95.0, plus a
  strip u 334.3-335.7, v 90.0-92.85 along the wing's E face. This is the lidar-only flat object 21.7-22.4 that the
  massing pass listed as a possible deck or canopy. Nothing is above 1.5 m at v 95-98.95, so the object is not a deck
  against the storefront. It is not visible in Street View (trees, the red shrub). Its outer edge was trimmed to
  u 339.4 after verify found one model-only cell at u 339.7.

**Lidar check after the pass** (`hero.mjs verify --accept-iou`, `hero/verify.json`; the waiver reason is updated for
this pass):

| Metric | Massing pass | This pass |
|---|---|---|
| roof median | 0.05 | 0.05 (unchanged) |
| roof p95 | 0.18 | 0.18 (unchanged) |
| `iou_lidar_tolerant` | 0.797 | **0.8156** |
| `cells_model_only_beyond_1m` | 0 | 0 |
| lidar-only cells | 165 | 151 |
| `iou_osm` | 0.90 | 0.861 (decks outside the outline) |
| model max z | 30.85 | 30.87 (fan hoods) |

The extra overlap comes from the decks and the E canopy.

`hero.mjs stats`: 4,712 tris, shadow 348 / 3k, collider 3,649 / 16k, ok.

Renders: `renders/facades/*.png`, WORKBENCH, eye 1.6 m over the DEM at each pano: `forbes5032`, `forbes5031`,
`se_devon`, `morewood_n`, plus `aerial_s` and `aerial_n`. They match the panos in the brick / stucco layout, window
rows and counts, slot, letters, storefronts, W canopy, both terraces, stair and railings, chimney, end bays, annex and
vent.

**Uncertainties / not modelled:**
- The E entrance canopy (lidar only).
- The wing's W face, mirrored from the E face.
- The N service door and the E-deck door positions.
- The E end glazed strip.
- Ground-floor windows behind trees.
- Exact N window columns (±0.4 m, oblique views).
- Floor levels.
- Downspouts other than the NW one, wall lamps, meters, dumpsters, the N stair by the annex, the Devon Rd wall and
  arborvitae, patio furniture, shrubs and lawn paths (landscape).
