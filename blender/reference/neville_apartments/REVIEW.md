# Neville Apartments: independent fidelity review

Reviewer pass 3, 2026-12-09. I did not build this model. I only reviewed it and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification (adapted from
  the craig_407 review, grid offset 0 and TH 5.71). Output in `audit.txt` and `lidar_only.json`.
- `multi.py`: WORKBENCH renders (top, 8 obliques `obl_000`..`obl_315`, eye level `st_*`, `air_sw`, `air_ne`,
  `cu_crown_nw`, `cu_roof`). Note: `top.png` comes out rotated 180 deg (W front on the right).
- `probe_coplanar*.py`: checks of the coplanar hits in `audit.txt`.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `neville_apartments`).

Frame: X = east, Y = north, Z = NAVD88 - 272 m. Plan numbers (u, v) are grid G from NOTES.md (+5.71 deg, no offset):
u runs E (away from N Neville St), v runs N. Model: `NEVILLE_APARTMENTS` in `blender/neville_apartments.blend`, built by
`src/massing.py` and `src/facades.py`: 38 mesh objects, 4,831 tris, 14 materials, 3 signs.

Evidence used:
- `hero.mjs verify neville_apartments --accept-iou "<NOTES reason>"` and `hero.mjs stats neville_apartments`, re-run.
  Both match the facade pass exactly.
- `audit.py` (below) and the review renders.
- Google Maps, Dec 2026, viewed only (nothing saved or traced):
  - 3D top-down, and 3D obliques from the W (heading 84), S (354), E (264) and NE (225).
  - Street View Mar 2025, pano `EbdhVLvO_g6yHY3lnnhOlg` at heading 84 (W front, square-on).
  - Pano `ltHmjlYLEZs3min7rpCFKA` at headings 30, 60 and 62 (SW corner, porch recess, full S face).
  - Pano `mPDk5WP5qou1meuMakLaOw` at headings 112 and 120 (N face, N walk, driveway ramp).

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.043 m, p95 0.224 m, bias -0.043, 0 model-only cells, model max 15.07 vs DSM 15.13. The crown height (15.03), eave (13.64), parapets (13.88 / 13.45 with the step at u -110.5) and E roof edge (12.6) are all on the lidar. The W wall lines under the crowns are inferred (1.00 m inside the eaves), but the calibrated W pano matches them to about 0.1 m. |
| Massing | 4 | Google 3D top-down and obliques show the same plan: the green hipped crown wrapping the W front with short N/S returns, the 2 m NW bay, the flat dark roof with a central skylight box, and three stacks (two at the E corners, one 3 m W of the E edge mid-length). The crown-return ends are vertical. Google 3D hints at short hips there, but the lidar does not support it (defect 9). |
| W front (N Neville St) | 4 | Matches pano EbdhVLvO: NW bay 4-light leaded windows on both floors, S-section single + double + 4-light upper and 4-light lower, hipped green porch canopy on two brick piers, a door with a glass strip and transom, 3 stair rails, the FDC sign and the dark plaque, a rough stone base and the dark frieze. **Missing: the windows in the NW bay's S return inside the porch recess** (defect 1). |
| S face | 4 | Pano ltHmjlYL h62: a double + single under the crown return, then 8 singles a floor to the E end. Count and heights are right. The E run looks grouped in pairs in Street View rather than evenly spaced (defect 3). Street View shows more AC units than modelled. The SW-corner downspout is light grey, not green (defect 7). |
| N face | 4 | Pano mPDk5WP5 h112: a double + single under the longer crown return, then 8 singles. Matches the model. |
| E face / yard | 3 | Not visible from any street or in Google 3D (in shadow behind Fifth Neville). Windows are assumed. The rear steel stair is placed from the lidar rail, and the NE 3D oblique shows a stair-like diagonal there. The yard wall is on the lidar line (z 7.8-7.9). |
| Roofs | 4 | Green standing-seam crowns with dark soffits, a dark membrane, skylight curb, three stacks with caps and flues, and small vents. The Google 3D skylight reads as a darker raised box, but glazing is plausible (no lidar returns inside the curb). |
| Ground contact | 4 | No buried glass (the BURIED list is empty). Skins are buried 0.3-0.9 m, the porch landing and stairs sit on grade, and the rear stair foot is at DEM ±0.03. The door thresholds z-fight (defect 4). |
| Model quality (web) | 4 | 4,831 / 60k tris. SHADOW 188 / 3,000, COLLIDER 3,441 / 16,000. Massing is closed (10 volumes, 0 non-manifold, all positive volume). Glass naming is ok (3 glass materials). 14 materials are above the 8-mesh cap, but `model-pack.mjs` regroups them (6 own + opaque + glass), as on other heroes. Signs have `text` (`SIGN_1` "FDC", 2 notes). Every detail object has `cm_collide = 0`. One real near-coplanar glazing stack (defect 2). |

## Lidar metrics

`hero.mjs verify neville_apartments --accept-iou "<NOTES reason>"`, re-run 2026-12-09, unchanged:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.043 m | <= 0.15 ✔ |
| roof_residual_p95_abs | 0.224 m | <= 1.0 ✔ |
| roof_bias_median | -0.043 m | |
| iou_lidar_tolerant | **0.9381** | >= 0.95 gate ✘ (waived), >= 0.97 target ✘ |
| cells lidar-only > 1 m | 31 | all non-building, see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 15.07 / 15.13 | |

My classification of the 31 lidar-only cells (`audit.py`): 16 low (< 4 m above DEM), 9 solid > 4 m, 3 multi-return,
3 DSM-only. All are in the 6 m ring and none is inside the footprint.
- **u -134.3..-133.1, v 294.7..296.7, z 13.0-16.3**: street-tree crowns over the sidewalk W of the NW bay.
- **u -132.5..-130.6, v 282-293, z 10.0-10.1**, single returns 4.7-4.9 m above grade, 3-5 m W of the walls: these fit
  the **wooden utility pole and its wires** at the curb (prominent in pano EbdhVLvO) and tree branches.
- **u -131.5..-129.6, z 8.0-9.2**: the planting bed's small tree and the pole hardware.
- **v 276.0..277.1, u -111..-107, z 9.0**: the white van parked in the S lot (in pano ltHmjlYL).
- **v 303.4..303.6, z 8.5-10.0**: the townhouse terrace N of the driveway.

The NOTES waiver is fair. For the export lane, a slightly sharper reason:
"31 lidar-only cells, none part of the building (renders/review/audit.py): street-tree crowns over the N Neville St
sidewalk (u -134..-133, z 13-16.3), the curb utility pole, wires and planting-bed tree W of the front (u -132.5..-129.6,
z 8-10.1), a van parked in the S lot (u -111..-107, v 276-277, z 9.0) and the townhouse terrace N of the drive
(v 303.5, z 8.5-10.0). 0 model-only cells."

## Prioritized defects

There are no HIGH defects. Nothing is mis-scaled, floating or buried, the lidar fit is excellent, and the budgets pass.

### MEDIUM

**1. The NW bay's S return (inside the porch recess) has no windows. The real one has a 3-light window on each floor.**
- **Where:** `F_W8_W_skin` (`NEVILLE_APARTMENTS_FACADE_W`), wall `FBS` = body edge 8. Face at v 289.30 (skin 289.18),
  u -127.40..-125.45 (1.95 m), z 6.2..13.4. Renders `st_front_sw.png` and `st_s.png` show it blank.
- **Evidence:**
  - Street View pano ltHmjlYL at heading 30 looks into the porch recess from the SW. Both floors show a dark-framed
    window of about 3 lights on that return: the upper one left of the canopy, the lower one below the canopy's N end.
  - The glass is plain, not leaded. The heights match the other W-front rows.
  - The 3D obliques are too coarse to add anything.
- **Fix:** in `facades.py`, after the W-front windows:
  `window(FBS, FBS.sc(-126.43), *UP, 1.25, lights=3)` and `window(FBS, FBS.sc(-126.43), *LO, 1.25, lights=3)`.
  - The canopy N end meets this face at z 9.47-10.35, between the LO head (9.06) and the UP sill (10.41).
  - At the upper sill's E end (u -125.75) the canopy top is about 10.2, under the sill box (10.30). They don't clash,
    but re-check `cu_crown_nw` / `st_porch` after the change.
  - Width ±0.15 m: keep at least 0.3 m of brick each side.

**2. The NW bay's leaded glass sits 3 mm in front of plain glass: two glass layers z-fight at distance.**
- **Where:** `F_W7_W_detail` `MAT_GlassLeaded` at w 0.023 (u -127.423), over `F_W7_W_skin` `MAT_Glass` at w 0.020
  (u -127.420). There are 8 lights on each of 2 floors, v 290.32..293.67. The dark came lines are another 3 mm out
  (w 0.026). `audit.txt` lists them as COPLANAR 8.
- **Why it matters:**
  - The camera uses near 0.1 / far 4000 with a standard depth buffer (`src/main.ts`). 3 mm separations break down
    beyond about 70 m, so the main street face shimmers from down N Neville St and from Fifth Ave.
  - Both layers are glass (MAT_Glass is not back-face culled), so close up they also double-blend and double-count
    in the night-glazing pass.
- **Fix:**
  - In `window()`, when `art=True`, do not emit the plain `GLASS` rect in `W.mb`. Let the leaded field be the only
    pane, at `G_W`.
  - Move the came lines to at least `G_W + 0.012`.
  - Re-run `audit.py`: the `MAT_GlassLeaded` / `MAT_Glass` COPLANAR line must be gone.

### LOW

**3. S and N face E runs: Street View suggests paired windows, and there are more AC units than modelled.**
- **Where:** `SIDE_COLS` in `facades.py`. After the crown pair at -118.8 / -117.2, the singles are evenly spaced every
  2.3 m (-114.4 .. -103.0) on both faces.
- **Evidence:**
  - Pano ltHmjlYL at h62, zoomed, gives image spacings along the S face of 38 / 57 / 33 / 39 / 23 / 25 / 22 px.
    Even spacing would shrink steadily, so this looks like pairs (about 4 pairs a floor).
  - The N face (mPDk5WP5 h112) is less clear.
  - The count (8 after the crown) matches either way.
  - AC units: Street View shows about 4 per floor on the S face's E run (model: 5 on the whole S face, 3 on N).
- **Fix:** optional. If a more frontal view (Google 3D close oblique from the S lot) confirms pairs, regroup the 6
  singles E of -117.2 into 3 pairs about 1.6 m apart, centred near -113.8, -109.0 and -104.2. Add 2-3 AC units per
  face. Otherwise leave as is.

**4. The door thresholds z-fight.**
- **Where:**
  - W door: `F_W9_W_skin` brick reveal sill (+Z, z 6.35) is coplanar with the `F_Porch` concrete landing top (6.35)
    over v 285.90..286.90, u -125.57..-125.47 (1.0 x 0.10 m).
  - Rear door: the same between `F_W4_E_skin` (z 7.95) and the `F_RearStair` landing, v 291.4..291.5,
    u -101.76..-101.1.
- **Fix:** in `skin()`, skip the bottom reveal face for door holes (pass a flag from `door()`), or lift the door
  holes' `za` by 0.01.

**5. The E-bay fascia end caps are coplanar with the side skins.**
- **Where:** `F_W3_E_skin` `MAT_Soffit` gravel-stop end faces against the `F_W2_E_skin` / `F_W4_E_skin` brick at
  v 283.68 and 291.52, u -101.2, z 12.47..12.66 (about 0.19 x 0.19 m each). They flicker brown/red at the two E-bay
  corners.
- **Fix:** start and end the E-bay gravel stop 0.005 m inside `s0`/`s1`, or leave out its `x`/`X` end faces where it
  meets a convex corner skin.

**6. The S-section 4-light windows read pale in Street View; the model glass is dark.**
- **Where:** `F_W9_W_skin` `MAT_Glass`, v 280.82..284.42, both floors.
- **Evidence:** in pano EbdhVLvO h84 these lights are as pale as the leaded NW bay lights, with no visible diamonds.
  They may be obscure/art glass or just sky reflection.
- **Fix:** none needed. If the export lane wants it, use `MAT_GlassLeaded` without came lines there. Do not add a
  material.

**7. The SW-corner downspout is light grey in Street View, not green.**
- **Where:** `F_Roof_detail`, the SW-corner pipe at about (-125.6, 279.7). The pipe at u -122.8 on the S face is the
  dark green one (pano ltHmjlYL h30).
- **Fix:** optional. Move that pipe's faces to `MAT_WhiteMetal`.

**8. The E face, rear stair and rear door are assumed.**
- **Where:** `F_W1_E_*`, `F_W3_E_*`, `F_W5_E_*`, `F_RearStair*`.
- **Fix:** no change. Say so in the manifest `note`.

**9. The crown-return ends are vertical.**
- **Where:** `M_Crown` end caps at u -119.40, v 278.95..280.55 and 294.75..296.40.
- **Evidence:** Google 3D obliques (h354, h225) suggest a sloped end. The lidar keeps 15.0-15.1 up to u -119.5, and
  the NOTES found no intermediate heights E of it.
- **Fix:** none, unless a closer view settles it. A hip would have to stay within about 0.3 m of the current cap to
  keep the roof fit.

**10. NOTES.md calls the yard wall a retaining wall above a lower lot; the DEM says otherwise (documentation only).**
- **Evidence:** across u -97.6 the DEM is 5.8 inside and 5.7-5.8 outside for v 283-297. Only the S end
  (v 279-281) drops to 4.4-4.8 outside. So it is a free-standing ~2 m wall, as modelled (`F_YardWall` top 7.76, at
  most 1.95 m above the local DEM).
- **Fix:** none to the model. Correct the sentence in NOTES.md.

**11. Site items (landscape spec, not this hero):**
- the curb utility pole and wires;
- the planting bed with its small tree and stone edging in front of the W face;
- the N walk's low wall with its black railing, and the tan stepped concrete wall along the driveway ramp;
- the wooden privacy fence along the S lot;
- dumpsters;
- the street trees over the N Neville St sidewalk.

## Notes for the export lane

- **Verify gate:** run `hero.mjs verify neville_apartments --accept-iou "<reason above>"`.
- **Fix order:** defects 1 and 2 (needed), then 4 and 5 (cheap), then 3, 6 and 7 if wanted. All are in `facades.py`.
  Then:
  - re-run `facades.py` (it re-execs the massing and saves);
  - run `verify --accept-iou …`, `stats`, `export` and `pack --glass-id`;
  - re-run `renders/review/audit.py`: BURIED must stay empty, and the GlassLeaded/Glass and threshold COPLANAR
    lines must be gone;
  - re-render `st_front_sw`, `st_porch` and `cu_crown_nw` with `multi.py` inside the render lock.
- **COPLANAR false positives in `audit.txt`:**
  - The 20-count `F_W0_S_skin` / `F_W6_N_*` brick vs `*_detail` DarkBronze hits with normal (-1, -0.1, 0) are
    window jambs vs frame stiles 0.07 m apart. They match only because of float error in the normal times the 280 m
    distance from the origin (`probe_coplanar3.py`: d 123.5306 vs 123.5354).
  - The +Z brick sill vs reveal hits are the same material.
  - The StoneBase water-table hits are joins between same-material corner pieces.
- **Budgets:** ample (4.8k / 60k tris, collider 3.4k / 16k). Prefer existing materials for any additions.
- **Manifest `sources`:** CMU Housing, Neville Apartments page (cmu.edu/housing/our-communities/residences/neville.html).

## Fixes after review

Export lane, 2026-12-09. All changes are in `src/facades.py` (backup of the reviewed version:
`src/facades_preexport.py.bak`), re-run headless; it re-execs the massing, rebuilds the box UVs (1 unit = 1 m) on
every mesh and saves.

| # | Severity | Done |
|---|---|---|
| 1 | medium | Fixed. `window(FBS, FBS.sc(-126.43), *UP, 1.25, lights=3)` and the same at `LO`: plain 3-light windows on both floors of the NW bay's S return. Renders `renders/review/after_fix/st_porch.png`, `st_front_sw.png` and `cu_crown_nw.png` show them clear of the canopy (canopy N end between the LO head 9.06 and the UP sill 10.41). |
| 2 | medium | Fixed. Art windows emit no plain `MAT_Glass` pane: the `MAT_GlassLeaded` field is the only pane, at `G_W`, and the came lines sit at `G_W + 0.012`. The `MAT_GlassLeaded` / `MAT_Glass` COPLANAR line is gone from `renders/review/audit_after_fix.txt`. |
| 4 | low | Fixed. Door holes start 1 cm above the threshold (`door()`), so the reveal sill no longer meets the porch landing (6.35) or the rear-stair landing (7.95). Both COPLANAR lines are gone. |
| 5 | low | Fixed. The E roof-edge gravel stop stops 2 cm short at convex wall ends (5 mm still fell in the audit's 2 cm plane bucket); both `F_W3_E_skin` Soffit / brick COPLANAR lines are gone. |
| 7 | low | Fixed. The SW-corner downspout is `MAT_WhiteMetal`. |
| 10 | low | Fixed. NOTES.md now calls the yard wall a free-standing ~2 m wall on level ground (dropping only at the S end). |
| 3 | low | Not changed: the pairing is not settled by a frontal view, and the count already matches. |
| 6 | low | Not changed: the pale look is plausibly sky reflection. |
| 8 | low | No model change; the manifest `note` says the E face, rear stair and rear door are assumed. |
| 9 | low | Not changed (lidar holds 15.0-15.1 to the cap). |
| 11 | low | Left for the landscape-area skill; listed in the manifest `note`. |

After the fixes `audit_after_fix.txt` has no BURIED entries. The remaining COPLANAR lines are the false positives this
review already explained (window jambs vs frame stiles from float error at 280 m, same-material sills, stone
water-table and soffit corner joins).

**Verify** (`hero.mjs verify --accept-iou "<reason above>"`), unchanged by the fixes: `iou_lidar_tolerant` 0.9381
(waived; targets_missed iou only), `roof_residual_median_abs` 0.043, p95 0.224, bias -0.043, lidar-only 31, model-only 0,
model_max_z 15.07 vs DSM 15.13.

**Stats / export / pack:** 4,939 tris in Blender (39 mesh objects, 14 materials), SHADOW 188 / 3,000, COLLIDER 3,390 /
16,000 (no collapse decimation), glass naming ok, 3 signs. `public/models/neville_apartments.glb`: 183.3 kB, 8 meshes,
12 primitives, 4,903 tris, glass ids 3 prims / 118 punched tris, `hero/pack.json` ok. Manifest
`data/heroes/neville_apartments.json`: no `hideProcedural` (no other OSM building overlaps), 3 eye-level viewpoints,
CMU Housing source, `lighting.floorHeight` 3.3.
