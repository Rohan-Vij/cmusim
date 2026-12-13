# 209 S. Craig St. (`craig_209`, OSM way/173057616): independent fidelity review

Reviewer pass 3, 2026-12-13. I did not build this model and changed nothing in it. The .blend was never saved: every check ran
from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`). The renders and the Chrome session each
held a `render-lock.mjs` slot (`craig_209`), released after use. Not CMU: the manifest needs `"cmu": false` (L6).

Model: `CRAIG_209` in `blender/craig_209.blend`. 25 mesh objects, 1,432 tris, 11 materials, built by `src/massing.py` +
`src/facades.py`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me (`hero/verify.json`, `hero/stats.json`).
- A world-space audit of every object in grid G (bounds, tris, materials, `cm_collide`, `text`, zero-area faces,
  non-manifold edges) and a coplanar-overlap scan of every visual face over 0.002 m² (same world normal, plane distance
  < 2 mm, the smaller face's centre inside the larger: z-fighting).
- `src/facades.py` read line by line against the renders. The neighbouring `craig_207/src/facades.py` (portal heights, the
  shared stoop) and the procedural outline of 211 S. Craig (way/173057617) in `public/data/buildings.json`.
- Review renders `renders/review/` (WORKBENCH, 1280x720, craig_207 / craig_205 glbs imported by `src/render_ctx.py`, REF
  hidden except the terrain): `top`, `obl_000`..`obl_315`, `st_head_on`, `st_nw`, `st_sw`, `cu_entry`, `cu_stoop_s`,
  `cu_upper`, `air_rear_se`, `air_rear_ne`, `air_roof_w`.
- Google imagery, viewed only and never saved:
  - Street View Sep 2026, pano `KVnCd…` (far kerb, opposite the 209/211 party line), heading 85 / pitch 12 / fov 75, with
    zooms on the portal + storefront + stoop, the second floor + cornice + mansard, and the S party line (downspout, arch).
  - Google 3D: one oblique from the W over S. Craig at ~55 m (roofs and dormers of the whole row). A second try from the E
    (rear) only showed the big rear tree over the yards, so the rear was not checked against imagery.

## Scorecard (1-5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.094 m, p95 0.22, bias -0.094, 23 cells compared, `cells_model_only_beyond_1m` 0. Model max 17.47 (chimney B cap) against DSM max 17.44. The IoU gate is missed (`iou_lidar_tolerant` 0.422, 223 lidar-only cells). `src/_audit.json` puts all of them outside 209's outline: 207 (102 + 10), 211 (73 + 8), the Winthrop corner (5), 205 (2), and 24 on open ground (poles, wires, street trees, yard clutter). **The `--accept-iou` waiver is justified.** The front and party lines are shared exactly with craig_207 (same grid G, V_N 139.92 = 207's V_S). |
| Massing | 4 | Main block with the 62° slate mansard, crowned flat roof, the two half-chimneys on the S party wall, the S ell with the two-pitch lean-to, the N shed (the other half of 207's butterfly), the rear parapet and the low rear addition all follow the NOTES' plane fits (med abs res 0.013-0.04). The 3D oblique confirms the row's rhythm: 209's dormer between 207's and 211's, a dark roof behind it, flat roofs. The rear-edge strip and the rear addition's E line are guesses that fit the returns. Dormer at the lidar position, which may sit ~0.3 m too far N (L3). |
| W face (street) | 4 | Faithful to `KVnCd…` h85 in nearly every element: the grey half of the twin portal with the small frieze lamp, the full-glass aluminium door with "209" on the transom, two single-pane shop windows with grey stone sills and lintels, the FOR SALE board in the S window, the stone water table with glass-block lights and a vent under the S window, three white 1-over-1 sashes with grey sills and lintels, the dark sheet-metal cornice with end brackets, the dark downspout on the S line, the white dormer and the white leader pipe on the slate. Misses: the portal entablature sits 0.2-0.3 m higher than 207's green half, but in the pano the two halves are level (M2). The mailbox is on the S pilaster, while in the pano it is on the brick just S of it (L4). Bay positions agree within ~0.2 m. |
| N / S faces | 4 | Both are party walls. N: nothing exposed except where the roofs meet 207's. S: the half-chimneys stop at the party line, and the skin returns at s 6.12. Until craig_211 lands, 211's procedural box (front at u -265.60) leaves 209's front 0.5 m proud at the brick and 0.72 m at the cornice. That is expected at a hero / procedural seam, not a defect (L5). |
| E face / rear | 3 | Every opening is ASSUMED, as NOTES says: two ell sashes, the back door on a step, the addition sash and the shed's small window. No public imagery reaches the rear, and the 3D rear view is hidden by the tree. Brick, fascia and coping are plausible. Z-fights at every rear sill and head (M1). |
| Roofs | 4 | The membrane roofs, half-chimney caps, sloped and flat parapet copings, hatch lid, vent stack, shed hood and AC unit all sit on their lidar returns. The Google 3D oblique shows light / white rectangles behind 209's dormer where the model has plain membrane on `M_RoofRidge` (and the hatch). They look like skylights (L2). |
| Entrances & street | 4 | The main door sits on craig_207's shared landing (sill 6.68, threshold 6.70). The stone threshold block `F_Entry` (u -266.50..-265.98, v 138.50..138.80, top 6.68) carries the landing under the S jamb, one 0.18 riser over 207's first tread. Collider risers on the S approach are 0.27 (sidewalk to 6.32), 0.18 and 0.18, all ≤ 0.35. 207's rail is `cm_collide 0`, so nothing blocks the door. The block reads as an odd notch on the top tread from the S (`cu_stoop_s`, L1). Rear door on a 0.17 m step at grade. |
| Ground contact | 5 | Massing to Z_BASE 5.26, under the DEM (5.4-6.2) everywhere. The water table and glass-block lights follow the sidewalk (ground + 0.03), and the downspout shoe and rear step sit on grade. Nothing floats or is buried in any render. |
| Model quality | 3 | 1,432 tris (≤ 60k). SHADOW 176 / 3,000, COLLIDER 948 / 16,000. Glass naming is OK (`MAT_Glass`, `MAT_GlassBlock`), there are 0 zero-area faces, and all 12 massing solids are closed. `cm_collide 0` is set on every TRIM / SIGN object. The coplanar scan found **18 visible brick / concrete z-fights**: the top and bottom reveals of every punched opening are coplanar with the stone sill tops and lintel undersides (M1). The other overlaps are hidden or same-material (parapet / shed, stone / stone, mullion / mullion, white / white). The 4 non-manifold edges on each `SIGN_` are its open back, which is intended. |
| Signs | 4 | `SIGN_1` `FOR SALE\n^Jean Ou\n^^kw Steel City` (the board reads "FOR SALE / Jean Ou 欧京 / phone numbers / kw" in the pano) and `SIGN_2` `209` are in the right places as plain 10-tri panels with `text` and `cm_collide 0`. They need `data/signs.json` styling at integrate (L6). |

## Lidar metrics (re-run, no waiver)

- `roof_residual_median_abs` 0.094, `roof_residual_p95_abs` 0.22, `roof_bias_median` -0.094, cells_compared 23
- `iou_lidar_tolerant` 0.4223, `iou_lidar` 0.2979, `iou_osm` 0.8609
- `cells_lidar_only_beyond_1m` 223, `cells_model_only_beyond_1m` 0, `model_max_z` 17.47, `dsm_max_in_footprint` 17.44
- `gate_missed` / `targets_missed`: iou only. The worst roof cells are all on the main flat roof, 0.07-0.28 m under the
  1 m max-surface DSM, which sits above the median returns there. NOTES' raw-point check gives median |res| 0.043.

Waiver reason for the manifest: every lidar-only cell is 207 S. Craig (way/173057615), 211 S. Craig (way/173057617), the
Winthrop corner (way/173057618), 205 S. Craig, or open ground (S. Craig poles, wires, street trees, rear-yard clutter).
None is inside 209's outline (`src/_audit.json`).

## Prioritized defects

### HIGH

None.

### MEDIUM

**M1. Brick / concrete z-fighting on the head and sill of every punched opening (18 face pairs).**
- **Where:** `F_W_Street_skin`, `F_E_Rear_skin`, `F_E_Shed_skin`. `skin()` reveals each hole back to the glass with the wall
  material (`MAT_BrickRed`): a face at z = sill facing up and a face at z = head facing down, w 0.03..0.12. The stone sill
  boxes (top face at z = sill, w 0.03..0.17/0.18) and the lintel boxes (bottom face at z = head, w 0.0..0.14/0.15) lie in
  exactly the same planes:
  - W ground floor `GWIN` s 2.45..3.49 / 4.48..5.64 at z 7.54 and 9.43, G (u -266.05, v 136.95 / 134.86).
  - W second floor `sash11` at s 1.20 / 3.17 / 5.17, z 10.90 and 12.60, v 138.72 / 136.75 / 134.75.
  - Rear `sash_plain` on `E_Rear`: z 7.10 / 8.65 and 10.45 / 12.05 at v 134.95; z 7.25 / 8.70 at v 138.80.
    On `E_Shed`: z 10.95 / 12.35 at v 138.60.
- **Evidence:** the coplanar scan, world normals, plane distance < 2 mm. The ground-floor heads (9.43) are seen from the
  sidewalk looking up, so the flicker shows at eye level.
- **Fix (facades.py):** raise each sill's top 5 mm (`za - 0.10 .. za + 0.005` in `sash11`, the `GWIN` loop and `sash_plain`).
  Drop each lintel's bottom 5 mm (`zh - 0.005 .. zh + 0.20/0.10/0.18`). The sill and lintel then cover the brick reveal faces.
  A cleaner alternative is a `skin()` option that skips the top / bottom reveal faces of a hole when a sill / lintel
  covers them. Re-run the scan: only same-material pairs should remain.

**M2. The two halves of the twin portal do not line up: 209's entablature is 0.19-0.32 m higher than craig_207's green half.**
- **Where:** `F_W_Street_skin` portal, s 0.00..1.80 (v 139.92..138.12), at the 207 party line (world ≈ (-277.30, 115.87)).
  209 has door head 9.24, architrave 9.24-9.39, frieze 9.39-9.82, cornice 9.82-10.00, dark cap to 10.20.
  craig_207 (`craig_207/src/facades.py` l. 63, 403-412) has head 9.05, architrave 9.05-9.18, frieze 9.18-9.52,
  cornice 9.52-9.68, red strip 9.68-9.98.
- **Evidence:** `KVnCd…` h85 (portal zoom): the green and grey cornices, friezes and door heads are level, one continuous
  twin portal; only 209's dark cap stands a little proud on top. In the model (`st_head_on`, `cu_entry`) the step is
  plain at the party line, with the grey architrave / frieze ends exposed above 207's strip. NOTES "Least certain" already
  flags it.
- **Fix:** match 207, which is integrated and committed. In facades.py set `DOOR` head 9.05, architrave 9.05-9.18,
  frieze 9.18-9.52, cornice 9.52-9.68, dark cap 9.68-9.98 (the frieze lamp moves with it, to ~9.21-9.37). Move the transom
  bar from 8.96 to ~8.78, and `SIGN_2` with it. The ground-floor window heads (9.43) can stay, since in the pano they sit
  about level with the portal frieze. The other way round (re-exporting 207) would be truer to the facade author's
  calibration, but this lane may not touch 207's files.

### LOW

**L1. The threshold block reads as a notch on 207's top tread.**
- **Where:** `F_Entry`, u -266.50..-265.98, v 138.50..138.80, z 6.30..6.68. World ≈ (-277.4, 113.6).
- **Evidence:** `cu_stoop_s`: a 0.52 x 0.30 m block stands on the 6.50 tread next to the wall. In the pano the landing
  simply runs to about the S pilaster (s ~1.7) before the steps start.
- **Fix:** optional. Widen the block to the full landing depth (u -267.15..-265.98) so the landing edge stays straight. That
  gives a 0.18 riser at v 138.50 across the full width, then 207's 6.32 tread (v 138.47..138.14) with only 0.03 left on it.
  Check that the S approach then stays ≤ 0.35 per riser (6.05 → 6.32 → 6.68 would be a 0.36 riser, too high). If it does
  not, leave it as it is: it is walkable and faithful enough. The real fix is in craig_207's stoop (extend its 209 half to
  v ~138.3) if 207 is ever re-exported. Note it in the manifest for integrate.

**L2. The raised strip and the hatch on the main roof look like skylights in Google 3D.**
- **Where:** `M_RoofRidge` (u -260.15..-259.35, v 135.40..138.70, top 16.52) and the hatch lid in `F_Roofs` (u -258.27..-257.08,
  v 136.63..137.72, 16.48-16.52). World ≈ (-270.85, 113.56) and (-268.78, 113.86).
- **Evidence:** the 3D oblique from the W shows two light / white rectangles behind 209's dormer, one long N-S and one
  squarer behind it, matching the two lidar curbs. 207's roof next door has white-framed skylights too.
- **Fix:** optional. Cap `M_RoofRidge` with a glass (`MAT_Glass`) top in a white or aluminium curb, as a facade-pass object
  on top of the massing so the roof fit is unchanged. Optionally make the hatch a skylight as well. Low because neither is
  visible from the street.

**L3. The dormer may sit ~0.3 m too far N.**
- **Where:** `M_Dormer` / `F_W_Dormer_*`, v 136.70..137.90 (centre 137.30). The house centre is 136.86.
- **Evidence:** in `KVnCd…` h85 the dormer is centred a little S of the middle upper sash (s 3.17 = v 136.75). The lidar
  centre (7 returns) is N of the house centre. Perspective explains part of it.
- **Fix:** optional. Shift the dormer to v 136.45..137.65 (centre ~137.05, between the two estimates) if the roof check stays
  clean. Otherwise leave it at the lidar position.

**L4. The mailbox belongs on the brick, not on the pilaster.**
- **Where:** `F_W_Street_detail`, black box s 1.44..1.66, z 7.95-8.25, on the S pilaster (s 1.34..1.70).
- **Evidence:** portal zoom: the black mailbox hangs on the brick just S of the grey pilaster, at about mid door height. A
  small white fixture (lamp / camera) is also on the brick about 0.5 m further S, at the frieze level.
- **Fix:** optional. Move the mailbox to s ~1.78..2.00 at w OFF..OFF+0.09, the same height.

**L5. The S seam with 211 S. Craig (procedural until craig_211 lands).**
- **Where:** v 133.80. 211's procedural box front is at u -265.60 (OSM). 209's brick skin is at -266.10, the cornice at
  -266.32. `st_sw` shows the bare S massing face when 211 is absent.
- **Evidence:** `KVnCd…` h85: 209's dark cornice and light slate mansard seem to run ~1 m past the downspout, over 211's
  arched gangway bay, before 211's navy-banded cornice and red brackets begin. The chimneys straddle v 133.80 on the lidar,
  and the arch and the bricked-up window above it belong to 211's bay. So the model's party line is probably right, and the
  cornice end is a detail to settle with the craig_211 lane.
- **Fix:** no change in this lane. Integrate: if craig_211 is not integrated together with 209, expect a 0.5-0.7 m step at
  the S end of the front. The craig_211 lane should continue the dark cornice / slate over its N (gangway) bay if its
  imagery agrees.

**L6. Manifest and signs (integrate, shared files).**
- After `hero.mjs manifest`, add `"cmu": false` to `data/heroes/craig_209.json`, and pass the IoU waiver above via
  `--accept-iou`.
- `data/signs.json`:
  - `craig_209/SIGN_1`: realtor board, "FOR SALE" white `sans-bold` on a black band, the rest dark (#1a1a1a) on white
    (#f2f2ee), centred. Temporary (Sep 2026).
  - `craig_209/SIGN_2`: "209" gold (#c9a54a) `serif` on the dark transom glass, no background.
- Manifest note: the main door is reached over craig_207's shared stoop. Walk from the S foot of the steps at world
  ≈ (-277.74, 113.80) heading N, then E into the door at (-277.23, 115.03). A straight-in walk from the kerb stops at the
  landing's 0.6 m street face behind 207's rail (as craig_207 M2).

## Not defects (checked)

- Tenant: none. The ground floor is vacant, with the Keller Williams "FOR SALE / Jean Ou" board in the S window. The
  Mark/Anthony Hair Salon sign is gone (pano Sep 2026), so modelling no shop sign is right.
- Three upper sashes, white 1-over-1, heads level with 207's 12.60. Grey sills and lintels as in the pano.
- The dark sheet-metal cornice (not 207's cream) with brackets at both ends, and the white leader pipe on the slate at the S
  end, both match the pano.
- The full-glass grey aluminium door with "209" on the transom glass and the small lamp in the grey frieze match.
- The glass-block light and vent grille under the S window, and the tall stone water table, match.
- The rear: z-fight-free apart from M1. Every opening is assumed, and there is no imagery to contradict it.
- `SIGN_1` sits 4-12 mm in front of the shop glass (the real board is behind it). It is invisible at that scale, and
  leaving the panel outward of the glass keeps the runtime text readable.

## Fixes after review (export pass, 2026-12-13)

All in `src/facades.py` (re-runnable; re-run headless, then verify / stats / export / pack).

- **M1 z-fighting: fixed.** `skin()` takes an 8th hole field `capped` (no top reveal). `stepped` already skipped the
  bottom reveal. `sash11`, the `GWIN` loop and `sash_plain` now pass `stepped=True, capped=True`, because their stone sill
  covers the bottom reveal (w GW..OFF) and their lintel covers the top one. The door hole is `capped` (the architrave
  covers it). The water-table cut faces at the door jambs now run only from OFF to OFF+0.03, because the stone jamb reveal
  covers GW..OFF. That removed 4 stone/concrete pairs at z 6.68-6.73. Coplanar re-scan: same normal, plane distance
  < 2 mm, area > 0.002 m², smaller face's centre inside the larger. **0 different-material pairs** (was 18 brick/concrete
  + 4 stone/concrete). The 28 that remain are same-material: parapet/shed brick, stone/stone at the portal, mullion/mullion
  and white/white trim.
- **M2 portal level with craig_207: fixed.** Door head 9.05, architrave 9.05-9.18, frieze 9.18-9.52, cornice 9.52-9.68,
  dark cap 9.68-9.98 with a 0.06 lip, all the same as 207's green half. Transom bar 8.78, so SIGN_2 is now at
  8.85-8.98. Frieze lamp 9.21-9.37, shade 9.12-9.26. The shop-window heads stay at 9.43. Render
  `renders/export/cu_entry.png` (with the 207 glb) shows the two halves level, with no step at the party line.
- **L2 skylight: done.** The ridge strip now has an aluminium curb (0.06 wide, +0.08) and a `MAT_Glass` top at +0.06
  (non-colliding detail, `F_Roof_detail`). The hatch keeps its galvanised lid. See `renders/export/air_roof.png`.
- **L4 mailbox: done.** It is now on the brick at s 1.78..2.00, w OFF..OFF+0.09, z 7.95-8.25, and a small white wall
  fixture sits at s 2.26..2.36, z 9.28-9.42.
- **L1 threshold notch, L3 dormer shift: not changed.** L1 is described in the manifest note. L3 would move lidar-placed
  massing on an uncertain read of the pano.
- **L5 S seam with 211:** left to the craig_211 lane and integrate. It is described in the manifest note.
- **L6:** the manifest has `"cmu": false` and the `--accept-iou` waiver (`metrics.iouWaiver`). The `data/signs.json`
  styling for SIGN_1 / SIGN_2 is in the manifest `note` for integrate, because this lane does not edit shared files.

Verify after the fixes (unchanged): `iou_lidar_tolerant` 0.4223 (waived), roof median 0.094 m, p95 0.22 m, 0 model-only
cells, model max 17.47 against DSM 17.44. Stats: 1,446 tris in Blender, 11 materials, SHADOW 176, COLLIDER 952 (no
collapse). Pack: `public/models/craig_209.glb`, 70.3 kB, 8 meshes / 11 primitives, 1,426 tris, glass-id 2 prims
(38 punched tris), ok.
