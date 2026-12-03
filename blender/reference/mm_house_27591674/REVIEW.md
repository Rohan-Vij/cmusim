# Margaret Morrison Apartments 131-134 (way/27591674): independent fidelity review

Reviewer pass 3, 2026-12-03. I did not build this model. I reviewed it only and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification. Adapted
  from the Roselawn (mm_house_27591588) review with grid angle 29.0°. Output in `audit.txt` and `lidar_only.json`.
- `multi.py`: WORKBENCH renders (top, 8 obliques, 14 eye-level / raised views).
- `contact_probe.py`: stoop treads, landings, planters and the E pad against the DEM; door sills; DEM profiles 0.6 m
  out of each face. Output in `contact_probe.txt`.
- `rail_probe.py`: handrail faces against the stoop cheek-wall faces, to follow up the audit's coplanar hits. Output
  in `rail_probe.txt`.

Every render and the one Chrome session held a `render-lock.mjs` slot (owner `mm_house_27591674`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (+29.0°): larger u = ENE
(toward the Margaret Morrison Apartments row), larger v = NNW (the courtyard). Model: `MM_HOUSE_27591674` in
`blender/mm_house_27591674.blend`, built by `src/massing.py` and `src/facades.py`. It has 16 mesh objects, 3,508 tris,
8 materials and 1 sign (`SIGN_1`).

Evidence used:
- `hero.mjs verify` (re-run with the waiver in verify.json) and `hero.mjs stats`. Both are identical to the facade
  pass.
- `audit.py`, `contact_probe.py` and `rail_probe.py` (above).
- WORKBENCH renders in `renders/review/`: `top`, `obl000`–`obl315`, `court`, `w_stoop`, `e_stoop`, `rail_e`, `sign`,
  `ne`, `e_gap`, `e_door`, `se`, `s_back`, `sw`, `w_side`, `nw`, `roof_n`. I also checked the facade pass's EEVEE
  `court_eye`, `oblique_160` and the others in `renders/facades/`.
- Google Maps 3D, Dec 2026. Viewed only; nothing was saved or traced.
  - Heading 180, 75 m and 53 m: the N face, the E end and the roof.
  - Heading 160, 53 m, zoomed: the N face lettering (see defect 1).
  - Heading 250, 50 m: the E face, the roof T-duct, and the plaza and tree in the E gap.
  - Heading 95: the S and W faces are hidden by the hillside crowns, as the facade pass found.
  - There is no Street View in the courtyard.
- Web: CMU Housing's "Margaret Morrison Apartments 131 - 134" floor plans (they are in NOTES). A third-party Greek
  directory (Foursquare list "go greek cmu") puts **Kappa Phi Lambda at 133 Margaret Morrison** and alpha Kappa Delta
  Phi at 134. CMU's FSL history lists Kappa Phi Lambda as re-chartered in Fall 2018.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.05 m, p95 0.43 m, bias −0.04, over 143 cells. The worst cells (33.7–34.04 against the 33.41 membrane) sit on the duct bar's edges (v ≈ −612.4), which is DSM max-surface smear. 0 model-only cells. Every wall is fitted on wall returns (NOTES). |
| Massing | 5 | A 15.16 × 15.67 m three-storey flat block with a light coping and a T-shaped duct whose stem runs S. Google 3D from 180 / 160 / 250 matches the block, the coping rim, the duct position and orientation, and the brown membrane. |
| N face (courtyard) | 4 | Two upper rows of eight small windows with window A/C units in most of them, matching Google 3D 160 / 180, and the entry level follows the CMU plan: two stoops, paired white doors, living-room windows, planters. The entry level is hidden by a tree and the stoops in every view, so it can't be checked. The Greek letters are readable but `SIGN_1` is still a note (defect 1). |
| E face | 5 | Blank brick in Google 3D 250 and 180, as modelled. The plan's side door near the S end is at grade on a pad with one riser (pad 0.21 m over the DEM). |
| W face | 4 | Blank, which agrees with the plan and the facade pass's heading-100 view. It faces Hamerschlag House 4–6 m away and I could not see it again. |
| S face | 3 | Assumed from the plans (two windows per bay, A/C units), with no entry-level windows because the hill is 1.0–1.6 m above FF. No imagery shows it. Plausible. |
| Roofs | 4 | Coping cap, drip edge, the duct with sleepers and three boxes. The boxes rise to 34.38, 0.26 m over the duct and above what the lidar supports (defect 2). |
| Ground contact | 5 | BURIED is empty (no glass below grade). Bottom treads are 0.08 m (W stoop) and 0.09 m (E stoop) over the DEM. Landings are at 25.58 with door sills at 25.62. The skins are buried 0.25–3.3 m everywhere and the S skin 0.68–0.76 m into the hill. The planters are 0.57–0.68 m high. |
| Model quality (web) | 5 | 3,508 / 60k tris. Glass naming is ok (`MAT_GlassDark`, double-sided); the opaque materials are back-face culled. SHADOW 68 / 3,000, COLLIDER 2,160 / 16,000. The four massing volumes are closed (0 non-manifold edges, positive volumes). Every detail object and `SIGN_1` has `cm_collide = 0`. 8 materials, exactly the pack cap. The only coplanar pairs are same-material or false positives (defect 4). |
| Identity / signs | 3 | The name is right (CMU Housing's plan title). But the lettering the facade pass called illegible reads ΚΦΛ in a closer Google 3D view, and a directory independently puts Kappa Phi Lambda in house 133, which is behind the stoop under the letters (defect 1). |

## Lidar metrics

`hero.mjs verify mm_house_27591674 --accept-iou "<verify.json waiver>"`, re-run 2026-12-03, unchanged:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.05 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.43 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.04 m | |
| iou_lidar (raw) | 0.4757 | |
| iou_lidar_tolerant | **0.6063** | ≥ 0.95 gate ✘ (waiver), ≥ 0.97 target ✘ |
| iou_osm | 0.8679 | (the OSM outline sits ~1 m N of the lidar walls; NOTES) |
| cells lidar-only > 1 m | 211 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 34.38 (duct boxes) / 39.62 (crown overhang) | |

My own classification of the 211 lidar-only cells (`audit.py`, verify's masks). All are in the 6 m ring and none is
inside the footprint:

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 154 | the hillside crowns S, SW and SE, and the crowns over the E gap |
| DSM > 14 m over grade | 8 | crowns |
| solid > 4 m | 19 | three groups. (a) u 310.2–312.7, v −603..−616, 4.3–6.5 m: next to Hamerschlag House, where Google 3D shows grey condenser / equipment boxes beside the NW corner on a raised base. (b) u 316–317, v −599, 4.1 m: the plaza item N. (c) u 333–336.4, v −601..−611, 4.0–5.2 m, 14–23 returns: a tree in the E gap (Google 3D 250 shows a crown at the NE corner). |
| low (< 4 m) | 19 | shrubs and the lower crown in the E gap (u 332.7–336.1), and plaza items N |
| DSM only | 7 | interpolation under the S crowns |
| neighbour outline | 4 | Hamerschlag House (3), McGill House (1) |

None of these is structure of this block. **The waiver reason in verify.json is fair and can be kept.** Its counts
differ slightly from mine (13 neighbour cells there, against 4 by outline here) because NOTES assigns cells next to
the outlines to the neighbours.

## Prioritized defects

There are no HIGH defects. Nothing is mis-scaled, floating or buried, the roof fits the lidar, and the budgets pass.

### MEDIUM

**1. `SIGN_1` is a `(...)` note, but the lettering is legible: ΚΦΛ (Kappa Phi Lambda).**
- **Where:** `SIGN_1` (`MM_HOUSE_27591674_TRIM_DETAIL`), N face, u 319.30–321.70, v −605.20, z 28.25–28.80.
  `facades.py` lines ~361–370.
- **Evidence:**
  - Google 3D at heading 160, 53 m, zoomed on the N face: three white capitals read **K Φ Λ** (the third may be Λ or
    A at this resolution). They are at the W-stoop end of the 2nd-floor window band, about 65–80 % of the face width
    from the E corner, i.e. u ≈ 318.6–320.9. The 180 view agrees.
  - A third-party Greek directory lists Kappa Phi Lambda at **133** Margaret Morrison. The W stoop leads to 133 and
    134 (CMU plan), and it is directly under the letters.
  - Kappa Phi Lambda is a current CMU chapter (FSL history: re-chartered Fall 2018).
- **Fix:**
  - Set `SIGN_1["text"] = "ΚΦΛ"` using Greek capitals U+039A U+03A6 U+039B, not Latin K / A. The runtime draws it
    with real font glyphs; the canvas `sans` faces include Greek.
  - Shrink the panel to the letter block, about 1.6 × 0.50 m centred on u 320.0, and keep z 28.25–28.80 (just under
    the 2nd-floor sills at 28.85). The obliques are too coarse to place it more exactly, so don't move it higher.
  - Keep the panel at ≤ 48 tris, which a box is, so the runtime draws the text and doesn't treat it as modelled
    letters.
  - At integrate, add a `data/signs.json` entry for this node: white (`#f4f4f2`), `sans-bold`, `effect: "raised"`,
    no background. Integrate does this, not the lane, because `data/signs.json` is a shared file.
  - In the manifest, keep the name **"Margaret Morrison Apartments 131-134"**. That is CMU's own name for the
    building, and the letters mark only one of its houses. Say in the `note` that the ΚΦΛ letters over the 133 / 134
    stoop are Kappa Phi Lambda (third-party directory, not confirmed by CMU). Add the directory and
    `https://www.cmu.edu/fsl/about/history.html` to `sources`.

### LOW

**2. The duct boxes stand 0.26 m above the duct, higher than the lidar supports.**
- **Where:** `F_Roof_detail`, the three `MAT_MetalGrey` boxes on `M_Duct_Bar`:
  - u ≈ 318.70, 323.48 and 327.55;
  - v −613.46..−612.49;
  - z 33.37–34.38.
- **Evidence:**
  - verify.json: worst cells (576, −382) and (580, −379) have the model at 34.38 against DSM 33.94 / 34.07.
  - The duct's own returns peak at p90 34.15 (NOTES).
  - Google 3D shows light lumps on the duct, but not tall ones.
- **Fix:** in `facades.py` (line ~557), change the box top from `bz + 0.26` to `bz + 0.10` (34.22). This doesn't
  affect the gate.

**3. The S face and the entry level of the N face can't be verified.**
- **Where:** `F_S_skin` / `F_S_detail` (the S windows and A/C units are ASSUMED), and `F_N_skin` and `F_Entry` below
  28.1 (the stoop riser counts, 5 W and 8 E, come from the DEM; the plan sketch shows ~6).
- **Fix:** none. Say so in the manifest `note`. No imagery shows these: the hillside crowns hide the S face, and a
  tree and no Street View hide the courtyard.

**4. Coplanar pairs from the audit are harmless.**
- `F_N_skin` / `F_N_detail` `MAT_BrickRed` at z 28.10, u ≈ 316.8: the soldier-lintel soffits coincide with the
  opening heads. Same material, so there is no visible flicker.
- `M_Duct_Bar` / `M_Duct_Stem` tops at 34.12: same object family, same material.
- `F_Entry_detail` / `F_Entry` at u 325.93 / 327.87: a false positive. `rail_probe.txt` shows the rails at
  u 325.89–325.93 and 327.87–327.91, 4 cm inside the cheek-wall faces (325.85 / 327.95). They do not share a plane;
  `rail_e.png` is clean.
- **Fix:** none needed.

**5. Neighbouring items are left out of this hero, which is correct, but they should be tracked.**
- **Where:**
  - A raised equipment base with grey condenser boxes 4–6 m W of the NW corner (u 310–313, v −603..−616,
    z 29.8–32.4). It is in Google 3D 180 / 160 and is lidar "solid > 4 m".
  - The tree at the NE corner in the E gap (u 333–336, v −600..−611).
- **Fix:** none in this hero. The equipment base belongs to Hamerschlag House or a landscape spec. The E-gap tree is
  for `tree_hero_clash.py --hero mm_house_27591674 --fix` at integrate, as NOTES and the task say. Expect clashes
  there and from the S / SW crowns over the S wall.

**6. The materials are at the pack cap (8).**
- **Where:** the whole model.
- **Fix:** none. Any later addition (e.g. a lettering material) must reuse an existing one. Fix 1 needs no new
  material, because the runtime draws the text.

## Fixes after review (export pass, 2026-12-03)

All fixes are in `src/facades.py` (re-run headless; it rebuilds the massing and every facade collection and saves).

1. **SIGN_1 (medium): fixed.** `SIGN_1["text"]` is now `"\u039a\u03a6\u039b"` (Greek capitals ΚΦΛ, Kappa Phi Lambda;
   written as escapes in the script). The panel is shrunk to 1.6 x 0.55 m, u 319.20-320.80 (centred on u 320.0),
   z 28.25-28.80, still a plain 10-tri box in `MAT_BrickRed`, so the runtime draws the glyphs. pack.json lists
   `SIGN_1` with 10 tris and the text. The `data/signs.json` style (#f4f4f2, sans-bold, raised, no background) is left
   for integrate, because that file is shared.
2. **Duct boxes (low): fixed.** Box tops lowered from `bz + 0.26` to `bz + 0.10`; `model_max_z` is now 34.22
   (was 34.38).
3. **S face / N entry level (low):** no change; stated as ASSUMED in the manifest note.
4. **Coplanar pairs (low):** no change needed.
5. **Neighbours (low):** nothing in this hero; the equipment base and the tree-clash fix are in the manifest note
   for integrate.
6. **Materials (low):** still 8; the fixes added none.

UVs: `box_uvs()` re-ran on all 16 meshes (1 unit = 1 m).

Re-run `hero.mjs verify mm_house_27591674 --accept-iou "<same waiver>"`: ok. iou_lidar_tolerant 0.6063 (waived),
roof median 0.05 m, p95 0.43 m, 0 model-only cells, targets_missed only the IoU target. `hero.mjs stats`: ok,
3,508 tris, SHADOW 68, COLLIDER 2,160 (no collapse), 8 materials. Pack (`--glass-id`): ok, 126.1 kB, 8 meshes /
8 primitives, 3,498 tris, 98 punched glass tris. Manifest: name "Margaret Morrison Apartments 131-134",
hideProcedural none, three eye-level viewpoints, six sources, floorHeight 2.7.
