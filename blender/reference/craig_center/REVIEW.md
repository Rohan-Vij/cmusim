# Craig Center (Berry Fresh II) (`craig_center`, OSM way/543159680): independent fidelity review

Reviewer pass 3, 2026-12-03. I did not build this model and I changed nothing in it. The .blend was never saved: every
check ran from throwaway scripts outside the repo (Blender `-b`, no `save_mainfile`, `os._exit`). All renders and the
Chrome session held a `render-lock.mjs` slot (`craig_center_review`), released after each burst.
Plan numbers are in grid G from NOTES.md (TH = 5.05°, u east / away from Craig St, v north / toward Winthrop St):
`x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`. Model: `CRAIG_CENTER` in `blender/craig_center.blend`
(54 mesh objects, 7,554 tris, 20 materials), built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run by me into a scratch folder (without the waiver, so the gate shows).
  Same numbers as the facade pass.
- My own dump of verify's disagreement cells and my own classification of the 424 lidar-only cells against the raw
  points (`_pts.npy`), the DEM and the OSM neighbour rings (independent rule: inside / within 1 m of a neighbour ring,
  or p90−p10 > 1 m in the cell, or no raw returns). Plus 1 m z-grids of the raw points over the rear yard, the Craig St
  strip and the courtyard, and a point list of the courtyard at z 7–9.3.
- A world-space audit of all 54 objects: G bounds, materials, `cm_collide`, `text`, zero-area / smooth faces (none),
  culling, lowest vertices against the bilinear DEM, the DEM across the courtyard, and every `SIGN_` panel
  (tris, largest face, normal). A coplanar scan (BVH, plane ≤ 3 mm, n·n′ > 0.999) over all non-massing meshes.
- WORKBENCH renders: top-down, 8 obliques (headings 0–315°, 75 m out, 50 m up), the three Street View positions
  re-created exactly (courtyard pano h115 fov40, rows pano h60 fov90, Winthrop pano h200 fov90), the owner-photo
  position (3 m in front of the storefront, looking up), and street views of the stucco block, the IDC corner and the
  storefront.
- Google imagery, viewed only and never saved:
  - Street View Sep 2026, pano `bhSFsR0N…` (courtyard, IDC, stucco block; zoomed on the back wall and sign).
  - Street View Sep 2026, pano `wNM8eibn…` (S row; zoomed on bays, entrance, mansard).
  - Street View Nov 2024 on Winthrop St (40.4458626, −79.9485553, h200).
  - The owner photo on the Berry Fresh II place page (Feb 2026), full size.
  - Google satellite top-down. Google 3D obliques would not resolve to the site from URLs in this session, so the
    massing obliques are judged against the three panos, the top-down and the lidar instead.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median 0.10 m, p95 0.45, bias −0.08, 0 model-only cells, model max 19.10 vs DSM 19.14. The IoU gate is missed (`iou_lidar_tolerant` 0.7268) and I checked the explanation myself (see Lidar metrics): with my own rule, removing neighbour (≤ 1 m of an OSM ring, 231 cells) and tree / smear cells (160) gives **0.9716**, matching the builder's 0.973. No lidar-only cell lies inside the OSM footprint and the model overlaps no neighbour OSM ring. The storefront sits at u −256.4 = world x ≈ −264.0, y ≈ 74.5, on the E edge of the OSM notch (−264.6). The S wall at v 60.7 (not OSM 62.41) is confirmed: roof returns at 15.5–16.6 start at v 60.96–61.4 for u −258 … −252. |
| Massing | 4 | All three panos and the top-down agree: the S row (two brick storeys on a raised base, slate mansard) with its rear ell, the taller N row behind the one-storey stucco block that projects 4 m toward Craig St, the open courtyard, the IDC with its mansard, the peach Winthrop block and the low back strip. The rear-ell roofs are pitched but modelled flat (worst cells 0.5–0.9 m, accepted in NOTES). |
| Berry Fresh II storefront (priority) | 4 | Matches the owner photo in layout and materials: storefront recessed (0.27 m) in the stucco surround; tan brick pier with a white downspout on the N (left) side; stucco return on the S (right) with the utility box; black aluminium N sidelight / door / S sidelight under a full-width transom; "301 / 305" on the N sidelight at 1.2–1.6 m (photo ≈ 1.25–1.5 m); maroon "frozen yogurt" band, then BERRY [strawberry] FRESH, then the coping, with vertical spacing that matches the photo (transom→band ≈ band height ≈ 0.3 m; letters→coping ≈ 0.32 m). The basket-weave parapet and blue-grey framed window N of it match Street View. Off: the transom / header (defect 1), the sidelight widths (defect 1), the paving and threshold in front of the door (defect 2), and the sign styles still to be registered (defect 3). |
| S row (313 S Craig) | 4 | Rows pano: N canted bay, plaque + directory on the pier, the tall glazed entrance slot over the stoop with pipe rails, two canted bays S of it each under a pointed gable dormer, then the flat S portion with large paired windows; blue-grey bracketed cornice, sandstone base, light sills / lintels, small shed dormers and chimneys. Bay and dormer positions read the same in the matched render. |
| Stucco block (EatUnique) | 3 | NW corner entry recess with the slim dark column, picture windows, dark awning with the valance sign and the blank N face to the courtyard all match. The front was mostly hidden by a street tree in every view, so the window / door split is unverified. The corner head over the entry has no coping (defect 6). |
| IDC + Winthrop block | 4 | IDC: blue-grey shopfront with pilasters, two display windows, the door, three green "IRISH design center" fascias, the green blade sign at the S corner, slate mansard with dormers; N face in tan panels with pilaster strips, two dormers and a downspout (Winthrop pano). Winthrop block: 3 tall ground windows (1 W, 2 E) with segmental hoods, 4 upper sashes, cornice, the E return with the white door, and the low back building with black glazed doors, all as in the Nov 2024 pano. |
| Courtyard (pergola, planters, signs) | 3 | Sign cluster (FROZEN YOGURT, WELCOME STUDENTS, CRAIG CENTER post sign, arrow note) on two dark posts in the S rose planter, rose planters on both sides, pergola: all present and placed as in the courtyard pano. The paving is flat at 5.73 on a sloping courtyard and is buried or floating (defect 2). The pergola's cross structure is lower and shallower than the lidar (defect 4). |
| Roofs | 4 | Mansards, copings, rooftop unit grille, condensers and vent stacks are fine. Rear-ell pitches simplified (above). The rooftop patio umbrellas seen over the basket-weave parapet are left out on purpose (absent in the 2024 lidar). |
| Ground contact | 3 | Every massing box reaches ≥ 1.3 m below the DEM; facade skins reach 0.45–0.97 m below; detail sits on grade (−0.04 … +0.13). The exceptions are the courtyard paving and the Berry Fresh door threshold (defect 2). |
| Model quality (web) | 5 | 7,554 / 60k tris, 20 materials (pack regroups to ≤ 8 meshes), `MAT_GlassDark` the only glass (double-sided), every opaque material culled, no zero-area or smooth faces. SHADOW 268 / 3,000, COLLIDER 4,260 / 16,000, stats `ok`. The coplanar scan finds only same-material contacts and three hidden ones: two down-facing lintel soffits (`F_RowS_Walls` G (−261.4, 61.7) z 9.55, `F_RowN_Walls` G (−261.0, 88.1) z 13.35) and the pergola beam end inside the brick pier (G (−256.4, 98.75)). **Lettering rule: compliant.** All 15 `SIGN_` nodes are 12-tri box panels with `text` and `cm_collide = 0`; the three illegible ones are `(...)` notes. No letters are modelled anywhere; the only sign geometry is the faceted strawberry (`D_Courtyard_Detail`, `MAT_SignRed`), which is a graphic, not lettering. Each panel's front resolves to the street side under the runtime's "away from the bbox centre" rule (checked by dot product, all W 265 except the blade note). |

## Lidar metrics

`hero.py verify craig_center` (re-run 2026-12-03 into scratch, without the waiver):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.10 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.45 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.08 m | |
| iou_lidar (raw) | 0.6379 | |
| iou_lidar_tolerant | 0.7268 | gate 0.95 ✘, target 0.97 ✘ (neighbours + trees, below) |
| iou_osm | 0.8497 | |
| cells lidar-only > 1 m | 424 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 19.10 / 19.14 | |

Independent check of the IoU explanation (424 lidar-only cells, union 1,552):
- 193 cells lie inside a neighbour OSM ring (CMU's 311 S Craig way/44156182 and way/543159678), 231 within 1 m of one.
- Rear yard E of the rear ell (u −245 … −241, v 56 … 72): points run through z 8–17 in every 4 m band (e.g. v 64–68:
  13 / 18 / 24 / 29 / 77 / 86 points at 11–16 m) and almost every cell has p90−p10 > 1 m. That is a tree crown, not a
  roof. The rear ell itself has a clean 13.3–13.4 plateau with the same crown spilling over it at v 60–64.
- Craig St strip (u −271 … −266): rough cells at z 9–13 along v 63–97 (street trees) and isolated crowns at 17–20;
  low flat cells at z 7.7–9.1 (2–3 m above the walk) at v 73–76 and 88–90 are cafe umbrellas / awnings.
- Removing neighbour (≤ 1 m) + rough + no-return cells: **0.9716**. Of the 33 cells left, 7 are the courtyard group
  (pergola beam and the plant in front of the storefront, below), the rest are smooth crown tops (z 18–19.5), low
  sidewalk objects, and a flat 10.55 roof at G (−238 … −234, v ≈ 98) that belongs to an unmapped low structure between
  way/44156182 and way/543159678 (outside this outline; not this hero's job).
- Conclusion: the waiver text in NOTES.md is accurate. The export must pass `--accept-iou` with it.

Courtyard raw points (z 7–9.3, 153 returns):
- Main beam: z 8.36–8.79 along v 98.0–98.9 from u −264.7 to −260 (model: v 98.62–98.82, top 8.55; fine).
- A rough cluster at u −259.5 … −257.0, v 97.2 … 99.8, z 7.7–8.6 directly in front of the storefront: the leafy plant
  standing in front of the door in the courtyard pano. Vegetation; landscaping, not a model defect.
- A flat layer at z 8.56–8.90 over u −258.7 … −256.0, v 100.0 … 102.7: a pergola canopy over the back-wall window,
  ≈ 2.5 m deep (defect 4).

## Prioritized defects

### HIGH

None. The lettering rule is met everywhere.

### MEDIUM

**1. Berry Fresh storefront: the transom and header are wrong, and the sidelights are uneven.**
- **Where:** `C_Courtyard` (storefront glass) and `D_Courtyard_Detail` (frame, bars). In `facades.py` they are built by
  `glass(...)`, `frame_ring(...)` and `bars(det, FB, (s_l, s_r, Z_PAV, 8.75), w_sf + 0.012, DARK, vert=(s_d0, s_d1),
  horiz=(8.12, 8.21, Z_PAV + 0.12))`, with `s_d0, s_d1 = FB.sv(97.85), FB.sv(96.95)`. The bay is
  u −256.4 − 0.27, v 96.42 … 98.55, z 5.73 … 8.75.
- **Evidence:** the owner photo (Feb 2026), full size.
  - The door and both sidelights stop at a common head about 2.1 m above the floor. Above it is a solid light-grey
    header panel (≈ 0.2–0.25 m), then one transom pane across the full width (≈ 0.55 m) with no vertical mullions.
  - The model runs the door mullions up through the transom, so the transom reads as three panes. Its door head sits
    at 8.12, which is 2.39 m above the 5.73 sill, and there is no header panel, only two dark bars (8.12 and 8.21).
  - The photo's sidelights are equal: N ≈ 0.62, door ≈ 0.86, S ≈ 0.62 m. The model has N 0.70, door 0.90, S 0.53.
- **Fix:**
  - Door split: `s_d0, s_d1 = FB.sv(97.92), FB.sv(97.06)` (door 0.86 m, sidelights 0.63 / 0.64). Move the pull handle with
    `s_d0`. `SIGN_7` stays centred on the N sidelight (v 98.05–98.42 still fits).
  - Stop the two vertical bars at the head. Use `bars(..., (s_l, s_r, Z_PAV, Z_H), vert=(s_d0, s_d1), horiz=(Z_PAV + 0.12,))`
    with `Z_H = sill + 2.10`.
  - Add a solid header panel from `Z_H` to `Z_H + 0.24` (`fbox(det, FB, s_l, s_r, w_sf + 0.005, w_sf + 0.05, ...)`,
    `MAT_MetalPanel`), then one dark bar 0.06 m above it.
  - Make the transom one glass pane from there to 8.67 under the existing 0.08 frame. That is about +12 tris.

**2. Courtyard paving and the Berry Fresh threshold do not follow the grade.**
- **Where:**
  - `C_Courtyard` pavers, built as `gbox(wall, -265.3, -256.4, 98.3, 102.45, Z_PAV - 0.25, Z_PAV, BRICK, sides="T")`
    and the strip `-265.3 … -263.5, 96.3 … 98.3`, with `Z_PAV = gz_uv(-260, 100) + 0.03` = 5.73.
  - The storefront bottom `OPEN[2] = Z_PAV`.
- **Evidence:** the DEM across the courtyard falls about 0.25 m from the sidewalk to the back wall.
  - v 100.5: 5.83 (u −265.2), 5.80 (−263), 5.72 (−261), 5.65 (−259), 5.62 (−256.6).
  - v 97.4 in front of the door: 5.70 (−258), 5.60 (−257), 5.58 (−256.6).
  - The flat 5.73 slab is therefore buried 0.07–0.13 m under the terrain over the W ~4.5 m. In the top-down and
    courtyard renders only a ragged triangle of brick shows through.
  - At the E end the slab floats 0.10–0.13 m above grade, and its S edge (v 98.3, u −258.6 … −256.4) has no side face.
  - There is no paving at all in the 2.2 × 1.9 m patch in front of the door (u −258.6 … −256.4, v 96.42 … 98.3). The
    door sill stands 0.13–0.15 m above the terrain there, on a stucco curb.
  - The owner photo shows brick pavers running right up to a flush threshold.
- **Fix:**
  - Build the paving as quads whose corners sit at `gz_uv(u, v) + 0.03`, in strips of about 1 m along u, so it slopes
    from about 5.86 at the mouth to 5.61 at the back wall. Give it a 0.25 m skirt on its open edges.
  - Add the patch u −258.6 … −256.4, v 96.42 … 98.3 in front of the door.
  - Set the storefront sill (`OPEN[2]`, `glass` / `frame_ring` / `bars` bottoms) to the paving at the door, ≈ 5.62,
    and add a 0.03 m dark aluminium threshold.
  - The planters and sign posts already reach below grade.

**3. The storefront's sign looks depend on `data/signs.json`, which still has no `craig_center` entry.**
- **Where:** `SIGN_4` "BERRY" and `SIGN_5` "FRESH" are `MAT_Stucco` panels (u −256.45 … −256.40, z 9.40–9.76).
  `SIGN_6` "frozen yogurt" is `MAT_SignMaroon`. `SIGN_7` "301\n305" is on the glass. In `data/signs.json`, key
  `heroes.craig_center`.
- **Evidence:**
  - With no entry, the runtime draws the hero default style, which is light lettering.
  - On cream stucco that loses the red BERRY / FRESH letters with the white outline, the photo's most recognisable
    feature.
  - The facade pass could not write the shared file, so this has to happen at integrate.
- **Fix:** at integrate, add the NOTES "Signs" table as `data/signs.json` entries.
  - BERRY / FRESH: `font: block`, `colour: #d2232a`, `background: none`, `border: #ffffff`, `effect: raised`.
  - frozen yogurt: serif, `#ffffff` on `#6d1f45`.
  - 301 / 305: sans-bold, `#ffffff`, `background: none`.
  - IRISH design center (×3): serif, `#ffffff` on `#0f7a43`.
  - SIGN_1 (`roman`, carved), SIGN_2, SIGN_3, SIGN_8–10: as in the NOTES table.
  - Then check the storefront from the `berry-fresh-storefront` viewpoint with `scripts/shot.mjs`.

### LOW

**4. The pergola canopy over the back-wall window is 0.3 m low and about 1.2 m too shallow.**
- **Where:** `D_Courtyard_Detail` cross beam at u −257.72 … −257.52, v 98.62 … 102.6, and the purlins at v 100.2,
  101.4 and 102.5 from u −257.52 to the wall. All of it is at z 8.25–8.55 (`PZ = 8.55`).
- **Evidence:** a flat raw-point layer at z 8.56–8.90 (p50 ≈ 8.75) over u −258.7 … −256.0, v 100.0 … 102.7.
- **Fix:** move the cross beam to u −258.75 … −258.55 with its top at 8.80. Run the purlins from it to the wall with
  their tops at 8.85. Leave the main beam as is: the owner photo shows no beam in front of the transom, so it must stay
  N of v 98.55.

**5. The gooseneck lamp over the Berry Fresh sign is missing.**
- **Where:** above `SIGN_4` / `SIGN_5`, at about u −256.4, v 97.45, coping 10.13.
- **Evidence:** the owner photo shows one dark gooseneck lamp at the top centre, over the strawberry. Street View shows
  it too, over the sign.
- **Fix:** add a dark arm and shade (`MAT_MullionDark`, `D_Courtyard_Detail`, `cm_collide = 0`). The arm runs from the
  parapet face at z 10.0, curves 0.35 m out to u −256.75, and ends in a 0.2 m shade at z 9.95. About 30 tris.

**6. The stucco block's corner head over the NW entry has no coping, so the corner reads 0.4 m lower than the front.**
- **Where:** `F_Stucco_Trim`. The front coping loop covers FW only from v 84.4 to 94.4 (`ST[2]`), and FN_ only from
  u −256.4 to −263.7. The corner over the recess (`M_StuccoEntryHead`, u −265.3 … −263.7, v 94.4 … 96.3) stops at 10.25.
- **Evidence:**
  - The lidar is 10.3–10.4 over the corner.
  - The courtyard pano shows a continuous parapet line around the corner.
  - In `sv_stucco` / `sv_idc` the corner is a visible step down.
- **Fix:** run the FW coping to `FW.sv(96.3)` and the FN_ coping to u −265.3, so the parapet (to 10.60) and the cap
  (10.66) wrap the corner.

**7. The utility box on the stucco return is too high and too small.**
- **Where:** `D_Stucco_Detail`, `fbox(det, FN_, 0.25, 0.47, OFF, OFF + 0.08, 6.95, 7.45, METAL)` on the stucco N face
  next to the storefront.
- **Evidence:** the owner photo shows a tall grey box low on the return. Its bottom is about 0.3 m above the floor and
  it is about 0.25 × 0.7 m, with a conduit running up from it.
- **Fix:** change it to z ≈ 6.05 … 6.75 and make it 0.10 m deep. This is optional, because the exact height is read
  from a perspective photo.

### Not defects / accepted

- The IoU gate miss is neighbours plus vegetation. I verified it independently (0.9716 after masking). Use the
  `--accept-iou` text in NOTES.md at export.
- The rear-ell roofs are flat boxes at the measured levels over pitched roofs. They are within the roof gate, so this
  is accepted.
- These are left out, and that is acceptable:
  - Shop-window vinyl: the door roundel, the hours, the OPEN neon, "Oakland Fashion Optical", the IDC "design center"
    window lettering.
  - The rooftop patio umbrellas: seasonal, and absent in the lidar.
  - The plant in front of the storefront and the Craig St street trees: landscaping and trees.
- `SIGN_11` and `SIGN_15` are `(...)` notes, which is correct for illegible wording.
- The BERRY / FRESH panels are 5 cm stucco plaques with the strawberry modelled between them. That is the intended
  pattern: the runtime draws the letters and the strawberry is a graphic, not lettering.
- `hideProcedural`: no model cell falls inside any neighbour OSM ring. way/543159678 and 543159679 and CMU 311 S Craig
  stay procedural.
- For the integrate step: the Craig St street trees stand 1–5 m off the stucco and IDC fronts (u −271 … −266). Expect
  crown clashes in `tree_hero_clash.py`.

## Fixes after review

Builder, pass 4 (2026-12-03). Every fix is scripted in `src/facades.py` (re-runnable; it re-execs massing.py) and marked
`review fix N` in the source.

| # | Defect | Fix |
|---|---|---|
| 1 | MEDIUM storefront transom / header / sidelights | Door split at v 97.92 / 97.06: N sidelight 0.63, door 0.86, S sidelight 0.64. Common head at sill + 2.10, where the vertical bars now stop. A solid light-grey `MAT_MetalPanel` header 0.24 m, one dark bar above it, then one full-width transom pane up to the 0.08 frame (8.67). The pull handle moved with the door edge (sill + 0.95 … 1.85). `SIGN_7` "301\n305" stays on the N sidelight (v 98.05 … 98.42), now at sill + 1.25 … 1.55 as in the photo. |
| 2 | MEDIUM paving / threshold off grade | `pave()` builds ~1 m quads with corners at the bilinear DEM + 0.03, running from 5.86 at the mouth to 5.61 at the back wall, with 0.25 m skirts on the open edges. It covers the walk, the strip by the corner entry, the 2.2 × 2.0 m patch in front of the door and the strip E of the N planter. The storefront sill (opening, glass, frame, bars) sits at the paving at the door, `Z_SILL` = 5.62, with a 0.03 m dark aluminium threshold. |
| 3 | MEDIUM signs.json | Left to the integrator (shared file); the NOTES "Signs" table has the styles. |
| 4 | LOW pergola canopy low and shallow | Cross beam moved to u −258.75 … −258.55 with its top at 8.80, and a post under its N end. Four purlins run from it to the wall with tops at 8.85, on the lidar layer at 8.56–8.90. The main beam stays at v 98.62 … 98.82 on the brick pier, so no beam crosses the transom. |
| 5 | LOW gooseneck lamp missing | A dark arm comes out of the parapet face at z 10.0 over the strawberry (v 97.43) and curves 0.35 m out to u −256.75. It ends in a 0.2 m shade at 9.92 … 9.99 (`D_Courtyard_Detail`, `cm_collide = 0`). |
| 6 | LOW no coping over the NW entry corner | The front coping now runs to v 96.3 and the N coping to u −265.3, so the parapet (to 10.60) and cap (10.66) wrap the corner over `M_StuccoEntryHead`. |
| 7 | LOW utility box too high and small | A grey box 0.25 × 0.70 m, 0.10 m deep, from 0.30 to 1.00 m above the paving on the stucco return, with a conduit up the wall to 8.6. |

Checked with renders from the owner-photo position (3 m in front of the storefront) and from the courtyard mouth.

After the fixes (`hero.mjs verify --accept-iou`, `stats`, `export`, `pack --glass-id`):
- Lidar fit: roof median 0.10 m, p95 0.45 m, 0 model-only cells, `iou_lidar_tolerant` 0.7268 (waived), verify ok.
- Size: 7,814 tris in the blend. The packed glb is 273.4 kB with 8 meshes, 17 primitives, 7,634 visual tris and 15
  `SIGN_` nodes.
- Proxies: SHADOW 268, COLLIDER 4,433 (no collapse). `pack.json` ok.
