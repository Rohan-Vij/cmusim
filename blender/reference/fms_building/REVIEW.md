# Facilities Management Services Building: independent fidelity review

Reviewer pass 3, 2026-12-02 (resumed run; the massing and facade passes were done). I reviewed the model only and
changed nothing in it. The .blend was never saved: every probe and render ran from scratch scripts in Blender `-b`
with no `save_mainfile`. The scripts are `renders/review/audit.py` (object audit + lidar-only classification) and
`renders/review/multi.py` (renders). Every render and the Chrome session held a `render-lock.mjs` slot.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are grid G from NOTES.md (TH = −15.5°):
`x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`. Model: `FMS_BUILDING` in `blender/fms_building.blend`
(49 mesh objects, 4,817 tris, 17 materials, 1 sign), built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify fms_building` and `hero.mjs stats fms_building`, re-run by me. Both are identical to the facade pass.
- `renders/review/audit.py`:
  - G bounds of all 49 objects, plus bottom vertices against the DEM
  - massing closure: 15 volumes, 0 non-manifold edges, all with positive volume
  - a coplanar scan across objects (≤ 5 mm, normals within 2.5°)
  - material culling
  - a re-run of verify's two masks that sorts each of the 507 lidar-only cells by neighbour polygon, return count,
    vertical spread and height (`renders/review/lidar_only.json`)
- DEM / DSM / raw-point sections across the lane, the tunnel, the drive-through and the plaza (numbers quoted below).
- WORKBENCH renders in `renders/review/` (REF hidden except terrain):
  - `top`, plus 8 obliques `obl000`…`obl315`. Each is 95 m out and 65 m up, looking at G (−28, −200); the number is
    the world heading the camera looks toward. (`top` comes out rotated 180°, so south is up.)
  - Eye-level views: `w_tower`, `w_tunnel`, `w_north`, `sw_street` (Hamerschlag Dr), `s_yard`, `e_drive`,
    `se_corner`, `n_wing`, `plaza`, `lane_s` and `loggia`.
- Google Maps, viewed only and nothing saved:
  - satellite top-down at 80 m and 45 m (lane, wing roof)
  - 3D oblique from the W (h90) and from the N down the lane (h164). The S, SW and E obliques are blocked by
    Scott Hall and Newell-Simon.
  - Street View, **Hamerschlag Dr, Sep 2023**, the pano at G ≈ (−69.5, −187), h75 and h125: tunnel, W doors,
    tower and NW cooler.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median \|r\| 0.133 m, p95 0.389, bias −0.08, 0 model-only cells, model max 8.55 against DSM 10.76 (trees). IoU tolerant 0.7653 is below the 0.95 gate; the waiver is mostly justified (see Lidar metrics). The roof plaza is lidar ground, so the largest part of the building never counts. But about 30 of the 507 lidar-only cells are real structure the model lacks: the lane deck (defect 1) and a flat deck N of M_LoggiaN (defect 6). |
| Massing | 3 | The tower, cooling unit, high-bay shop with its clipped NE corner, the long wing with an equal-height cross gable (the X of valleys matches the satellite), loggia/walk, head house and NW cooler all match the top-down, the h90 oblique and the lidar. The lane deck S of the shop and the yard-level road passage under the lane, walk and wing are missing (defect 1). |
| West facade (Hamerschlag Dr) | 3 | Street View, Sep 2023, matches: segmental-arch tunnel, tall louvre, grey roll-up door, tan render with reveals over a split-face base, tower arched window (glass block below, clear arched lights above), NW cooler on piers with the teal generator in a fenced compound. Three problems. The terrain fills the tunnel and banks up against the roll-up door (defect 2). The tower's N face has a large brown roll-up door and two narrow windows that the model lacks; the model puts a 1 m man door on M_Main instead (defect 5). The cooling-tower screen is an open steel frame, not a solid dark band (defect 4). |
| South facade (yard) | 3 | The shop S wall, louvre, eave and downspouts are plausible (Street View from the builder; my obliques are blocked by Scott Hall). S of the shop, the lane deck and the W portal of the under-deck road are missing, and the loggia block runs solid to the DEM (defect 1). |
| East facade (drive-through) | 4 | The portal, canopy, clearance sign, large window, lunette and raised parapet gable agree with the lidar (4.7 at the E end) and the builder's Street View. I could not get a clear E oblique (Newell-Simon blocks it). Terrain mounds about 1 m inside the drive-through (defect 2). |
| North (wing gable, plaza, shop N wall) | 3 | The wing N gable, shop N doors and plaza planters are plausible but unverified, as NOTES.md says. The eave cornice runs straight across the fanlight (defect 7). The plaza paving sits on the DEM with 5–15 cm clearance, and the terrain pokes through it in the NW strip (defect 3). |
| Roofs | 4 | Green standing seam on the shop, wing, aisle and cross gable, with ridge caps and gutters. Cooling tower with 2×2 fans and the 7.2 stack. The shop skylight is not in the satellite image (defect 8). The screen massing is too heavy (defect 4). |
| Ground contact | 2 | Every massing object and wall skin is buried 1–6 m below the DEM, and doors start at grade (`FAC_MainW_Doors` bottom −13.9 on DEM −13.9/−14.15; `FAC_ShopN_Doors` −4.40 on −4.45…−4.64). But in the sim the terrain fills the W tunnel to the plaza level and the roll-up door forecourt (defect 2), the lane drops into a 2–5 m DEM trench S of the shop (defect 1), and the plaza is within 0.15 m of terrain or below it (defect 3). |
| Model quality (web) | 4 | 4,817 / 60k tris, 17 materials (opaque ones all `use_backface_culling = True`, the 3 glass ones double-sided), glass naming ok. `SIGN_1` is a 12-tri panel with `text` and `cm_collide = 0`. SHADOW 358 / 3,000, COLLIDER 4,023 / 16,000. Massing closed and outward. Four visible coplanar pairs (defect 9). |

## Lidar metrics

`hero.mjs verify fms_building` (re-run 2026-12-02, identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.133 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.389 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.082 m | |
| iou_lidar (raw) | 0.6843 | |
| iou_lidar_tolerant | **0.7653** | ≥ 0.95 gate ✘, needs `--accept-iou` |
| iou_osm | 0.5945 | (the plaza is never "covered": its top is DEM + 0.05) |
| cells lidar-only > 1 m | 507 | see below |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 8.55 / 10.76 | |

My classification of the 507 lidar-only cells (`renders/review/lidar_only.json`):

| class | ring (≤ 6 m outside) | inside OSM |
|---|---|---|
| multi-return / spread > 1.5 m (trees) | 202 | 73 |
| inside a neighbour polygon (Scott Hall) | 44 | 0 |
| DSM only, no class-1 points | 30 | 2 |
| low (2.5–4 m above DEM) | 59 | 15 |
| solid > 4 m | 66 | 16 |

The 82 "solid > 4 m" cells break down as follows:
- **Plaza tree crown:** about 20 cells at u −36…−28, v −186…−178, z 5.4–6.3, 15–21 returns. It is the big tree in the
  satellite and the h90 oblique.
- **Wean / Scott tall walls** at v < −229: about 10 cells.
- **Yard and Newell-Simon-side trees:** about 20 cells.
- **Two real structures** (defects 1 and 6):
  - **The lane deck and parapet** S of the shop: u −21…−19.8, v −226…−211, DSM −3.3…−4.0 on a DEM of −6…−10.
    That is 15 cells inside OSM, all low-spread single surfaces.
  - **A flat deck at 1.1–1.6** N of M_LoggiaN: u −18.2…−13.3, v −176…−169.3. That is 16 cells with 17–27 returns
    each and a spread of 0.04–0.2 m.

The waiver text in NOTES.md is fair once it adds "lane deck and LoggiaN-north deck pending". Fixing defects 1 and
6 moves IoU only a few points, so `--accept-iou` stays needed.

Worst roof cells:
- G (−51.5, −195.9): model 2.2 against lidar 5.16. This is the 5 m stack, too thin for the 1 m ray grid.
- The loggia parapet cells near (−16.6, −194.5): model −0.19 against lidar 0.5–0.97. The parapet is modelled only on
  u −18.45…−17.5, but the lidar also has 1 m runs at u −16.5…−15.5. This is minor.
- The cooling unit top: 8.0 against lidar 7.45 at G (−53.1, −201.5). The deck is 0.55 m too high there; it could
  drop to 7.45 between the fan rims.

## Prioritized defects

### HIGH

**1. The lane deck S of the shop and the yard-level road under it are missing. In the sim the lane ends in a
2–5 m trench.**
- **Where:**
  - Between `M_ShopS` / `FAC_ShopS_*` (E wall u −22.0) and `M_Loggia` (W face u −18.35), for v −229…−210.65.
  - World centre ≈ (−77.5, −204.7).
  - Render: `renders/review/lane_s.png`, the view S along the lane from (−20.2, −198) at z −2.85.
- **Evidence:**
  - Sections at u −20:
    - from v −210 to −172 the DEM is −4.45…−4.6 (the lane, lidar ground)
    - from v −212 to −226 the DEM falls to −6.0…−9.15
    - but class-1 returns there sit flat at −4.5 (13–23 per cell, spread 0.06)
    - the W parapet at u −21…−20.5 tops at −3.3 (17 returns)
  - At v −218: u −22 DEM −10.56 (yard road), u −21 points −3.3 (parapet), u −20/−19 points −4.5 (deck), u −18 points
    0.5–1.0 (the walk parapet on the −0.19 deck).
  - The 45 m satellite top-down shows the grey lane strip running on S past the shop corner to Scott Hall. Hamerschlag Dr
    (the yard road) runs E along the shop's S wall and stops at that strip. The road reappears at the E drive-through on
    the same line (v −217…−212), and the builder's pano "under the lane deck (u −15.5, v −212.3)" is under the walk.
    So the road passes under the lane, the walk and the wing at about −10. The h90 oblique shows a dark yard-level portal
    facing W, S of the shop.
  - The model stops the lane at v −210.65. The terrain under it is the DEM trench, so a player walking S on the lane
    falls 2–5 m, and the loggia's W face shows as a blank wall over a pit.
- **Fix** (`massing.py` + `facades.py`):
  - Add **M_LaneDeck**: u −21.6…−18.35, v −227.0…−210.65, top −4.45, underside −5.05, `MAT_Concrete` / `MAT_Paving`
    top. It is a slab, open beneath, and must stay in the collider.
  - Add a W parapet on the deck: u −21.6…−21.15, top −3.30, `MAT_CastStone` cap.
  - At the S end (v −227…−229) the DEM is back up to −5.0…−4.6, so the deck lands on grade.
  - Cut a W portal into `M_Loggia` under the deck: v −217.4…−211.8 (the same line as the E drive-through), grade to
    −5.2, 4–6 m deep, `MAT_Void` cavity like the E one. Optionally make it a single through-cut to the E drive-through
    void (M_Loggia + M_EastWing + M_EastCross). The far end then reads as daylight instead of a black wall.
  - Put a terrain patch in the manifest `terrainPatchNeeded`: id `fms_yard_road_under_lane`, mode `set`, plane from
    −10.5 at u −22.5 to −9.6 at u −14, over u −22.5…−14, v −217.6…−211.6. This gives the road head-room under the
    deck. Without it the DEM gives −6.0 under a −5.05 soffit.
  - Re-run verify. The 15 lane cells should drop out of `cells_lidar_only_beyond_1m`, and `cells_model_only_beyond_1m`
    must stay 0 (keep the deck W edge ≥ u −21.6).

**2. The terrain buries the W road tunnel and the roll-up door, and mounds inside the E drive-through.**
- **Where:**
  - W tunnel cut in `M_Main` / `FAC_MainW_Skin`: v −188.2…−180.6, u −55.0…−51.6, crown −9.0.
  - Roll-up door `FAC_MainW_Doors`: v −193.1…−190.1.
  - E drive-through in `M_EastCross` / `M_EastAisle`: u −1.9…3.2, v −217.4…−211.8.
  - Renders: `w_tunnel.png`, `w_tower.png`, `e_drive.png`.
- **Evidence:** the DEM is clean on the street: −14.1…−14.26 out to u −56 at v −184.4, and −13.9…−14.15 at
  v −191.6. It jumps to −13.2 at u −55, −6.8 at u −54 and −4.5 at u −53 (the plaza). Inside the 3.4 m tunnel recess,
  the terrain therefore rises from street to plaza level: the render shows a white mound filling the arch to above
  the spring line, and a 2 m bank against the roll-up door. Street View, Sep 2023, shows a level road running deep into
  the tunnel (a van inside) and the door flush with the road. In the E drive-through the DEM rises from −9.14 at u 4 to
  −7.39 at u −4, against a road at −9.45. NOTES.md lists this as an open item for integrate. It is the most-seen view
  of the building, so it must ship with the hero.
- **Fix:** add `terrainPatchNeeded` entries to the manifest, as `cyert_hall.json` does, for integrate to copy into
  `data/terrain_patches.json`:
  - `fms_w_tunnel`: mode `set`, z −14.15, polygon G u −56.0…−51.4, v −188.4…−180.4. Convert it to world with W().
  - `fms_w_doors`: mode `min`, z −13.95, polygon u −56.0…−54.6, v −194.6…−188.4.
  - `fms_e_drive`: mode `min`, z −9.45, polygon u −2.1…5.0, v −217.6…−211.6.
  - The one-cell step sits inside M_Main and M_EastCross, both far more than 1 m thick, so it is hidden.
  - Optionally deepen the W tunnel recess from 3.4 m to 8–10 m (still inside M_Main, which runs to u −22). The real
    tunnel is a long road, and a 3.4 m black box reads shallow in daylight.

### MEDIUM

**3. The roof plaza paving sits 5–15 cm above the DEM; in the NW strip and at the N edge, the terrain is above it.**
- **Where:** `M_Main` top −4.40 (`MAT_Paving`), u −54.7…−22.0, v −194.75 to the N edge. Render: `obl090.png`, where
  grey terrain shows through the N half of the plaza.
- **Evidence:** DEM − (−4.40), sampled every 2 m over the M_Main roof:
  - v −194…−184 at every u: −0.05…−0.16. That is 5–16 cm of clearance, enough to z-fight at distance.
  - NW strip, u −52…−48, v −176…−170: +0.02…+0.86. The terrain is up to 0.86 m above the paving, because the real
    plaza rises toward the CIC.
  - N edge, u −34…−28, v −182: +0.05…+0.34.
- **Fix:**
  - In `massing.py`, give the M_Main top a slope in the NW strip (u −55…−46.3): −4.40 at v −177 rising linearly to
    −3.95 at v −168.8. Raise `M_ParapetW`'s top to match (keep it 1.0 m over the paving).
  - Add a manifest terrain patch `fms_plaza`: mode `min`, z = paving − 0.25 (−4.65 flat, plus the same rise in the NW
    strip), over the M_Main roof polygon inset 0.5 m. The terrain then never reaches the paving.
  - Check in-app from the CIC forecourt.

**4. The cooling-tower screen is modelled as a solid dark band; in reality it is an open steel guard frame.**
- **Where:** `M_TowerScreen` (`FMS_BUILDING_MASSING`, `MAT_Louvre`), the ring u −60.45…−45.3, v −207.5…−194.75,
  z 1.9…5.3. Also `FAC_Tower_ScreenFrame`. Renders: `sw_street.png`, `obl090.png`.
- **Evidence:** Street View, Sep 2023, h125, shows the tower's crown above the deck cornice: light steel posts at the
  corners and mid-edges with top and mid rails, see-through to the sky, and the grey cooling unit inside. The model
  shows a 3.4 m dark solid band, which makes the tower read as a story taller and much heavier.
- **Fix:**
  - Cut `M_TowerScreen` to a 0.9 m upstand (z 2.2…3.1) in `MAT_CastStone` or `MAT_Concrete`. Keep it closed, for the
    shadow.
  - Make the screen above it frame only: the existing posts from `FAC_Tower_ScreenFrame` plus a mid rail at about 4.2
    and the top rail at 5.3–5.45, in a light grey (`MAT_MetalPanel` or a light rail material, not `MAT_RailSteel`).
  - Keep `cells_model_only_beyond_1m` at 0. The lidar top of 5.3 is the rail.

**5. The tower's N face lacks its brown roll-up door and two narrow windows. The 1 m "brown man door" on M_Main is
not there.**
- **Where:**
  - `FAC_MainW_Doors` man door at u −54.9, v −194.45…−193.45 (`MAT_DarkBronze`).
  - The tower N face, v −194.75, u −60.45…−55.0 (`FAC_Tower_Bands` only).
- **Evidence:** Street View, Sep 2023, from G (−69.5, −187), h75 and h125. South of the tunnel, in order: a tall
  louvre, the grey roll-up door, a split-face pier, then the wall turns to the tower's N face. That face carries a
  **brown roll-up door** about 3 m wide and 3.5 m tall at street level. Above it, near the M_Main corner, are two tall
  narrow dark windows, one just over the band at about −7 and one higher at about −2. No 1 m man door is visible
  between the grey door and the tower.
- **Fix** (`facades.py`, W block):
  - Delete the man door.
  - On the tower N face (wall frame N at v −194.75), add a roll-up door: a ≈ u −58.3…−55.3, z −13.95…−10.4, with a
    `MAT_DarkBronze` panel, a hood like the grey door, and a 0.3 m `MAT_Void` recess.
  - Add two windows of about 0.8 × 1.8 m at u ≈ −56.4…−55.6, z −7.4…−5.6 and −2.6…−0.8 (`MAT_Glass`, light frame).
  - Check the positions to ±0.5 m against the pano at h120–130. If the pano shows these openings on the NW chamfer
    rather than the N face, move them there.

**6. A flat deck at 1.1–1.6 N of M_LoggiaN (toward the CIC) is not modelled.**
- **Where:** u −18.2…−13.3, v −176.0…−169.3, outside OSM (which stops at v −174.8). The model's `M_LoggiaN`
  (top 1.06) and `M_StairN` stop at v −176.0.
- **Evidence:** 16 lidar-only cells with 17–27 returns each and a spread of 0.04–0.2 m, z 1.07…1.58, over a DEM of
  −3.25…−3.9. That is a hard, flat surface 4.4–5 m over the CIC forecourt, at the walk / head-house level, running to
  the CIC's S wall (v −167.3). It is not a tree.
- **Fix:** extend `M_LoggiaN` N to v −169.3 with its 1.06 top, or model it as a bridge/landing slab (open beneath if
  the forecourt passes under; check the CIC forecourt Street View). Carry the walk pipe rail and coping along it. If
  integrate decides it belongs to the CIC, note that in NOTES.md instead.

### LOW

**7. The wing N gable's eave cornice runs across the fanlight, and the fanlight glass is split over two planes.**
- **Where:** `FAC_WingN_Trim`, from `tr.box(NA0, NA1, 0, 0.10, NZE - 0.30, NZE, ...)` (facades.py line 785): u −13.9…−3.4,
  z 1.03…1.33. `FAC_WingN_Windows` fanlight: u −11.0…−6.28, spring −0.1, crown 2.26. Render: `n_wing.png`.
- **Evidence:** the render shows a stone band cutting the fanlight at 60% of its height. The glass below the eave is
  recessed (w −0.2, line 753), while the cap above it is proud (w +0.03, line 766).
- **Fix:** either split the cornice box around the fanlight (u −11.2 / −6.08) and put the cap glass at w −0.2, or move
  the fanlight's spring up to the cornice (spring 1.33, crown 3.69, under the 4.12 ridge) and keep the band.

**8. The shop-roof skylight is not in the imagery.**
- **Where:** `FAC_Roof_Skylight` (`MAT_SkylightGlass`): u −37.15…−25.85, v −207.6…−204.4, on the shop's S slope.
- **Evidence:** the 80 m satellite top-down shows unbroken green standing seam there; the map label sits further N. The
  only evidence for a skylight is a lidar dropout band. Dropouts also come from wet or specular metal. The light grey
  strip is the most visible roof feature in every oblique render.
- **Fix:** delete it, letting the seams run through, or make it `MAT_CopperRoof` ribs over a dark `MAT_SkylightGlass`
  strip no wider than 1 m. Note the choice in NOTES.md.

**9. Visible coplanar faces (z-fighting).** Fix each by offsetting one face by 2–3 cm:
- `M_Tower` deck top (`MAT_Concrete`, z 2.20) against the `FAC_Tower_Bands` deck-cornice cap (`MAT_CastStone`, z 2.20),
  around the whole rim, e.g. G (−59.75, −199.0); 19 faces. Raise the cornice top to 2.23.
- `M_ParapetW` top (`MAT_Concrete`, −3.40) against the `FAC_MainW_Skin` coping (`MAT_CastStone`, −3.40), along u
  −55…−54, v −194.75…−168.8. Walkers on the plaza see this. Raise the coping to −3.37.
- `FAC_CrossE_Windows` lunette glass and white frame (u 3.23–3.26, z 1.75–3.2) against the `FAC_Roof_Seams` rib end
  faces and the `FAC_Roof_CrossPediment` face at the E gable, G (3.23, −215.4). Stop the ribs at u 3.15, and set the
  lunette frame 1 cm proud of the pediment.
- The `FAC_WingN_Skin` / `FAC_CrossE_Skin` gable rakes lie in the `M_EastWing` / `M_EastCross` roof planes for a
  0.3 m strip, e.g. G (−7.3, −182.45). Drop the gable-skin top 3 cm under the roof plane.

**10. The ownership of the east wing is uncertain.** Google Maps puts a "Robotics Institute" pin on the wing and on
the courtyard between it and Newell-Simon, which fits the builder's note that its style matches Newell-Simon. OSM
draws it inside way/27590940, and Newell-Simon's OSM outline stops 5 m east (u ≈ 7.7), so modelling it here is right
for the sim. Say so in the manifest note, and keep the wing in this hero.

**11. Unchecked roof residual items** (optional):
- The cooling unit deck is 0.55 m high between the fan rims: lower `M_CoolingUnit`'s top from 8.0 to 7.45 and keep
  the rims at 8.0–8.55.
- Extend the walk's 1 m parapets to the u −16.5…−15.5 runs the lidar has (v −191…−202).

## Notes for the export lane

- The verify gate needs the waiver. Suggested wording: `--accept-iou "roof plaza is lidar ground (DSM = DEM), so
  the largest roof never counts; 275 of 507 lidar-only cells are trees, 44 Scott Hall, the rest CIC/Wean edges, yard
  sheds and site walls (review: renders/review/lidar_only.json)"`.
- Defects 2 and 3, and the terrain part of 1, go into `data/heroes/fms_building.json` as `terrainPatchNeeded`. The lane
  must not edit `data/terrain_patches.json` itself.
- `SIGN_1` style (dark text on tan) is still the integrate item from NOTES.md.
- SAH Archipedia (1987 "Physical Plant Building") is still unread. Read it before it goes into the manifest `sources`.

## Fixes after review

Export lane, 2026-12-02. Every fix is scripted in `src/massing.py` and `src/facades.py` (re-run with
`blender -b blender/fms_building.blend --python blender/reference/fms_building/src/facades.py`). The terrain patches
are in `src/patches.py`, which writes `src/terrain_patches.json`; that list is in the manifest as `terrainPatchNeeded`.
Post-fix renders are in `renders/fixes/`. They come from `renders/fixes/multi.py`, which applies the patches to
REF_terrain in memory, and they were taken under the render lock.

| # | Defect | Fix |
|---|---|---|
| 1 (high) | Lane deck and yard road missing | New `M_LaneDeck` u −21.6…−18.35, v −227.5…−208.6, top −4.42. It is a solid retaining-wall block (Concrete walls, Paving top), because the DEM trench under it would otherwise poke through a thin slab. It has a W parapet u −21.6…−21.15 to −3.42 with a CastStone cap to −3.30 (lidar −3.3), in `FAC_Lane_Parapet`. One **through passage** (v −217.4…−211.8, head −5.2, `MAT_Void`) is cut W→E through M_LaneDeck, M_Loggia, M_EastWing, M_EastCross and M_EastAisle into the E drive-through, with a cast-stone lintel on the W portal. The bottoms of the loggia and wing were lowered to −12.0 and −11.5 so the patch margins stay inside solids. Terrain patch `fms_yard_road`: mode set, plane −10.6 at u −22.5 to −9.45 at u 3.2. `fms_lane_deck`: min −4.75 under the deck, so the deck and DEM cannot z-fight. Renders `yard_w`, `lane_s`, `e_drive` show daylight through the passage. |
| 2 (high) | Terrain buries W tunnel / doors / E drive | Tunnel deepened to 5.8 m (u −55.6…−49.2). Its back stays 2.8 m inside M_Main's N face. Patches: `fms_w_tunnel` set −14.15; `fms_w_doors` min −13.95, covering both roll-up doors; `fms_e_drive` min −9.45 for the apron. Every polygon runs ≥ 1.2 m past its opening into solid, so the one-cell DEM step is hidden (the review's polygons stopped 0.2–0.6 m short). Renders `w_tunnel`, `tower_n`: level road. |
| 3 (medium) | Plaza paving vs DEM | New `M_PlazaNW` (u −54.5…−46.4, v −177…−168.85) with a top plane fitted to the DEM (z = 14.507 + 0.130u + 0.070v, median abs r 0.13), rising to −3.34 at the NE corner. The union with M_Main's −4.40 paving reads as the max. I kept the parapet at −3.40, because the lidar has the parapet top at −3.3…−3.4 all the way to v −169, so raising it would contradict the lidar. Patch `fms_plaza`: min −4.65 over the M_Main outline inset 0.5 m. |
| 4 (medium) | Screen too heavy | `M_TowerScreen` is now a 0.9 m upstand (1.9…3.1, CastStone/Concrete) with a coping lip. Above it is an open frame only: posts plus mid (4.2) and top (5.3) rails in light `MAT_MetalPanel`. Render `sw_street`. |
| 5 (medium) | Tower N face | The man door is deleted. A brown (`MAT_DarkBronze`) slatted roll-up door u −58.3…−55.3 sits in a 0.3 m `M_Tower` boolean recess, with a hood; the stone base band is opened around it (`ring_band(gaps=…)`). Two 0.8 × 1.8/1.75 m windows at u −56.4…−55.6, z −7.0…−5.2 and −2.7…−0.95, sit clear of the sill and reveal bands. I did **not** re-check these positions against the pano (±0.5 m open). |
| 6 (medium) | Deck N of M_LoggiaN | New `M_LoggiaBridge` u −18.35…−14.2, v −176…−169, top 1.06, slab 0.30…1.06, open beneath. The lidar shows 1.04–1.09 with 1.1 m rails on both edges (2.1–2.2). It has a cast-stone edge coping and pipe rails on the W and E edges. |
| 7 (low) | Fanlight vs cornice | Second option taken. The fanlight springs from the cornice (spring 1.33, r 2.36, crown 3.69). Glass at w 0.03, frame ring 0.07, spokes 0.06, hub. The lower skin hole is removed. Render `n_wing`. |
| 8 (low) | Skylight not in imagery | Deleted. The seams run through, and `MAT_SkylightGlass` is gone (16 materials). |
| 9 (low) | Coplanar pairs | (a) The deck cornice top is 2.23. (b) The coping is −3.37…−3.25. (c) The cross-gable ribs stop at u < 3.1, the lunette glass/frame/spokes are at 0.07/0.09/0.08 and the sill is 0.14 proud. (d) `gable_skin` rakes drop 2 cm under the roof planes. |
| 10 (low) | Wing ownership | Kept in this hero; explained in the manifest note. |
| 11 (low) | Small residuals | The `M_CoolingUnit` top is 7.45 and the fan rims run 7.45…8.55. A walled planter was added on the walk (u −17.6…−15.3, v −198.6…−194.4, walls to 0.95, soil 0.25), matching the lidar's 1 m runs. The lidar also shows a stair opening in the walk (u −17.3…−16.2, v −191.5…−186.3, down to −2.9); it is not modelled. |
| — | UVs | Box-projected UVs (1 unit = 1 m) are now also written on every massing object after the edits; facade meshes already had them. |

**Verify after the fixes** (`hero.mjs verify --accept-iou …`): roof median |r| 0.129 m (was 0.133), p95 0.373 m (was
0.389), model-only cells 0, lidar-only cells 438 (was 507), IoU tolerant 0.7974 (was 0.7653; waived). **Stats:**
5,238 tris, 16 materials, SHADOW 460 tris, COLLIDER 4,579 tris, with no collapse decimation. **Pack (`--glass-id`):**
`public/models/fms_building.glb`, 206.1 kB, 8 meshes / 15 primitives, 5,226 tris, ok. The manifest is
`data/heroes/fms_building.json`, with 3 viewpoints, sources, 6 `terrainPatchNeeded` entries and `hideProcedural` []. The
only other unnamed neighbour way/1511149577 lies 70 m W and is not covered.
