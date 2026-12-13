# 214 S Craig St, former KBox (`craig_west_annex`, OSM way/543159677): independent review

Review pass 3, 2026-12-13. I did not build this model and I changed nothing in it. The .blend was never saved: every
probe and render ran in Blender `-b` from scripts with no `save_mainfile`. Scripts and output are in `renders/review/`:
- `audit.py` → `audit.txt` (`audit_raw.txt` is the full log). It covers:
  - per-object bounds in grid G, materials, `cm_collide`, `text`, and massing closure and volume;
  - coplanar same- and opposite-facing overlaps;
  - terrain around the walls, and whether the skins reach below grade;
  - the deck, the stair and the door: model and collider tops, and rays from the walk and from the deck;
  - the basement opening, a roof-top grid, and rays down at the eave and wall junctions;
  - the `SIGN_*` faces, and the in-memory `COLLIDER_CRAIG_WEST_ANNEX` built with `kit/proxies.build_all` (as
    `hero.py stats` does) and then removed.
- `probe_w.py`: rays from the W yard at the rear-wing gable windows (defect 2).
- `above.py` → `above.txt`: every lidar return inside the footprint that stands more than 0.5 m above the model roof
  (defect 1).
- `multi.py` renders in WORKBENCH with back-face culling and cavity. REF is hidden except the terrain, and the
  `craig_hall` hero is appended for context. `*_ns.png` = no context, no shadows. Views:
  - aerial: `top`, `obl000`–`obl315` (0 = from the north), `roof`, `air_nw`;
  - street, at the NOTES pano spots: `st_A`, `st_B`, `st_C`, `st_D`, `st_E`;
  - close-ups: `st_door`, `st_deck`, `st_stair`, `st_yard`, `st_gap`, `st_eave`.
- `verify.log` / `stats.log`: `hero.mjs verify` and `hero.mjs stats`, re-run. `roofcheck.log`: `src/roofcheck.py`,
  re-run. All numbers match NOTES.md exactly (`verify_facadepass.json` is the facade pass's copy).

Every render and the Chrome session held a `render-lock.mjs` slot (owner `craig_west_annex`), released afterwards.

## Identification (the workflow's open question)

This is a **separate building**. It is a 2.5-storey cedar-shake house at the NW corner of S Craig St and Winthrop St,
214 S Craig St, the former KBox karaoke bar. It is not part of Craig Hall (a separate brick and concrete block 3.5–6.5 m
north across a planted gap), of 300 S Craig (south of Winthrop St) or of the Mellon Institute. The Sep 2026 panos show
it standing and closed, with the faded "KBOX" letters still on it. The workflow's "about 20 m tall" was tree canopy:
the house's own highest return is 16.49 (the S chimney), about 10.5 m above the walk. Modelling it was right.
Manifest: `cmu:false`.

## Evidence

Google imagery was viewed only; nothing was saved or traced.
- **A**, Street View Sep 2026, pano `KVnCdWY…` (40.4459835,-79.9488494, heading 260). The whole E front:
  - the S part's white stack, a single tall curtained pane rising into a small shed dormer;
  - the KBOX letters level with the white panel;
  - the white glazed door with the narrow red leaf;
  - the 2-sash curtained gable window over the white panel;
  - the deck with the menu board and the white cabinet under it, and the stair going down to the S;
  - ivy on the NE corner, and the N-side white-trimmed window with a hood.
  All of these are in the model, in the right places.
- **B**, Street View Sep 2026, pano `olXQfjy…` (Craig / Winthrop corner, heading 270): the tan SE corner board, the
  rusticated stone base about 1.2 m high, the S gable plus the small gable dormer near the SE corner over a narrow
  stack, and the stair down the deck's S end with its rail on the E side. All match.
- **D**, user photosphere Apr 2024 (40.4458025,-79.9490992, Winthrop St, heading 15). It shows:
  - the boarded window in the rear wing;
  - the stone base with the dark basement opening under the stack E of the ridge;
  - the stack itself (a very tall single pane, white panel, lower window);
  - the small window W of the gable, under the hip eave;
  - **a tall red-brick chimney standing just W of the S gable's peak, behind its W rake**. The model does not have it
    (defect 1);
  - **a small louvred vent near the gable peak**, where the model has an attic window (defect 4).
- **E**, Street View Sep 2026, pano `bUm8Y_U…` (N of the house, heading 225): ivy over the NE corner and the E part of
  the N wall, and the N windows with a white hood E of the tree. The N chimney rises just behind the front gable. All
  match.
- Google top-down (Dec 2026): tree canopy covers the W two-thirds. The visible S gable, the SE gable dormer and the front
  gable match the massing.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Point-based roof check (re-run): 1,114 returns, median abs 0.099 m, p95 0.461, bias -0.020. By part: hips 0.107, deck 0.090, front gable 0.059, rear 0.122, S gable 0.131. `cells_model_only_beyond_1m` is 0. Following the lidar rather than the OSM ring (1 m north) is right. The verify gate fails on canopy only: 3 cells compared, 2 of them under a 27 m crown. The IoU miss (0.6763) is fully explained by `src/lidar_only.py`: 75 tree cells, 5 inside Craig Hall, 8 DSM smear, 2 branches / rails. Against it: the missing S chimney, 10 returns up to 16.49 (defect 1). |
| Massing | 4 | Hip with a flat 16.0 deck, the front and S cross gables, the 29° rear wing, the deck, two dormers. All closed and positive except `M_Main_Roof` (71 open edges, by design: convex pieces, flat soffit; it reads closed in every render). It matches B / D / E and the top-down. Against it: the S chimney is missing. The rear wing's N half is a mirrored guess under the tree (NOTES says so). |
| E front (S Craig St) | 4 | Every element in A is present and placed within about 0.15 m: the stack, the shed dormer, KBOX, the door with its red leaf, "214", the big window, the white panel, the 2-sash window, the ivy and the corner boards. Against it: the stack's upper window has a centre mullion, but A shows one tall pane (defect 6). |
| S face (Winthrop St) | 3 | Stone base height, the basement opening, both stacks, the dormer, the small W window and the rear wing's boarded window all match D / B. Against it: the gable's "attic window" is really a small vent, and the missing chimney stands right behind where that window is (defects 1, 4). |
| W (side yard) | 3 | The rear-wing gable end and the main wall above it are plausible but ASSUMED (tree). Against it: the attic window there shows the massing's shingle face instead of glass (defect 2). |
| N (gap to Craig Hall) | 4 | Ivy extent, the hooded ground window and the 2nd-floor window E of the tree match E. The W windows are assumed. |
| Roofs | 3 | Planes, eaves, rakes, dormers and the N chimney cap match the lidar to about 0.1 m, and the white fascias and rakes match A / B. The S chimney, the most prominent roof feature from Winthrop St, is missing. |
| Entrances & street | 5 | **Main door** (deck, v -1.50..-0.12, face u 6.03): rays from the deck at 0.05–1.8 m, through the model and the in-memory collider, stop at the door (u 6.03). The sill is the deck top, 7.50. **Stair**: 8 treads plus the deck, 9 risers of 0.176 m, run 0.27. The first riser is 0.17 over the walk (5.92 → 6.093). Collider tops follow (6.093, 6.268 … 7.324, 7.50), and rays +v from the corner walk at 0.1 / 0.3 / 1.0 m hit the riser faces in order. The stair foot is open to the S; its rail is on the E side only. The deck's E face (1.5 m) blocks a climb from the walk, as it should. Balusters stand free, so they stay in the collider and nobody walks off the deck. **Basement opening**: at grade, dark, closed (rays stop at its panel). |
| Ground contact | 5 | Every skin and massing base runs to Z_BASE 5.41, 0.5–1.3 m under the terrain (5.88–6.73). The stone base tops at 7.25 on the main house, and at grade + 0.4 on the rear wing where the yard is higher. Nothing floats; no door is buried. |
| Model quality (web) | 4 | 2,952 / 60k tris, SHADOW 177 / 3k, COLLIDER 2,453 / 16k (nothing boxed). 8 shared material names, glass `MAT_Glass` double-sided, detail `cm_collide = 0`, box UVs. The big coplanar overlaps in `audit.txt` are all hidden or same-colour: massing soffits at 12.82 (white on white), gable faces behind the bay / S skins, buried bottoms, back-to-back stair risers. Against it: the hidden W attic glass (defect 2), and sill tops z-fighting with the reveal bottoms (defect 5). |
| Signs | 4 | `SIGN_1` "KBOX" (1.88 × 0.90 m, 10 tris, dark panel) is where A shows it. `SIGN_2` "214" is a white plate under a red one. The style is a hand-off (signs.json is shared). |

## Lidar metrics (re-run)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 12.461 m (3 cells: 2 tree crown, 1 deck 0.15) | ≤ 0.15 ✘. Canopy; the point check gives **0.099** |
| roof_residual_p95_abs | 16.294 m | ≤ 1.0 ✘. Point check p95 **0.461** |
| iou_lidar_tolerant | 0.6763 | ≥ 0.95 gate ✘ (waiver), ≥ 0.97 target ✘ |
| iou_osm | 0.7683 | (OSM 1 m north) |
| cells_lidar_only_beyond_1m | 90 | all explained (NOTES, `src/lidar_only.py`) |
| cells_model_only_beyond_1m | 0 | 0 ✔ |

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The S chimney is missing.**
- **Evidence:**
  - Lidar (`renders/review/above.txt`, raw points): 10 returns at **z 16.04–16.49**, at u -1.72..-0.64 and v -5.49..-5.04,
    1.2–2.5 m above the S gable's W slope (roof 14.4–15.1 there).
  - World about (-302.7, 95.6).
  - Photo D: a tall red-brick chimney standing just W of the S gable peak, rising behind its W rake. It is the highest
    part of the house and reads from all of Winthrop St.
  - `roof_ns.png` / `st_D.png` show the slope bare.
- **Fix:**
  - `src/massing.py`: add `CHIM_S = dict(u0=-1.75, u1=-0.65, v0=-5.55, v1=-5.00, z1=16.45)` and build `M_Chimney_S`
    like `M_Chimney_N` (`MAT_BrickRed`, from z 13.0, buried in the roof, up to z1). Its S face at v -5.55 stays 0.15 m
    behind the S gable face (-5.70), as in D.
  - `src/facades.py`: give it the same two cap courses as the N chimney.
  - Re-run verify: `model_max_z` becomes 16.45, and the roof cells are unaffected.

**2. The rear-wing W gable's attic window shows the massing shingle face, not glass.**
- **Where:**
  - `F_W_R_skin`: window at s = S(-0.95), z 11.10–11.95, world about (-310.2, 99.3).
  - The wall line is `RWW["u0"] - 0.13` = -8.28, so the glass plane is at u **-8.31**.
  - The massing gable face of `M_RearWing_Roof` is at u **-8.35**, *outward* of the glass, so above z 10.52 it covers
    the opening.
  - `probe_w.py`: rays +u at z 11.3–11.8 hit `M_RearWing_Roof` / `MAT_WoodShingleBrown`. At z 8.5 the ground-floor
    window's glass is hit correctly.
  - `st_yard.png` shows the attic window's sash over a flat shingle panel. The W yard is open to the Winthrop sidewalk.
- **Fix (`src/facades.py`, `facade_w`):**
  - Move the W_R wall line to `RWW["u0"] - 0.18`. The skin goes to -8.43 and the glass to -8.36, in front of the massing
    face and still behind the rake board front (-8.44).
  - In `facade_s` / `facade_n`, extend the rear-wing S / N walls to match: `-0.23` → `-0.28` for S_R, and
    `w.L + 0.13 + OFF` → `w.L + 0.18 + OFF` for N_R.

**3. Process: the verify gate cannot pass as the kit stands (canopy, not the model).**
- **What happens:** `hero.mjs verify` fails `roof_residual_median_abs` on 3 cells, 2 of them under the NW crown, with no
  return below 15.6 at (-307, 104). `--accept-iou` waives only the IoU gate.
- **What still works:** export, pack and manifest do not read verify's `ok` (only `hero.mjs all` stops), so the export
  pass can run `hero.mjs export`, `pack --glass-id` and `manifest` one by one.
- **The problem:** the manifest would then record `metrics.roofMedian = 12.461`, which is misleading.
- **Recommendation for the orchestrator:**
  - Run `hero.mjs verify craig_west_annex --accept-iou "75 of 90 lidar-only cells are the NW tree crown (z to 28) over the rear wing and side yard, 5 are Craig Hall, 8 DSM smear, 2 branches/rails (src/lidar_only.py)"`.
  - Then run the three stages separately.
  - In `data/heroes/craig_west_annex.json`, set `metrics.roofMedian` to the point-check value 0.099, with
    `metrics.roofWaiver`: "verify compares only 3 flat cells, 2 under tree canopy; point check (src/roofcheck.py) 1114
    returns, median 0.099 m, p95 0.461 m".
  - Raising the model into the canopy would be wrong.

### LOW

**4. The S gable's "attic window" is a small louvred vent near the peak.**
- **Where:** `F_S_M_skin`, `window(w, S(-1.10), 0.50, 13.35, 14.05)`, world about (-302.6, 95.3). With defect 1, the
  chimney would rise right behind it.
- **Evidence:** D shows plain shakes there, and a small vent (about 0.4 × 0.5 m) just W of the ridge, about 0.5–0.9 m
  under the peak.
- **Fix:**
  - Replace it with a vent at S(-0.20), z 14.80–15.30, 0.40 wide: hole, a dark panel (`MAT_RoofShingleDark`) at
    `w.gw`, and 3–4 horizontal `MAT_TrimWhite` slats in `w.db`, with a casing.
  - No sash.

**5. Window sill tops z-fight with the reveal bottoms.**
- **Where:**
  - `casing()` / `stack()` put the sill box top at exactly `za`.
  - The skin's reveal bottom (`rect_z` at `za`, facing up, `MAT_WoodShingleBrown`) covers the same strip, w `gw..off`.
  - `audit.txt` lists 0.02–0.09 m² white / shake pairs at every window: `F_E_B_skin` 8.10 / 11.55, `F_E_S_skin` 8.25,
    `F_S_M_skin` 8.30 / 11.75 / 13.35, `F_N_M_skin` 8.20 / 11.60, `F_N_R_skin`, `F_W_R_skin`.
- **What shows:** the ground-floor sills are seen from above off the deck (eye 9.1) and flicker.
- **Fix:** raise the sill top by 1 cm (`za - 0.06 .. za + 0.01`) in both functions, or skip the reveal's bottom face
  where a sill is placed.

**6. The S-part stack windows have a centre mullion; A and D show single tall panes.**
- **Where:**
  - `stack()` uses `1 if width < 0.8 else 2` lights.
  - E_S stack (1.00 wide, v -3.85..-2.85) and the S face stack E of the ridge (0.80 wide, u 0.30..1.10) both get 2 lights.
- **Evidence:** A shows the E_S upper window as one curtained pane, and D shows the S stack's upper glass as one tall pane.
- **Fix:** give `stack()` a `lights` argument and pass 1 for both, keeping the meeting rail. The SE dormer stack (0.62)
  is already 1 light.

**7. Hand-offs and notes (not model defects; lanes cannot edit shared files).**
- `data/signs.json` (integrate):
  - `craig_west_annex.SIGN_1` `{"font": "sans-bold", "colour": "#b8323a", "align": "center"}` on the dark panel (the
    letters are faded red block caps; the "O" is a logo disc, do not model it);
  - `SIGN_2` `{"font": "sans", "colour": "#f2f2f2"}`.
- Integrate: run `tree_hero_clash.py --hero craig_west_annex`. The large NW crown (z to 28) overhangs the rear wing and
  the W half of the main roof (returns above the roof at u -9..2). Its trunk is in the W yard / N gap. Keep it and
  shrink `r` only if it sits inside a wall.
- Landscape (NOTES list, confirmed in A / B / E):
  - the clipped hedge in front of the deck;
  - the ivy and shrubs at the NE corner;
  - the flower planters on the Craig St walk N of the house;
  - the gravel side yard with the parked car;
  - the "ONE WAY" / no-parking signs at the corner.
- Manifest:
  - `"cmu": false`, name `214 S. Craig St. (former KBox)`;
  - sources: the two pennsylvasia.com articles and USGS 3DEP (NOTES);
  - a viewpoint on the Craig St walk at about G (12, -1), heading 265.

## Uncertainties (not scored as defects)

- The rear wing's N half (u -9..-4, v 0.5..4.5) is under a dense crown with no returns below 13.8. The mirrored gable
  is a reasonable guess; nothing in D or E contradicts it.
- The N-side white window with a hood just beyond the NE corner (A / E). It could be a small projecting bay rather than a
  flat window. The lidar shows no roof there (only 7.7–8.5 returns at the wall), so the flat window is acceptable.
- In D, two white horizontal panels show under the eave E of the S gable. They are probably the SE dormer's fascia and
  cheeks foreshortened, but I can't be sure from a wide-angle photosphere taken 6 m off the wall. B shows the
  dormer-and-stack arrangement that is modelled.
- The 2nd-floor window guards and curtains (A) are not modelled; that is fine at this level of detail.

## Fixes after review (export pass, 2026-12-13)

Backups before the fixes: `src/massing_preexport.py.bak`, `src/facades_preexport.py.bak`. Every fix is scripted;
`src/facades.py` (which re-runs `src/massing.py`) rebuilt the model and saved it.

| defect | severity | fix |
|---|---|---|
| S chimney missing | medium | `massing.py`: `CHIM_S = dict(u0=-1.75, u1=-0.65, v0=-5.55, v1=-5.00, z1=16.45)` and `M_Chimney_S` (`MAT_BrickRed`, from z 13.0, buried in the S gable). `facades.py`: the same two cap courses as the N chimney. `model_max_z` is now 16.45 (lidar 16.04-16.49). |
| Rear-wing W attic window showed the gable shingle | medium | `W_R` wall line moved from `RWW.u0 - 0.13` to `- 0.18` (skin -8.43, glass -8.36, outside the roof gable face at -8.35). `S_R` now starts at -0.28 and `N_R` ends at `w.L + 0.18 + OFF`. `renders/review/probe_w.py` rays at z 11.3-11.8 now hit `F_W_R_skin` / `MAT_Glass`. |
| verify can't pass | medium (process) | Ran verify with `--accept-iou`, the route the review recommended (reason: tree crown / Craig Hall / DSM smear / branches, `src/lidar_only.py`). The roof gate still fails on the 3 canopy cells (12.461). Export, pack and manifest were then run separately. The manifest sets `metrics.roofMedian` to **0.1**, from the point check, and adds `metrics.roofWaiver` with the evidence. |
| S gable "attic window" is a vent | low | Replaced with a louvred vent at u -0.40..0.00, z 14.40-14.85: a dark `MAT_RoofShingleDark` panel, 4 white slats, casing. It stays under the rake board. |
| Sill tops z-fight with the reveal bottoms | low | Sill top raised to `za + 0.01` in `casing()` and `stack()`. The re-run audit (`renders/review/audit_after_fix.txt`) has no sill/reveal coplanar pairs left: 27 -> 14 same-facing pairs, and those left are pre-existing massing-internal faces. |
| Centre mullion on the single-pane stacks | low | `stack()` now takes `lights`. The E_S stack and the S stack E of the ridge pass `lights=1`. |
| Integrate hand-offs | low | Manifest: `cmu:false`, name `214 S. Craig St. (former KBox)`, sources, 3 viewpoints (Craig St walk G(12,-1) heading 265; Craig/Winthrop corner; Winthrop S face). Still for the integrator: the `data/signs.json` styles (SIGN_1 sans-bold #b8323a centre; SIGN_2 sans #f2f2f2), `tree_hero_clash.py --hero craig_west_annex` (the NW crown over the rear wing), and the landscape items in NOTES.md. |

After the fixes:
- `hero.mjs verify --accept-iou`: `iou_lidar_tolerant` 0.6763 (waived), `cells_model_only_beyond_1m` 0, roof gate missed
  on canopy (3 cells, 12.461), log in `renders/review/verify_after_fix.log`.
- `src/roofcheck.py` point check: 1,118 returns, median |r| **0.100** m, p95 **0.460** m, bias -0.024. The S gable part
  is 0.130 / p90 0.331. Log in `renders/review/roofcheck_after_fix.log`.
- `hero.mjs stats`: 2,972 tris (2,952 after pack), SHADOW 189, COLLIDER 2,473 (no collapse), 8 materials, ok.
- Entrances unchanged: 9 risers of 0.176 m. The model and in-memory collider rays stop at the door at u 6.03.
- Pack: `public/models/craig_west_annex.glb` 116.7 kB, 8 meshes / 8 primitives, 2,952 tris, `pack.json` ok.
- Check renders (taken under the render lock): `renders/export/s_face.png` (chimney, vent, single panes) and
  `renders/export/w_yard.png` (rear-wing attic window glazed).
