# 207 S. Craig St. / Crêpes Parisiennes (`craig_207`, OSM way/173057615): independent fidelity review

Reviewer pass 3, 2026-12-13. I did not build this model and changed nothing in it. The .blend was never saved: every check ran
from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`). Renders and the Chrome session each
held a `render-lock.mjs` slot (`craig_207`), released after use. Not CMU: the manifest needs `"cmu": false` (see L7).

Model: `CRAIG_207` in `blender/craig_207.blend`. 29 mesh objects, 3,319 tris, 12 materials, built by `src/massing.py` +
`src/facades.py`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me (`hero/verify.json`, `hero/stats.json`).
- A world-space audit of every object in grid G (bounds, tris, materials, `cm_collide`, `text`, zero-area faces,
  manifoldness), a per-face material dump of `M_Main`, `M_Shed`, `M_Dormer`, `F_Entry`, and a coplanar-overlap scan of
  all 1,286 visual faces over 0.02 m² (z-fighting).
- `src/_audit.json` (owners of the lidar-only cells), the DEM from `ref.json` along the stoop and the rear door.
- Review renders `renders/review/` (WORKBENCH): `top`, `obl_000`..`obl_315`, `st_head_on`, `st_nw`, `st_sw`, `cu_entry`,
  `cu_steps_n`, `cu_sign`, `air_rear_se`, `air_rear_ne`, `air_roof_w`, `lane_rear`. (`top.png` is unusable: a straight-down
  camera with a degenerate up vector.)
- Google imagery, viewed only and never saved:
  - Street View Sep 2026, pano `bUm8Y…` (W kerb in front of 207), heading 85 / pitch 12 / fov 75, with zooms on the
    upper storey + mansard, the storefront + sign, and the stoop.
  - Street View Sep 2026, pano `5UmyR…` (201 S. Craig), heading 140 / pitch 22 / fov 45: the N end over 205's addition.
  - Street View Nov 2020, pano `O7RUa…` (Zebina Wy), heading 265: the rear, distant and low-res.
  - Google 3D: one close oblique from the W loaded. Further 3D views did not render: the shared Chrome stalled, so the
    roofs were judged against the lidar, not the 3D mesh.

## Scorecard (1-5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.041 m, p95 0.062, bias -0.041, `cells_model_only_beyond_1m` 0, model max 17.59 (chimney cap; lidar chimney 17.52). The worst cells are the main flat roof, all within 0.06 m. The IoU gate is missed (`iou_lidar_tolerant` 0.373, 316 lidar-only cells). `_audit.json` puts every one outside 207's outline: 205 (101 + 10), 209 (78 + 10), 4609 Winthrop (13), and 108 for poles, wires, street trees and the big rear tree. **The `--accept-iou` waiver is justified.** |
| Massing | 4 | Front block with the 62° slate mansard, gabled dormer, crowned flat roof, N firewall and chimney, the sloped shed block, the low light-well roof and the one-storey rear annex all match the lidar planes (NOTES' fits, med abs res 0.013-0.02). The head-on pano confirms the mansard, centred dormer and two skylights. Two items are unverifiable guesses: `M_Wedge` and `M_RearStep`, which are smeared lidar edges hidden by the tree. One small miss: the N brick end wall rising through the mansard (L1). |
| W face (street) | 4 | Very faithful against `bUm8Y…` h85. Checked and right: the N downspout; the six-leaf dark-green storefront with its transom row and green fascia; the sign position under the three gooseneck lamps; the lantern and menu board on the pier; the green pilaster door surround with the eagle frieze and the red strip on top; "207" on the N pilaster; three 2-over-2 green sashes with cream stone lintels and sills; the cream box cornice; the slate mansard with the white dormer between two white-framed skylights. Small misses: the gooseneck lamps are a light steel blue, not navy (L3), and the cornice soffit has three dark blocks along it (L2). |
| N / S faces | 4 | N: plain red brick in the 0.35-0.5 m gap to 205, with the cornice returning, which matches `5UmyR…`. S: party wall with 209, correctly plain, plus the annex S face in tan siding into 209's yard. |
| E face / rear | 3 | Mostly ASSUMED (NOTES says so): door, AC unit and the shed's rear window. The 2020 Zebina pano is too distant to check them. It does confirm the red-brick rear wall, the roof deck with a railing and two capped stainless stacks. The deck railing reads light grey / white in that pano, not tan (L5, soft). Two visible z-fights on the annex E face (M1). |
| Roofs | 4 | Flat membrane main roof and shed roof, the dormer roof, copings, chimney cap and both stacks all agree with the raw returns. Mansard skylight heights (14.55-15.25, bottoms at mid dormer sash) match the pano. |
| Entrances & street | 4 | The main stoop matches `bUm8Y…`: one landing at 6.68 in front of the door (v 139.92..141.71), with 3 risers of 0.18 down to the N (treads 6.50 / 6.32, sidewalk DEM 6.13-6.17 at the foot). The black iron rail runs on the street edge with a scroll at the foot, and the threshold is at 6.70. The collider risers are 0.18 (≤ 0.35), and the rail is `cm_collide 0`, so nothing blocks the steps. Two problems for the street: the landing's street face is 0.57-0.62 m, so a walk straight E from the kerb stops there, which is faithful but matters for the acceptance walk (M2). The landing also ends in a bare 0.6 m cut face at the 209 party line (M3). Rear door on a 0.17 m concrete step at grade 6.15-6.20. |
| Ground contact | 5 | Massing to Z_BASE 5.73, under the DEM (6.03-6.72) everywhere. The water table covers the base. The stoop is buried to 5.89. The downspout shoe and the rear step sit on grade. Nothing floats or is buried in any render. |
| Model quality | 4 | 3,319 tris (≤ 60k). SHADOW 148 / 3,000, COLLIDER 2,490 / 16,000. Glass is `MAT_Glass` only, 0 zero-area faces, and all 11 massing solids are closed with positive volume. `cm_collide = 0` on all TRIM / RAIL / SIGN detail. 12 materials, which pack regroups to ≤ 8 meshes. The coplanar scan found two visible same-direction overlaps with different materials (M1). The rest are hidden same-material or back-to-back contacts. |
| Signs | 4 | `SIGN_1` `Crêpes\n^PARISIENNES`, `SIGN_2` (the menu wording) and `SIGN_3` `207` are correct wording, plain 10-tri panels with `text` and `cm_collide 0`, in the right places. They need `data/signs.json` styling at integrate (L6). |

## Lidar metrics (re-run, no waiver)

- `roof_residual_median_abs` 0.041, `roof_residual_p95_abs` 0.062, `roof_bias_median` -0.041, cells_compared 18
- `iou_lidar_tolerant` 0.373, `iou_lidar` 0.25, `iou_osm` 0.9462
- `cells_lidar_only_beyond_1m` 316, `cells_model_only_beyond_1m` 0, `dsm_max_in_footprint` 20.58 (the rear tree over the annex)
- `gate_missed` / `targets_missed`: iou only

Waiver reason for the manifest: every lidar-only cell is 205 S. Craig (way/172944549), 209 S. Craig (way/173057616),
4609 Winthrop St (way/44156183), the S. Craig poles, wires, lamp and street trees, or the big tree behind the house; none is
inside 207's outline (`src/_audit.json`).

## Prioritized defects

### HIGH

None.

### MEDIUM

**M1. Two coplanar z-fights on the annex E face (Zebina Way side).**
- **Where:** `F_E_Annex_detail` and `F_E_Annex_skin`, from `facade_annex_e()` in `src/facades.py`.
  - The back door's glass lite (`MAT_Glass`, `w.db.box(..., 0.006, 0.012, ..., GLASS, "F")`) draws its "F" face at w 0.006.
    That is the same plane as the white door slab (`w.mb.rect_w(..., 0.006, ...)`). G (u -244.49, v ~141.4, z ~7.6-8.2),
    world ≈ (-256.0, 119.3).
  - The AC grille (`MAT_TrimDark`, `w.db.box(3.60, 4.30, 0.55, 0.56, ..., DARK, "F")`) draws at w 0.55. That is the same
    plane as the AC body's front (`MAT_MullionSilver`, `w.mb.box(3.55, 4.35, wo, 0.55, ...)`). G (u -243.94, v 143.9,
    z 8.42-8.88).
- **Evidence:** the coplanar scan (same normal, plane distance < 2 mm, the smaller face's centre inside the larger)
  flagged exactly these two pairs.
- **Fix:** draw the glass face 5 mm proud of the slab (glass box 0.011..0.012, or the slab at 0.0 and the glass at 0.006).
  Move the grille to 0.555..0.565, so its face is 5 mm in front of the body.

**M2. The main entrance cannot be reached by walking straight in from the kerb. This is faithful, but the acceptance walk
must come up the N steps.**
- **Where:** `F_Entry` landing u -267.15..-266.10, v 139.92..141.71, top 6.68. Its street face at u -267.15 stands
  0.57-0.62 m over the DEM (6.06-6.11). The steps run down to the N: risers at v 141.71 / 142.04 / 142.37, foot at
  (u -266.6, v 142.4), world ≈ (-278.2, 118.0). The door is at u -266.0, v 140.16..141.24, world (-277.39, 116.65).
- **Evidence:** `bUm8Y…` h85 (stoop zoom): the iron rail closes the landing's street edge, and 207's steps go down to the N
  along the facade. 209's go down to the S. The model is right.
- **Fix:** no model change. **Integrate:** run the entrance walk in two legs. First start on the sidewalk at about
  (u -266.6, v 143.5) and hold KeyW toward -v up the three 0.18 risers. Expect y to rise 6.14 → 6.68. Then turn toward +u
  at v ≈ 140.7 and walk into the door. Record the door viewpoint from the N, not head-on from the kerb, in the manifest
  `viewpoints`.

**M3. The shared stoop is cut off at the 209 party line, leaving a bare 0.6 m concrete face on the sidewalk.**
- **Where:** `F_Entry` S face at v 139.92, u -267.15..-266.10, z 5.89..6.68 (world ≈ (-278.5, 114.0)). Next to it is
  209's procedural box (way/173057616), whose outline face is at u -265.61. That leaves a ~1.5 m-deep void in front of
  209's door, where the real landing continues.
- **Evidence:** `bUm8Y…` h85 / `KVnCd…` (NOTES): one stone landing serves both doors. 209's steel-rail steps go down to
  the S from about v 138.8.
- **Fix:** either (a) leave it as it is and keep the NOTES landscape hand-off, which already asks for 209's half of the
  landing and its steps (preferred if a craig_209 hero is planned), or (b) if no 209 hero is planned, ask integrate /
  landscape to add 209's half of the landing (to v ~138.8, top 6.68) and 3 risers down to the S. Either way, mention it
  in the manifest notes so the cut face is not taken for a model bug.

### LOW

**L1. The N brick end wall is missing where it rises through the mansard.**
- **Where:** NW corner, G u -265.65..-264.32, v 145.45..145.66, z 13.75..16.25. `M_Parapet_N` starts at u -264.32 only,
  so here the slate face runs to the wall line.
- **Evidence:** `bUm8Y…` h85 (zoom on the mansard): a red-brick end wall with a light coping rises at the N edge of the
  mansard, a little proud of the slate, and ties into the firewall behind. Lidar: the N parapet returns at 16.55-16.60
  start right at the mansard top.
- **Fix:** add a raked brick strip (MAT_BrickRed, 0.21 thick, v 145.45..145.66) along the mansard slope, from (u -265.65,
  z 13.75) to (u -264.32, z 16.25), standing ~0.25 m above the slate plane, with a concrete coping. It can be massing (part
  of the firewall) or facade.

**L2. The cornice soffit has three dark blocks (modillions / vents) the model lacks.**
- **Where:** under `M_Cornice` (u -266.32..-265.96, z 13.08-13.20). In the pano they sit at roughly s 1.5, 3.2 and 4.8
  (v ≈ 144.2, 142.5, 140.9).
- **Fix:** optional. Three 0.25 × 0.30 m `MAT_TrimDark` (or `MAT_TrimWhite` with a shadow-gap) blocks in the soffit, as
  detail (`cm_collide 0`).

**L3. The gooseneck lamps are light steel blue, not navy.**
- **Where:** `F_W_Street_detail`, the three lamps at s 0.88 / 1.87 / 2.86, z 10.54-10.92, `MAT_SignNavy`.
- **Evidence:** `bUm8Y…` h85 zoom: the shades are a mid / light blue (about #4f7fae), clearly lighter than the sign.
- **Fix:** optional. Put them on a light-blue material (a 13th material is within the pack budget) or leave them as they
  are. They are tiny.

**L4. The sign background is a dark slate blue, not navy.**
- **Where:** `SIGN_1` (u -266.18, v 142.84..144.74, z 9.52-10.40), `MAT_SignNavy` (0.12, 0.20, 0.34 in NOTES' `#1f3357`).
- **Evidence:** in the pano the panel is a greyish slate blue (about #3a5464), with a light grey frame, white script
  "Crêpes" and a light-blue "PARISIENNES" banner.
- **Fix:** at integrate, set the `data/signs.json` background for `craig_207/SIGN_1` to about `#3a5464` (the drawn text
  covers the panel face). Optionally also nudge `MAT_SignNavy`.

**L5. The deck railing colour (soft).**
- **Where:** `F_Deck_rail`, u -249.85..-244.55, v 140.00..145.63, z 11.03-12.03, `MAT_SidingTan`.
- **Evidence:** in the 2020 Zebina pano (distant, low-res) the railing reads light grey / white, not tan. The NOTES call it
  "weathered wood".
- **Fix:** optional. Move it to `MAT_TrimWhite` if the facade author's view agrees. Otherwise leave it.

**L6. Sign styling (integrate, shared file).**
- **Fix:** at integrate, add `data/signs.json` entries:
  - `craig_207/SIGN_1`: script or serif white "Crêpes", small-caps "PARISIENNES", background as L4, centred.
  - `SIGN_2`: white `sans` on navy, centred.
  - `SIGN_3`: small white or gold `serif` "207" on the green pilaster. Without a style the "207" panel is green on green.

**L7. The manifest must carry `"cmu": false`.**
- `hero.mjs manifest` has no flag for it, so after `manifest` edit `data/heroes/craig_207.json` to add `"cmu": false`, as in
  `craig_center.json` / `craig_hall.json`. Also add the IoU waiver reason above via `--accept-iou`.
- Aside, outside this lane: `data/heroes/craig_205.json` has no `"cmu"` key either. The integrate agent should check it.

## Not defects (checked)

- The six storefront leaves, each with a centre muntin, plus the transom row, match the pano.
- Second-floor window centres (s 0.99 / 2.93 / 4.88) agree with the pano within ~0.2 m.
- The rail scroll at the foot of the steps and the rail running past the stair foot to v 142.80 match the pano.
- `SIGN_2` (s 3.52..4.04, 7.52-8.28) and the lantern above its left half match.
- From the sidewalk, the mansard and dormer show above the cornice exactly as in the pano. The flat roof behind is not
  visible from the street, consistent with the lidar.
- The `M_Wedge` / `M_RearStep` shapes are guesses but fit the returns. They are hidden by 205 and the tree from every
  public viewpoint, so no change is asked.

## Fixes after review (export pass, 2026-12-13)

All in `src/facades.py` (re-runnable; pre-pass backups `src/_facades_pre_export.py.bak`, `src/_pre_export.blend.bak`).
Check renders (Workbench): `renders/fix/stoop_sw.png`, `mansard_nw.png`, `annex_e.png`, `annex_e2.png`.

| Defect | Action |
|---|---|
| M1 z-fights, annex E face | Back-door slab moved 8 mm off the massing face (hole reveal to the same depth), the glass is now a closed box 15 mm proud of the slab (0.008..0.023), handle re-seated. AC grille is a closed box 0.55..0.575, 25 mm proud of the AC body front. Re-rendered close up: clean. |
| M2 straight-in walk hits the landing face | No model change (faithful). Integrate: walk in two legs, from the sidewalk at G (u -266.6, v 143.5) = world (-278.24, 119.38) heading S up the three N risers, then E into the door at world (-277.39, 116.65). The 209 half added under M3 also gives a second approach up the S risers from world ~(-277.8, 113.8). Manifest viewpoint `craig-st-n-steps` looks at the door from the N. |
| M3 bare cut face at the 209 party line | 209's half of the shared landing is now built: landing u -267.15..-265.55 (back to 209's procedural wall at OSM u -265.60), v 138.80..139.92, top 6.68, then 2 treads of 0.18 (6.50, 6.32) down to the S to v 138.14, sidewalk 6.05 at the foot, and a steel pipe rail (MAT_MullionSilver, cm_collide 0) on the street edge. The 207 landing's S face is gone (no longer exposed). |
| L1 N end wall through the mansard | Added: raked MAT_BrickRed wall v 145.45..145.66 from (u -265.70, z 13.95) to (u -264.32, z 16.58), ~0.25 m above the slate, running into the firewall parapet, with a 0.05 m concrete coping. |
| L2 cornice soffit blocks | Added three 0.25 m MAT_TrimDark blocks under the box cornice at s 1.5 / 3.2 / 4.8 (detail, no collision). |
| L3 lamp colour, L4 sign background | MAT_SignNavy (used only by this hero) set to (0.23, 0.33, 0.40), the slate blue of the panel; the lamps share it and read lighter than before. No 13th material (one more draw). SIGN_1 bg ~#3a5464 still belongs in data/signs.json at integrate. |
| L5 deck railing colour | Left tan: the only evidence is a distant 2020 pano; the facade author read it as weathered wood. |
| L6 sign styling | Shared file: noted in the manifest `note` for integrate (SIGN_1 white script "Crêpes" + small-caps "PARISIENNES" on #3a5464; SIGN_2 white sans; SIGN_3 small white/gold serif "207"). |
| L7 cmu:false | Added to data/heroes/craig_207.json after `hero.mjs manifest`; verify run with `--accept-iou` (reason = the audit above). craig_205.json's missing `cmu` key is left for integrate. |

Every mesh gets box-projected UVs (1 unit = 1 m) from `box_uvs()` at the end of facades.py.

Lidar check after the fixes: roof_residual_median_abs 0.041, p95 0.062, cells_model_only_beyond_1m 0, iou_osm 0.946,
iou_lidar_tolerant 0.373 (waived: neighbours / trees / poles, none inside 207's outline), model_max_z 17.59.
Stats: 3,517 tris, 12 materials, SHADOW 148 / 3,000, COLLIDER 2,656 / 16,000 (not collapsed), SIGN_1..3 ok.
