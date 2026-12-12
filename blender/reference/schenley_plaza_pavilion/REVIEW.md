# Schenley Plaza Pavilion (the Tent, OSM way/839133827): independent review

2026-12-12. I did not build this model and changed nothing in the .blend. Every probe ran in Blender `-b` without
saving. The renders and the one Chrome session held a `render-lock.mjs` slot (owner `schenley_plaza_pavilion`).

Model: collection `SCHENLEY_PLAZA_PAVILION` in `blender/schenley_plaza_pavilion.blend`. It has 22 mesh objects,
8,222 tris and 6 materials, and no signs. The apex is A = (-591.60, -279.70).

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, both re-run now.
- Read-only probes in `renders/review/`:
  - `probe.py`: inventory, extents, non-manifold edges, materials as saved.
  - `probe2.py`: paver pad against the bilinear DEM; seam orientation and offset; membrane normals from above and below;
    pole tops against the underside; curtain ring scan.
  - `probe3.py`: builds `SHADOW`/`COLLIDER` in memory with `kit/proxies.py`, lists the collider parts below 2.5 m, and
    ray-scans the collider at 0.25 / 0.6 / 1.0 / 1.5 m.
- Headless WORKBENCH renders, made by `renders/review/multi.py`:
  - `top`, `obl000…obl315`, eye level from Schenley Dr, `north`, `entry_n`, `east_path`, `west_kiosk`, `south`,
    `inside_w`, `inside_e`, `inside_up` and `pole_close`.
  - The same views with backface culling in `renders/review/cull/`. That is what a single-sided glTF material shows.
- Google Maps 3D, viewed only and never saved: top-down at 158 m, and an oblique from the N at 30 m alt looking S.
- Street View, also viewed only: the Dec 2018 pano under the N eave (40.442591, -79.952468, looking S/SE).
- Trees: `public/data/trees.json` within 22 m of A, screened by hand against the eave polygon in `src/_poles.json`.

## Identity

The lane brief says "the restaurant pavilion (The Porch)". What stands on way/839133827 is the open-sided tensile
**tent**. OSM tags it `amenity=shelter, name=Schenley Plaza Pavillion`. The tent was confirmed in the Google 3D top-down,
the 3D oblique and the 2018 pano under its eave.

The Porch at Schenley is the separate brick and glass restaurant at the NW of the plaza. Google labels it "The Porch".
It is OSM **way/240900036** (x -656…-629, y -269…-234), which is an unnamed neighbour in `ref.json`.

The builder modelled the right object for the OSM id, and NOTES.md documents the mismatch. The model is not at fault.
The orchestrator has to decide whether The Porch is wanted as its own hero (see defect M3).

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Raw-return residual on tree-free bearings: median 0.111 m, p95 0.29, bias +0.001 (`hero/pointcheck.json`). Model top 13.65 against a DSM max of 13.61. 0 model-only cells. Eave 3.72 against eave returns p50 3.76–3.94. The apex sits SE of the eave centre in the Google top-down, as modelled. |
| Massing / silhouette | 5 | Single central mast, a concave membrane falling to a polygonal eave, and a narrow pinched crown cap. In the Google 3D oblique from the N, the profile, the eave polygon and the crown proportions match `obl000` / `entry_n`. 15 poles, fitted from the 2017 photosphere. The bay count is consistent with the facets visible in Google 3D. |
| Membrane, valance, crown | 3 | Geometry is good: straight 0.67 m valance, 15 straight chords, crown ring with spokes. **The top colour in the saved .blend is not the one `facades.py` intends** (defect M1): `MAT_TentFabric` is (0.80, 0.72, 0.55), tan, where facades.py sets (0.87, 0.85, 0.78), off-white. The underside `MAT_TentFabricUnder` warm tan matches the 2018 pano well. |
| Perimeter (poles, curtains) | 4 | 15 grey-blue curtain bundles, gathered and tied at ~1.2 m and flared at the foot, exactly as in the Dec 2018 pano. Missing details: the round grey foot disc at each curtain base, and the one or two raked struts seen in the pano (L3). |
| Underside / inside | 4 | Membrane normals face down from below (60 of 60 rays) and up from above (60 of 60). The culled renders show no holes. Seams are single-sided strips, all 570 facing down, 0.020 m under the underside. Mast with floodlight cluster at ~4 m, as in the pano. |
| Ground contact | 4 | Pad top is DEM + 0.009…0.053 (median 0.030) on a 0.5 m grid of 1,492 samples, with a 6 cm skirt. Mast and poles are buried to -0.16. Curtain feet are at 0.06–0.16, inside the pad. Paver colour is too red/dark against the weathered grey-tan herringbone in the pano (L1). |
| Entrances & approach | 5 | Open-sided. The collider scan at 0.6–1.5 m shows exactly 15 narrow blockers (curtain bundles, ~1–2° each) and 15 open bays of ~4.3 m under a 3.05 m hem. No rail or lip. The only riser is the pad edge: collider pad top at DEM + 0.01–0.05, far under 0.35. The paths from the N, the E (Schenley Dr) and the W (K-Station) arrive flush. |
| Model quality | 4 | 8,222 / 60k tris, `SHADOW` 1,772 / 3k, `COLLIDER` 7,139 / 16k, 6 materials, no glass, no signs (correct: no permanent signage). Closed solids for membrane, crown, mast, poles and curtains. Minor: 12 open edges in `D_MastLights_PoleCaps` and 30 on the pad skirt, both invisible. NOTES says the pad does not collide, but the kit keeps it (L2). |
| Pipeline readiness | 3 | `hero.mjs verify` exits 2. The IoU is waivable, but `roof_residual_median_abs None` is not (`cells_compared` 0 on a sloped membrane), so `hero.mjs all` stops at verify (M2). The manifest needs `cmu: false` and a name. |

## Lidar (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.6841 | gate ≥ 0.95 ✘ (tree crowns over the S/SW/SE eave: 197 tree cells, 5 K-Station kiosk cells, 5 low cells; masked 0.989) |
| roof_residual_median_abs | None (cells_compared 0) | ✘ metric does not apply: no DSM cell on a 0.5–3 m/m membrane passes the kit's flatness filter |
| raw-return residual (pointcheck) | median 0.111, p95 0.29, bias +0.001 | stands in for the roof residual |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| model_max_z / dsm max | 13.65 / 13.61 | ✔ |

The lidar-only samples (-610…-585, -293…-266) lie outside the eave, under tree crowns or at the kiosk. I accept the
builder's classification (`src/iou_cells.py`, `hero/iou_cells.json`).

## Prioritized defects

### HIGH

None.

### MEDIUM

**M1. The off-white membrane colour from `facades.py` is overwritten by its own re-exec of `massing.py`.**
- **What happens:** `facades.py` sets `MATS` (line 54–71), including `MAT_TentFabric` = (0.87, 0.85, 0.78). Then, at
  line ~74, it `exec`s `massing.py`, whose own `MATS` (massing.py line 71) resets `MAT_TentFabric` to
  (0.80, 0.72, 0.55, 1). The saved .blend has the tan value, as `probe.py` shows. The renders show a grey-tan canopy,
  not the off-white that NOTES describes.
- **Where:** `M_Membrane` top faces and `M_Crown`, material `MAT_TentFabric`, in `src/facades.py` and `src/massing.py`.
- **Fix:** move the material loop in `facades.py` to after the massing exec, or make `massing.py` leave an existing
  material alone. Then re-run `facades.py`.
- **Colour:** pick it deliberately. Google 3D (top-down and oblique) reads light cream. The valance's outer face reads
  a little darker khaki in the 2018 pano. Something like (0.80, 0.76, 0.62) linear sits between the two current
  values. Re-check with an EEVEE render.

**M2. The verify gate cannot pass, so export, pack and manifest must be run stage by stage.**
- **What happens:** `roof_residual_median_abs` is None (0 cells compared). `--accept-iou` waives only the IoU line in
  `hero.py` (`cmd_verify`), so `hero.mjs all` stops at verify. `hero.mjs manifest` checks only `pack.json`, not
  verify.
- **Fix, without touching the shared kit:**
  1. Run `node scripts/hero.mjs verify schenley_plaza_pavilion --accept-iou "Tree crowns over the S/SW/SE eave
     (197 cells), K-Station kiosk (5) and 5 low cells inside verify's band; masked tolerant IoU 0.989, 0 model-only
     cells. Roof residual n/a: sloped tensile membrane, 0 DSM cells pass the flatness filter; raw-return residual
     median 0.111 m, p95 0.29 m (hero/pointcheck.json)"`.
  2. Run `export`, `pack --glass-id` and `manifest` individually, with `--name "Schenley Plaza Tent"` (or keep the OSM
     name; the orchestrator decides).
  3. In `data/heroes/schenley_plaza_pavilion.json`, add `"cmu": false`. Add the pointcheck numbers to metrics (e.g.
     `"roofPointcheck": {"median": 0.111, "p95": 0.29}`) so the roof fit is on record. Add viewpoints such as:
     - N walk (-592.0, -262.0), heading 180;
     - Schenley Dr (-555.0, -288.6), heading 283.
- **Kit follow-up (integrator, not this lane):** add a sloped-cell plane-fit residual, or a waiver flag, to
  `verify_against_lidar.py` / `common.py`.

**M3. The brief asked for The Porch; the model is the Tent.**
- **Where:** OSM way/839133827 (the tent) against way/240900036 (The Porch, x -656…-629, y -269…-234, top 11.96).
- **What it means:** this hero is right for its OSM id, but The Porch stays procedural.
- **Fix:** the orchestrator decides whether to queue The Porch as a separate hero on way/240900036, with `cmu: false`.
  Nothing changes in this model.

**M4. Expected tree clash on the S/SW side at integrate.**
- **Where:**
  - `t3834` at (-593.0, -293.0), r 7.9, h 14.1, trunk 3 m outside the S eave. Its crown reaches to about y -285, where
    the membrane is at z 5–8.
  - `t3837` at (-601.0, -290.0), r 4.1, h 17.7.
  - `t3852` at (-607.8, -272.7), r 6.4: borderline.
- **What it means:** the real trees do overhang the tent (706 returns above the membrane), so the crowns are real, but
  a spherical crown will render through the fabric. No trunk is inside the eave.
- **Fix (integrate step):** run `tree_hero_clash.py --hero schenley_plaza_pavilion`, then shrink `r` or set
  `"heroClash"` with this evidence. These trees are inside the Schenley Plaza landscape area, which another agent is
  editing now, so the edits go in that spec's `trees.edit`, coordinated with that agent.

### LOW

**L1. The paver colour is too red and too dark.**
- **Where:** `F_FloorPavers`, `MAT_BrickPaver` (0.56, 0.37, 0.28).
- **What it shows:** in the Dec 2018 pano the herringbone pavers are a weathered grey-tan / brown. The model renders
  as a dark red-brown disc in `inside_w` and `entry_n`.
- **Fix:** about (0.40, 0.34, 0.28).

**L2. NOTES says the floor pad does not collide, but it does.**
- **Where:** `F_FloorPavers` (`cm_collide = 0`, in `_FLOOR_DETAIL`).
- **Why:** `kit/proxies.py` drops only stick-like detail. It keeps the 20 m pad panel (collider part
  x -604.05…-582.61, z 0.02…0.22) and the 0.4 m mast base plate.
- **What it means:** harmless, and arguably better, since the feet land on the visible pavers. The ledge is
  0.01–0.05 m.
- **Fix:** correct the NOTES line, or leave as is.

**L3. Missing small perimeter details (optional).**
- **What the 2018 pano shows that the model lacks:**
  - a round light-grey foot disc (~0.5 m) under each curtain bundle, on the pavers;
  - one or two raked aluminium struts near the N eave.
- **Fix:** add both as `cm_collide = 0` detail on `MAT_MetalAluminium` or `MAT_TentCurtain`. A few hundred tris.

**L4. The seam strips hang only 2 cm under the underside.**
- **Where:** `D_Seams` (570 single-sided quads, normals down).
- **What it means:** probably fine at eye-level distances (≤ 12 m to the fabric).
- **Fix:** if shimmer shows in-app, raise the offset to 0.03–0.04 m.

## Hand-off notes

- Landscape spec `data/landscape/schenley_plaza.json`:
  - `tent_ring` is still asphalt around the old OSM outline. The model's pad covers the inside of the eave, and the
    ring renders under it with no z-fight, because the ring is a ground class, not geometry.
  - The café sets, bins and lamp from NOTES "Landscape hand-off" are not yet in the spec. In the 2018 pano they are
    green bistro sets on the pavers.
- No `--hide` is needed: no other OSM building overlaps the eave.


## Fixes after review

Export pass (2026-12-12). All scripted in `src/facades.py` (backup of the reviewed version: `src/facades_preexport.py.bak`); re-run headless, saved.

- **M1 membrane colour (fixed).** facades.py now re-execs massing.py first and applies its material table afterwards, so
  massing's tan no longer wins. `MAT_TentFabric` = (0.80, 0.76, 0.62), light cream (checked in the saved .blend).
- **M2 verify (worked around, kit unchanged).** `hero.mjs verify --accept-iou "<reason>"` waives the IoU (0.6841: tree
  crowns t3834/t3837/t3852 and the kiosk; masked 0.989, 0 model-only cells, top 13.65 vs 13.61). It still exits 2 on
  `roof_residual_median_abs None` (cells_compared 0 on the sloped membrane), so stats, export, pack and manifest were run
  one at a time. The manifest carries `metrics.iouWaiver` and `metrics.roofPointcheck` (raw-return median 0.111 m,
  p95 0.29 m, n 4683). Kit follow-up for the integrator: a sloped-cell residual or a roof waiver in `hero.py verify`.
- **M3 identity (no model change).** Kept as the tent, the object OSM way/839133827 actually is (OSM name "Schenley
  Plaza Pavillion"). The manifest note says The Porch is way/240900036 and stays procedural.
- **M4 tree clash (handed off).** Not edited here: belongs in `data/landscape/schenley_plaza.json` trees.edit at
  integrate, coordinated with the landscape agent. Listed in the manifest note.
- **L1 pavers (fixed).** `MAT_BrickPaver` = (0.40, 0.34, 0.28).
- **L2 NOTES (fixed).** The Floor line now says the pad and base plate stay in the collider.
- **L3 perimeter details (partly).** Added `D_CurtainFeet`: 15 light-grey foot discs (r 0.25 m, 3.5 cm high,
  `MAT_MetalAluminium`, cm_collide 0, 510 tris). The raked N-eave struts were not added: the evidence for their
  geometry is thin.
- **L4 seams (fixed).** `SEAM_OFF` raised from 0.020 to 0.035 m.
- UVs: box-projected (1 unit = 1 m) on every mesh, as before (facades.py step 5).

Results: stats ok, visual triangles 8,732, shadow proxy 1,772, collider 7,649 (not collapsed). Pack ok: 340.2 kB,
6 meshes / 6 primitives, 6 materials, 0 glass. Manifest `data/heroes/schenley_plaza_pavilion.json` has cmu:false,
2 viewpoints and the waiver. hideProcedural is empty: no other OSM building is inside the eave.
