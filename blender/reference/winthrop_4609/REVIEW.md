# 4609 Winthrop St.: independent fidelity review

Reviewer pass 3, 2026-12-09. I did not build this model. I only reviewed it and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `rv_audit.py`: object audit (bounds in grid G, bottom against the DEM, materials, `cm_collide`, UV layers), massing
  closure, buried / high openings, a polygon-clipped coplanar scan across objects, inward-facing wall faces, and a
  0.25 m top-down ray grid over the roofs for holes. Output in `audit.txt`.
- `multi.py`: WORKBENCH renders (top, 8 obliques, 9 eye-level views, 2 close-ups from above).
- `probe.py`: dumps the faces of given objects inside a grid-G box. `doors.py`: door / opening bottoms against the DEM.
  `signs.py`: `SIGN_` text properties.
- I also re-ran the builder's `src/iou_probe.py`, which is read-only.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `winthrop_4609`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (+4.96°): u runs east
along Winthrop St and v runs north toward the Henry St lot. The model is `WINTHROP_4609` in `blender/winthrop_4609.blend`,
built by `src/massing.py` and `src/facades.py`. It has 39 mesh objects, 2,445 tris, 12 materials and 2 signs.

Evidence used:
- `hero.mjs verify winthrop_4609` and `hero.mjs stats winthrop_4609`, re-run. Both are identical to the facade pass.
- `rv_audit.py`, `doors.py`, `signs.py` and the builder's `iou_probe.py`.
- WORKBENCH renders in `renders/review/` (REF hidden except the terrain):
  - `top`, and 8 obliques `obl000` … `obl315` (38 m out, 36 m up, named by the world heading the camera looks toward);
  - eye level: `front` (the fitted Nov 2024 pano), `front_sign`, `sw`, `corner`, `zebina`, `rear`, `alley`, `lot`, `entr`;
  - from above: `step` (the roof step and RTU) and `annex`.
- Google Maps, Dec 2026, viewed only. Nothing was saved or traced.
  - Top-down 3D at 90 m.
  - 3D obliques from the SW (heading 30), NE (225) and NW (135).
  - Street View:
    - Winthrop St Nov 2024: pano HqMB… at headings 15 and 50, and the Winthrop/Zebina corner pano at heading 345.
    - Zebina Way Nov 2020: mid-block at heading 265, and the N end at heading 225.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.033 m, p95 0.328 m, bias −0.031, `cells_model_only_beyond_1m` 0. The roof planes fit to \|r\| 0.017 m. The tolerant IoU of 0.66 is caused only by lidar-only cells outside the walls; I re-ran `iou_probe.py` and got the same 160 cells (61 rough tree, 45 INI, 19 W/SW canopy, 12 Crêpes Parisiennes rear, 10 Henry St lot, 9 INI edge, 4 street tree). Masked IoU is 1.0, and the waiver is fair. Google top-down puts the RTU at about u −230, v 128 (model −232.35..−228.70, 125.6..128.25). |
| Massing | 4 | Full-width two-storey front block, a 0.65 m higher north block over the W two thirds, the one-storey L annex with its falling roof, the low vestibule and the open NE yard all match the Google top-down. The annex N-face silhouette (low at the Zebina end, rising W, the 10.45 strip behind) matches the Nov 2020 N-end pano closely. Lost a point because the annex roof profile rests on sparse returns and the vestibule extent does not match the pano (defect 4). |
| South (Winthrop St) | 4 | Very close to the Nov 2024 panos: three ground window groups with round white posts, a deep sill ledge, the projecting brick course, the "4609" plaque on the pier, the entrance recess with sidelight, white block, door pair, soffit downlights and planters, the white pier with the CMU sign, and W1/W2/W3 in the panel band over an 8 cm drip. Lost a point for the sign tab covering the sign's text face (defect 1), the pier z-fight (defect 3), and the brick reading the same colour as the stucco pier (defect 5). |
| East (Zebina Way) | 4 | South block: two glass-block windows (the S one over an infilled patch), a band window with a dark louvre below, a conduit, and a wall pack, all matching the corner pano. The annex reads charcoal but is mid-grey in both 2020 panos (defect 2). |
| Rear yard (annex N, vestibule, north block E) | 4 | Matches the 2020 N-end pano: annex door with two lamps, glass-block vestibule under a small canopy, small 2-light window over it, big 3×2 window with blinds in the top lights, glazed sectional door, grey door, NE downspout, dark coping on the north block. The glass block sits 1 m too far W and is about 0.4 m too wide (defect 4). |
| North & West faces | 3 | No street imagery, and the Google 3D obliques from NW are all tree crown. Painted block with one window (N) and a band with louvres and a small window (W) are plausible. The NE 3D oblique suggests the N-face window is nearer the E end (defect 6). |
| Roofs | 4 | Dark membrane with light coping (S) and dark coping (N). RTU with louvred S face and a fan on top, fan box, exhaust stack with cap, and five small vents at the lidar clusters. The 0.25 m ray grid finds no holes (first hits: membrane 3,967, metal grey 214, white coping 156, dark metal 54, concrete 18). |
| Ground contact | 5 | Every wall skin and massing volume reaches z 3.02, 0.5–2.9 m below the DEM. The entrance landing (top 4.26) sits 0.2–0.3 m over the sidewalk DEM, with the recess walls, sidelights and door pair standing on it. Yard doors: glazed sectional door bottom 4.71 vs DEM 4.73, grey door 4.76 vs 4.77, annex door 4.68 vs 4.67, vestibule 4.78 vs 4.72. Nothing floats or is buried. |
| Model quality (web) | 4 | 2,445 / 60k tris. Glass naming is ok (`MAT_Glass`, `MAT_GlassLight` are the only unculled materials). SHADOW 164 / 3,000, COLLIDER 1,091 / 16,000. All 11 massing volumes are closed (0 non-manifold edges, positive volume), there are no degenerate faces, and every mesh has a UV layer. Detail and sign collections have `cm_collide = 0`. `SIGN_1` "4609" and `SIGN_2` "4609 Winthrop St." are plain 10-tri panels with `text`. Lost a point for the visible coplanar pier (defect 3) and the tab over the sign face (defect 1). Other coplanar pairs are internal massing faces hidden behind skins, or same-material roof seams at 10.45 (harmless). The 2 "inward" faces are the shared annex faces, internal. |

## Lidar metrics

`hero.mjs verify winthrop_4609`, re-run 2026-12-09. The numbers are unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.033 m (120 cells) | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.328 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.031 m | |
| iou_lidar (raw) | 0.5723 | |
| iou_lidar_tolerant | **0.6596** | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.7903 | |
| cells lidar-only > 1 m | 160 | all outside the walls (see above) |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 13.72 / 13.17 | stack cap vs a thin stack the DSM undersamples |

The worst roof cells (0.3–0.7 m) are DSM smear at the 0.65 m step and around the RTU. The roof planes are fine.

A waiver reason for the export lane:
"lidar-only cells are neighbours (INI across Zebina Way 54, S Craig St shop rear way/173057615 12, Henry St lot sheds/cable
10) and tree crowns (big tree W/NW 61 + W/SW canopy 19, Winthrop St street tree 4); tolerant IoU 1.0 with those masked,
0 model-only cells (NOTES.md, src/iou_probe.py)".

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The red CMU tab covers the right end of `SIGN_2`'s text face.**
- **Where:**
  - `SIGN_2` (`WINTHROP_4609_SIGN_DETAIL`) is u −227.53..−226.69, z 5.44–5.84, front face at v 121.48.
  - The `MAT_SignRed` tab in `F_S_detail` is u −226.84..−226.67, z 5.66–5.88, front at v **121.47**: 1 cm in front of
    the sign face and 4 cm above its top.
  - The runtime (`src/render/text.ts`) draws "4609 Winthrop St." across the whole largest outward face, so the tab
    hides the last 0.15 m (18 %) of the lettering, i.e. "St.". Render: `front_sign.png`.
- **Fix:** keep the tab and keep the lettering off it.
  - In `facades.py`, make the dark backing (u −227.53..−226.69) a plain `MAT_SignDark` box in `F_S_detail`.
  - Make `SIGN_2` the text field only: u −227.50..−226.88, z 5.47–5.81, front 5 mm proud of the backing (v 121.475).
  - The tab stays at the top-right corner as it is now.
  - Simpler alternative: shorten `SIGN_2` to end at u −226.86 and leave the tab overlapping the plain corner.
  - Do not add a material.

**2. The annex panels are too dark.**
- **Where:** `F_AnnexE_skin`, `F_AnnexN_skin` and the `M_Annex_*` faces, all `MAT_MetalPanelDark` (0.30/0.31/0.32), at
  u −229.1..−223.7, v 128.15..132.35.
- **Evidence:** both Nov 2020 Zebina Way panos show the annex as light-to-mid grey metal panels (about 0.6 albedo).
  - At the N end (heading 225), the annex reads close to the band's aluminium in shade, and clearly lighter than
    the dark canopy and coping.
  - Mid-block (heading 265), the panels read mid grey under the graffiti.
  - NOTES.md itself records "reads mid-grey in the 2020 images". The "charcoal" in the massing notes came from Google
    3D shadowed faces.
  - In the model the annex is the darkest mass on Zebina Way and from the yard (`rear.png`, `annex.png`, `zebina.png`).
- **Fix:** in `facades.py` assign the annex panel faces (E and N skins, and the annex massing walls that show) to
  the existing `MAT_MetalGrey` (0.55/0.56/0.57). Keep `MAT_MetalPanelDark` for the vestibule canopy, fascia and seams.
  This adds no material.

### LOW

**3. The white pier z-fights with the brick pier on the front.**
- **Where:** `F_S_detail` `MAT_WhiteMetal` face u −235.55..−235.00, v **121.50**, z 5.25–6.50 is coplanar with
  `F_S_skin` `MAT_PaintedMasonry` u −235.55..−235.00, v 121.50 (0.69 m², facing Winthrop St at eye level).
- **Fix:** put the white pier's front at v 121.48 (2 cm proud), or drop the skin face behind it.

**4. The vestibule glass block is 1 m too far W and too wide.**
- **Where:** `F_VestN_skin` glass block u −227.55..−228.95 (1.4 m), with a 1.1 m dark panel u −226.55..−227.55
  between it and the annex door (u −226.45..−225.55).
- **Evidence:** in the Nov 2020 N-end pano (heading 225) the glass-block strip stands directly W of the annex door
  with only a trim between them. It is about the door's width (about 1.0 m), under a small dark canopy.
- **Fix:** glass block u −226.65..−227.65, z 4.78–7.25, with the canopy over it. Clad the remaining vestibule front
  (u −227.65..−229.05) as painted block or dark panel. NOTES.md says the real front sits about 0.3 m behind the canopy
  edge; recess the glass by 0.2–0.3 m if it is cheap. Tolerance ±0.3 m.

**5. The brick and the stucco pier read the same colour.**
- **Where:** `MAT_PaintedMasonry` (0.80/0.80/0.77) and `MAT_StuccoWhite` (0.80/0.79/0.75).
- **Evidence:** in the Nov 2024 panos the Roman brick is a warm cream/buff and the entrance pier is a brighter, cooler
  white, so the sign pier stands out from the brick. In `front.png` / `corner.png` it does not.
- **Fix (optional):** make `MAT_PaintedMasonry` here a warmer cream (about 0.84/0.80/0.70). Because the runtime shares
  materials by name and colour, a different colour simply will not share with other heroes, which is acceptable.
  Alternatively leave the colours as they are. Do not add a material.

**6. Assumed N and W faces.**
- **Where:** `F_NBlockN_skin`: window u −234.6..−236.6. `F_W_skin`: louvres and the small window.
- **Evidence:** in the NE 3D oblique the single N-face window appears near the E end (about u −230..−232). The W face
  is entirely behind the tree.
- **Fix (optional):** move the N window to about u −230.3..−232.3. Otherwise no change. Say in the manifest `note`
  that the N and W openings are assumed.

**7. Small extras seen in the panos (optional).**
- A security lamp near the top of the band at the SE corner of the S face (corner pano). The model has one lamp at
  u −229.8.
- The electrical meters and a wall pack on the south block's E ground storey near its N end.
- Fix: a small `MAT_MetalGrey` box each in `F_S_detail` / `F_E_detail`, if wanted.

**8. Primitive count.** 12 materials pack to 8 meshes but 12 primitives (main-pass draws). That is common among the
existing heroes (cic 17, doherty 20), so it does not block. `MAT_SignRed` and `MAT_SignDark` together cover under 0.5 m².
No change is required.

**9. Site items (not this hero, for the integrate step):**
- Trees: the big tree W/NW (crown 10–12 m over the NW corner and the alley, u −246..−241, v 123–139) and the
  Winthrop St street tree (crown 8–10.6 at v 117.6–119.9, 1.7–4 m off the S face). Expect `tree_hero_clash` hits.
  Shrink `r` or acknowledge them with `"heroClash"`. Do not delete the trees: both are real.
- Signs: `data/signs.json` styles for `SIGN_2` (the Hamburg Hall CMU sign style: `sans`, light on `#3a3c3f`, left)
  and `SIGN_1` (`sans`, light on dark), as NOTES.md suggests.
- The concrete yard paving, the yellow bollard at the annex NE corner and the bins belong to landscaping.

## Notes for the export lane

- **Fix order:** defect 1 (the sign/tab split), then 2 (re-assign the annex material), 3 (2 cm offset), 4
  (vestibule glass block). Defects 5–7 are optional. All of them are in `facades.py`, and none touches the massing,
  so verify, shadow and collider are unchanged.
- After the fixes:
  - Re-run `facades.py`, then `hero.mjs verify winthrop_4609 --accept-iou "<reason above>"`, `stats`, `export`, `pack`.
  - Re-run `renders/review/rv_audit.py`: the `F_S_skin`/`F_S_detail` COPLANAR line should be gone and ROOF_HOLES
    should stay 0.
  - Re-render `front_sign front rear zebina annex` with `multi.py <outdir> <views>` inside the render lock.
- **Budgets:** plenty of room (2.4k / 60k tris, collider 1.1k / 16k). Do not add materials.
- **Manifest `sources`:** none published (no architect, year or drawings found). The note should say that the front
  and Zebina faces come from Street View 2024/2020 and that the N/W faces are assumed.

## Fixes after review (export lane)

All fixes are in `src/facades.py` (the pre-fix copy is `src/facades_preexport.py.bak`). The massing is unchanged, and no
material was added (still 12).

1. **Sign / tab (medium, fixed).** The dark backing u −227.53..−226.69, z 5.44–5.84 is now a plain `MAT_SignDark` box in
   `F_S_detail`. `SIGN_2` is the text field only: u −227.50..−226.88, z 5.47–5.81, 5 mm proud of the backing (v 121.47).
   The red tab (u −226.84..−226.67) no longer overlaps it.
2. **Annex colour (medium, fixed).** The `F_AnnexE_skin` / `F_AnnexN_skin` panel faces and the side walls of `M_Annex_Strip`,
   `M_Annex_W`, `M_Annex_Slope` and `M_Annex_E` are now `MAT_MetalGrey`. The copings, fascia, seams, vestibule and canopy
   stay `MAT_MetalPanelDark`. The annex N door is now `MAT_MetalPanelDark`, so it still reads against the grey wall.
3. **Pier z-fight (low, fixed).** The white piers between the window groups are boxes 2 cm proud of the brick, and the
   round columns moved out 1 cm with them. The `F_S_skin`/`F_S_detail` COPLANAR line is gone from
   `renders/review/audit_after_fix.txt`. The remaining COPLANAR lines are hidden massing-to-massing faces, as before,
   and ROOF_HOLES is still 0.
4. **Vestibule glass block (low, fixed).** It is now at u −226.65..−227.65, directly W of the annex door under the canopy.
   The rest of the vestibule front is dark panel. It is not recessed, because a recess would cut the massing.
5. **Brick vs stucco (low, fixed).** `MAT_PaintedMasonry` is now a warm cream (0.84/0.80/0.70) for this hero. It no
   longer shares with same-named materials of other colours.
6. **N window (low, fixed).** Moved to u −230.30..−232.30, near the E end, per the NE oblique. The N and W openings are
   still assumed, and the manifest note says so.
7. **Small extras (low, fixed).** Added a security lamp at the SE corner of the band (u −223) and two electric meters with
   a conduit header on the E ground storey (v 126.95–127.72). All are `MAT_MetalGrey` details (`cm_collide 0`).
8. **Primitive count:** no change (8 meshes, 12 primitives).
9. **Trees / signs.json:** left for the integrate step (shared files).

After the fixes:
- `hero.mjs verify --accept-iou`: ok. Same metrics as before: roof median 0.033 m, p95 0.328 m, IoU tolerant 0.6596
  (waived), 0 model-only cells.
- `stats`: ok. 2,499 tris, shadow 164, collider 1,105.
- `pack --glass-id`: ok. 91.4 kB, 8 meshes / 12 primitives, 2,479 tris, 12 materials, punched glazing 50 tris.
- Re-renders inside the render lock: `renders/review/after/` (`front_sign`, `front`, `rear`, `zebina`, `annex`).
