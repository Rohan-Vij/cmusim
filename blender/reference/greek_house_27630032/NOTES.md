# Greek Quad house way/27630032 (Phi Delta Theta, 1057 Morewood Pl / 1063 Morewood Ave): massing notes

OSM way/27630032 (`building=yes`, no name, 16-vertex outline). Collection `GREEK_HOUSE_27630032`, massing in
`GREEK_HOUSE_27630032_MASSING` (`src/massing.py`, re-runnable:
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630032.blend --python blender/reference/greek_house_27630032/src/massing.py`).
The script rebuilds the collection, runs the lidar check and saves. `ref.json` and the `.blend` were made fresh with
`hero.mjs ref` / `hero.mjs blend` at the start of this pass.

Analysis scripts (all in `src/`, numpy on `ref.json` / `_pts.npy`, grid G below): `look.py` (max-z grid at any step and
window, writes `_pts.npy`), `edges.py` (per-0.1 m roof / wall-return histogram), `edge2.py` (outermost roof point per
0.5 m band + wall-return peaks), `band.py` (points inside a z band: finds the roof under tree canopy), `blobs.py`
(connected 0.25 m cells inside a z band: bays, units, chimney), `orient.py` (grid-angle check), `lidar_only.py`
(classifies the IoU check's lidar-only cells), `plot.py` (PNG of the max-z grid; needs
`uv run --with matplotlib --with numpy`; output in `renders/analysis/`).

## Identity (manifest name)

**"Phi Delta Theta House (Greek Quad)"**.
- Google Maps puts a **"Phi Delta Theta"** place pin on the W part of this roof (3D view, Dec 2026 survey).
- Street View labels: the pano on the N service drive in front of the dumpsters is **"1057 Morewood Pl"** (Nov 2020);
  the pano on Morewood Ave below the W end is **"1063 Morewood Ave"** (Apr 2023). Both 1057 and 1063 Morewood Ave are on
  CMU Housing's Greek Quad address list, so this may be a two-address (duplex) chapter house like its neighbours; which
  chapter holds the E block is not confirmed (only the one pin). No letters or crest were readable in the panos seen.
- CMU Fraternity & Sorority Life history: "Fall 2012: Phi Delta Theta is established"; the national fraternity
  installed the Pennsylvania Rho chapter at CMU in October 2013.
- Sources (published, for the manifest):
  - https://www.cmu.edu/fsl/about/history.html (Phi Delta Theta established fall 2012)
  - https://cmu.edu/housing/our-communities/greek-housing/greek-quad.html (Greek Quad addresses incl. 1057 / 1063)
  - https://phideltatheta.org/news-stories/phi-delta-theta-installs-pennsylvania-rho-carnegie-mellon-university/
- No architect / year found. Style: late-1960s / 1970s brutalist-leaning red-brick dormitory (tall brick piers and
  stacks, light concrete bands, deep-set dark-framed windows, flat roofs with shed-roofed clerestories), the same era as the
  other Quad houses.

## Site

The N edge of the Greek Quad, ~70 m N of Kappa Alpha Theta (way/27630033) and NNE of the Alumni House (way/27630034).
W end on **Morewood Ave** (the building sits up a lawn bank above the street; grade 13.5-14.8 at the W end); S side on the
**Quad lawn** under very big trees (grade 15.5-16.1 at the SW wing and the S courtyard, rising to 17.2-18.3 along the E
block); N side on the **Morewood Pl service drive** (dumpsters, a green transformer box, a lamp post, a big tree; grade
15.5-15.7 N of the W block, 17.0 N of the NW annex, 18.1 N of the E block); E end on Morewood Pl's E arm (cobbled walk, stone
retaining wall opposite; grade 18.1-18.3). So the house steps up ~3 m from W to E: the W block and E block floors are about
half a storey apart.

## Google survey (one render-lock burst, viewed only, nothing saved)

Top-down satellite, two 3D obliques (from S, heading 0, and from N, heading 180) and Street View: Morewood Pl N drive
(40.44601, -79.94177, Nov 2020, headings 135 and 200), Morewood Ave at the W end (40.44587, -79.94235, Apr 2023, heading 80;
the W end is partly privacy-blurred in that pano) and Morewood Pl E (40.44580, -79.94129, Nov 2020, heading 340).

- **Materials:** red-brown face brick everywhere; light grey / buff concrete bands (a band at about the second-floor line on
  the N side) and lintels; dark (black / bronze) window frames; white / light-grey flat roofs with light metal coping on
  the parapets and on the bay tops.
- **N side (service drive):** an articulated brick wall: a **tall brick stack** (the chimney) standing proud of the wall,
  stair towers / piers rising above the roof line with tall narrow vertical windows, a two-storey annex with a door and a
  big square 4-pane window (with a window AC unit), louvred vents, dumpsters on a concrete pad.
- **E end:** brick with tall narrow piers and the concrete band, AC condenser at the base.
- **W end (Morewood Ave):** brick, with a two-storey-high W face of the W shed and a lower one-storey annex in front;
  a concrete band / canopy over a glazed opening at the base (seen through the blur).
- **Roof (obliques):** E block: one big flat roof with small projecting bays whose light-capped tops stand above the
  parapet on the S and N faces, a rooftop unit near its middle. W block: lower flat roof with two shed-roofed volumes
  (one along the W end, one along the S face next to the E block) and small boxes / curbs.

## Frame

Grid G: TH = **-24.0 deg** (clockwise from east).
- u = x cos + y sin runs ALONG the house (larger u = ESE).
- v = -x sin + y cos runs ACROSS it (larger v = NNE, the service drive; smaller v = the Quad lawn).
- Inverse: x = u cos - v sin, y = u sin + v cos.
`orient.py`: the E block's long S edge is straightest at -24.0 (the OSM edges scatter -23.1 to -27.3). The OSM outline
is rough (it reaches v 192.9 under the trees and misses the bays and annexes); the model follows the lidar.

## Massing (Z = NAVD88 - 272; base z 13.65 = lowest DEM within 1.5 m minus 1)

| Object | Plan (G) | Top Z | Evidence |
|---|---|---|---|
| `M_Block_W` (concave prism) | SW wing u 229.10-240.65, S wall v 193.80 (u < 235.9) / 195.70 (u > 235.9); middle and N part v 203.20-215.00, u 228.60 (v 203-211.2) / 230.00 (v 211.2-215) to 250.40 | **24.60** membrane | thousands of points 24.55-24.65; under the Quad trees `band.py` (24.3-25.0) shows the wing's roof to v 193.7-194.0; wall returns W 229.1-229.2, N 215.1-215.2, wing E 240.1-240.5; no roof points S of v 203.2 for u > 240.65 (open courtyard under the trees) |
| `M_Block_E` (concave prism) | W u 250.40 (v 207.2-214.6) / 252.60 (v 214.6-219.4); S v 207.20 (u < 268) / 210.00 (u 268-275.1); E u 275.10 (v < 215.3) / 276.70; N v 221.90 (u 266-276.7) / 223.10 (u 259.6-266) / 219.40 (u 252.6-259.6) | **27.25** membrane | `edge2.py` roof-edge medians 250.40, 252.71, 207.07, 209.99, 275.08, 276.9, 221.94, 223.07, 219.1; wall-return peaks agree within 0.3 m |
| `M_Parapet_E_01..14` | 0.30 m inside every E-block wall | **27.48** | edge cells 27.4-27.5 all round |
| `M_Shed_W` | u 228.60-234.50, v 203.00-211.20 | slope **27.30 (W) → 25.55 (E)** | 0.5 m rows 27.3, 27.1, 26.9 ... 25.5 at constant v; high W face on Morewood Ave |
| `M_Shed_S` | u 242.60-250.40, v 203.20-209.80 | slope **27.45 (S) → 25.50 (N)** | 1 m rows 27.4, 27.3, 27.0, 26.6, 26.2, 25.9, 25.5; high face to the Quad |
| `M_Bay_S1 / S2` | u 254.60-258.40 / 261.80-265.60, v 206.00-207.40 | **28.13** | blobs 27.75-29: med 28.12-28.15, std ≤ 0.11 |
| `M_Bay_S3` | u 269.20-273.10, v 208.75-210.20 | 28.13 | med 28.14 |
| `M_Bay_N1` | u 254.60-258.50, v 219.20-220.50 | 28.13 | med 28.12; N wall returns 219.9-220.2 are this bay |
| `M_Bay_N2` | u 269.00-273.10, v 221.70-223.00 | 28.13 | med 28.13 |
| `M_RTU` | u 260.50-261.50, v 213.50-217.25 | 28.45 | 28.35-28.53, std 0.05 (long narrow unit or hatch row) |
| `M_Chimney` | u 250.50-252.70, v 217.00-219.75 (against the E block's W wall, N of the W block) | **29.15** | 30 points 29.0-29.2, std 0.05; the tall brick stack in the N panos |
| `M_Curb_E` | u 239.40-240.65, v 195.70-205.25 | 25.45 | raised strip along the wing's E edge, 25.38-25.51 |
| `M_Curb_W` | u 229.10-230.70, v 199.25-201.50 | 25.45 | 25.28-25.49 |
| `M_Curb_N` | u 245.00-248.80, v 213.75-215.00 | 25.47 | 25.37-25.49 |
| `M_Vent_1` | u 236.0-237.0, v 204.5-205.5 | 25.75 | 25.71-25.77 |
| `M_Annex_NW` + `M_AnnexPar_W/_N` | u 252.60-259.60, v 219.40-223.50 | 21.85, parapet **22.65** on its W and N edges | roof p10/med 21.4/21.85; 22.6-22.7 cells along u 252.6 and v 223.3-223.5 |
| `M_Annex_NWx` | u 252.40-257.60, v 223.50-226.90 | slope 22.20 (S) → 21.20 (N) | rows 22.2, 21.9, 21.7, 21.6, 21.4, 21.2 |
| `M_Annex_W1` + `M_AnnexPar_W1` | u 226.00-228.60, v 203.00-211.20 | 19.25, W rim 20.0 | 19.1-19.3 with 20.0 cells at u 226.0-226.5 |
| `M_Annex_W2` | u 226.00-230.00, v 211.20-218.00 | slope 18.40 (W) → 19.30 (E) | 18.4, 18.6, 18.7, 18.8, 18.9, 19.0, 19.1, 19.3 per 0.5 m |

36 objects, 508 triangles. Materials: `MAT_BrickRed` (walls, bays, chimney, parapets: shared name), `MAT_RoofMembrane`
(flat roofs), `MAT_MetalPanel` (coping / bay caps, shed tops, RTU, curbs, vents). The sheds' sloped tops are probably
standing-seam metal or membrane; check in the facade pass (obliques show them light grey like the flat roofs).

**Floor levels (estimate):** W block ground floor ~15.5 (S lawn grade 15.5-16.1), roof 24.6 → three storeys at ~3.0 m.
E block ground floor ~18.2 (E / N grade 18.1-18.3), roof 27.25 → three storeys at ~3.0 m, so the E block's floors sit
~2.7 m above the W block's (a split-level junction at u 250.4). W annex: one tall storey (grade 13.5-14.8, roof 19.2).
NW annex: one tall storey or two low ones over the service yard (grade 17.0, roof 21.85).

Key world points (x, y):

| Point | x, y |
|---|---|
| W block SW / NW corners | 288.12, 83.86 / 297.56, 102.86 |
| W shed SW corner (Morewood Ave face) | 291.40, 92.47 |
| E block SW / SE / NE / NW (u 252.6, v 219.4) | 313.03, 87.44 / 336.73, 79.95 / 343.03, 90.17 / 320.00, 97.69 |
| E block N step (u 259.6, v 223.1) | 327.90, 98.22 |
| Chimney centre | 318.68, 97.18 |
| Rooftop unit | 326.05, 90.62 |
| House centre | 316.13, 88.03 |

## Lidar check (`hero.mjs verify`, report `hero/verify.json`)

- `roof_residual_median_abs` **0.01** (target 0.15), `roof_residual_p95_abs` **0.12** (target 1.0), bias 0.00,
  `cells_model_only_beyond_1m` **0**, 255 cells compared. Worst cells: +1.1 m at (300, 93) / (299, 94) (u ~236, v ~207: an
  unmodelled small vent next to the W shed's low eave), +0.7 m at (300, 86) (u 239.0, v 200.6: the edge of `M_Curb_E`), +0.7 m at (329, 95) (RTU edge), parapet-rim cells +0.1-0.25.
- `iou_lidar_tolerant` **0.70**, waived with `--accept-iou` (gate ok, target 0.97 missed). `lidar_only.py`: 415 lidar-only
  cells, 291 with tree-like spread (std > 0.6 m), the rest are canopy tops 14-22 m above grade (zmax 29-37) S of the house
  over the Quad lawn and the S courtyard, along Morewood Ave, N of the W block, and over the E end. Checked the two
  candidates for missing structure: (a) a 29.0-29.4 patch over the E end (u 276-281, v 215-223): 152 more points above
  29.4 and mixed returns from 19 to 31 → a tree crown, not a tower; (b) 22-26 m returns N of the E block (u 259-268,
  v 223-229) and S of its E part (u 268-275, v 204-207): irregular, 6-8 m above grade → trees / shrubs (the big tree in the
  N drive pano). `iou_osm` 0.73 (the OSM outline is coarse).

## Not modelled (facade pass / landscape)

- Windows (dark frames, many with window AC units), the concrete bands and lintels, doors, the stair towers' tall narrow
  glazing, louvred vents, coping detail, downspouts; entrance canopies (20.4-21.0 returns at u 268-270 / 273-275,
  v 208-209.5 next to bay S3 may be an entrance canopy or shrubs: check).
- Signs: none read in the panos seen; check for Greek letters (ΦΔΘ) on the W end or the Quad side before adding `SIGN_*`.
- Site: dumpster pad, transformer box, lamp posts, the lawn bank and steps down to Morewood Ave, the trees (landscape).

## Uncertainties

- The S (Quad) face is hidden by tree canopy in every view; the SW wing's S wall (v 193.8 / 195.7) and the S courtyard
  come from roof points under the canopy and the absence of roof returns.
- Whether the shed tops are metal or membrane, and whether the sheds are clerestories (glazed high faces) or plain brick.
- The NW annex N extension (u 252.4-257.6, v 223.5-226.9) is a falling roof plane in the lidar; it could be a canopy over the
  dumpster yard rather than an enclosed room.
- The W annex's exact use (lounge / porch) and whether its W face is glazed (the W pano is blurred).
- The second chapter (if any) in the E block; only one Google pin.

## Integration note (from the lane brief)

After integration run `uv run --project pipeline python pipeline/tree_hero_clash.py --hero greek_house_27630032 --fix`,
then `uv run python build_landscape.py` in `pipeline/`, re-check, and commit the tree fix. Expect clashes with the big
Quad-lawn trees over the SW wing (crowns 30-37 m reach over the 24.6 roof), the trees in the S courtyard (u 241-252,
v 195-203) and over the E end (u 276-281, v 213-223), and the tree on the N service drive.

## Facades (`src/facades.py`)

Re-runnable: `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630032.blend --python blender/reference/greek_house_27630032/src/facades.py`
(re-execs `massing.py` without saving, rebuilds every other child collection, box UVs, lidar check, save).
Evidence for each elevation is in the script header (Street View Morewood Ave 2017 / 2023, Morewood Pl N drive and
E arm 2020). Check renders: `src/views.py` prints the cameras (eye 1.6 m above the DEM at the pano spots + 3 aerials),
`src/render_many.py` renders a list in one Blender session; output in `renders/facades/`.

- Every wall is a brick skin 0.12 m proud of its massing wall with recessed openings (reveals back to a glass plane at
  0.03 m), so the massing stays the shadow source and the lidar fit is unchanged (verify identical to the massing pass).
- Levels: W block rows (sill, head) 16.2/17.9, 19.1/20.8, 22.0/23.7; E block 2.7 m higher (split level) 18.9/20.6,
  21.9/23.6, 24.9/26.6.
- Collections: `GREEK_HOUSE_27630032_FACADE_{N,S,E,W}` (skins, doors, steps, concrete bands, the N stair tower),
  `_TRIM_DETAIL` (window frames and transoms, sills, window AC units, wall lights, grilles, copings: all `cm_collide = 0`),
  `_ROOFS` (`F_Roof_detail`: standing seams on the shed tops (light) and on the NW extension (dark), RTU louvre band,
  hatches, chimney cap, the green transformer box, the NE condenser and meter box).
- Materials (shared names): `MAT_BrickRed`, `MAT_Concrete` (buff bands / lintels / steps), `MAT_GlassDark`,
  `MAT_MetalDark` (frames, doors, fascias, dark seam roof), `MAT_MetalPanel` (coping, light seam roofs, RTU),
  `MAT_WhiteMetal` (window AC units, condenser), `MAT_RoofMembrane`. 7 materials.
- Elevations: W end (Morewood Ave): the W shed's glazed clerestory under a deep dark fascia, two F3 windows and the buff
  band; the wing's stair slot, a window column and the wide ground-floor window under a concrete lintel band; the one-storey
  W annex with two windows and a band. N (service drive): W block N face with the projecting stair tower (3-light window
  over F2-F3 with an AC unit, coping = the 25.47 lidar curb), the buff band E of it, a single and a double service door
  with a round exhaust grille W of the double door (added on resume, N-drive pano), windows above; the chimney stack; the
  dark slot in the light well; E block N entrance (single + double door, round grille, wall lights) and bay N2 with two
  full-height slots. E end: blank brick (Street View). S (Quad): typology repeated from the N side (assumed, under canopy):
  windows per pier, slots in the bays, a glazed lounge front in the S courtyard.
- No lettering or crest was found in any pano, so there is no `SIGN_*` and no modelled lettering.
- Result: 5,963 triangles, 180 objects, 7 materials; SHADOW 506 tris, COLLIDER 4,736 tris (`hero.mjs stats` ok).
  Verify unchanged: roof median 0.01 m, p95 0.12 m, 0 model-only cells, IoU (tolerant) 0.718 waived (trees, see above).
- Workbench check renders show thin light streaks across the W block roof: Workbench shadow-volume artefacts of open
  skin meshes (ray casts along them hit the membrane / shed top), not geometry.

## Export / integration status (resume run, 2026-12-03)

- Exported and packed: `public/models/greek_house_27630032.glb` 213.5 kB, 7 meshes / 7 primitives, 5,963 tris,
  COLLIDER 4,736, SHADOW 506, `hero/pack.json` ok. Manifest `data/heroes/greek_house_27630032.json` ("Phi Delta Theta
  House", no hideProcedural: no other OSM building within 40 m of the house).
- Not done in this lane (the lane may not touch shared files or commit): `build_buildings.py`, the app check, the tree fix
  and the commit. `tree_hero_clash.py --hero greek_house_27630032` (report only, `hero/tree_clash.json`): 8 unresolved,
  all in `data/tree_overrides.json` (no landscape area): trunk-inside t2331 (318, 97; the chimney / light-well, h 13.4,
  r 1.2: a lidar return off the chimney stack, remove) and t2332 (324, 98; inside the NW annex, remove); crown-deep t688
  (286, 82), t2303 (303, 80), t2342 (303, 105), t717 (291, 106); crown-graze t2319 (349, 86), t2348 (331, 107).
  `--fix` then `build_landscape.py` handles them.

## Fixes after review + re-export (export lane, 2026-12-03)

Review fixes 1-6 applied (see REVIEW.md "Fixes after review"): W street entrance (glazed door + lintel on `Wing_W`),
`M_Vent_1` enlarged to the measured rooftop unit (u 236.0-237.1, v 204.5-208.2, top 25.86), the W2 annex window removed
(wall light instead), Quad entrance E of bay S3 (glazed door + flat canopy) and a courtyard storefront door (both
INFERRED from sparse lidar returns under the canopy, not seen), the W shed fascia 0.28 m proud, a concrete fascia rim on
the W1 annex S end (kept to the lidar rim, v 203.0-203.35, top 20.05), a vent on the E block N parapet.
Re-verified (median 0.01, p95 0.12, 0 model-only, IoU 0.7195 waived), stats ok (6,061 tris, COLLIDER 4,812, SHADOW 506),
exported and packed (216.7 kB, 7 primitives, pack.json ok), manifest metrics refreshed. Integration, the tree fix
(`tree_hero_clash.py --hero greek_house_27630032 --fix` still reports the same 8 clashes, all in
`data/tree_overrides.json`) and the commit are left to the integrate step (lanes may not edit shared files or commit).
