# Stephen Foster Memorial (`stephen_foster_memorial`, OSM way/121051329): independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model and I changed nothing in it. The .blend was never saved. Every check
ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`, `os._exit`). Every render and both
Chrome sessions held a `render-lock.mjs` slot (`stephen_foster_memorial`), and I released it after each burst.
Plan numbers use the NOTES.md grid (TH = 14°, u ENE along Forbes, v NNW): `x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`.
Model: `STEPHEN_FOSTER_MEMORIAL` (173 mesh objects, 15,456 tris, 6 materials). University of Pittsburgh, so `cmu:false`.

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run by me into scratch JSON without the waiver so the gate shows. The numbers
  match `hero/verify.json` and `hero/stats.json`.
- A world-space audit of all 173 objects covering:
  - materials, `cm_collide`, `text` and signed volume (no closed mesh is inside out);
  - a coplanar scan: a face centre within 4 mm of another object's face, same-facing;
  - ground contact against `REF_terrain`.
- The collider proxy, built in memory with `kit/proxies.build_all` exactly as export does it (12,748 tris), used for a
  walk probe:
  - five walks up the Forbes steps (u −628.9, −626.6, −624.45, −622.3, −619.9, from v −11);
  - one into the east stage door from the yard (from u −605);
  - one into the north porch door from the Cathedral terrace (from v 50).
  - The probe steps up ≤ 0.35 m, takes the floor from a ray down onto the collider or terrain, and is blocked by
    horizontal rays at knee, waist and head height within 0.3 m.
- Lidar points (ref.json) sampled at 1 m on the auditorium roof diagonals, to explain verify's worst cells.
- WORKBENCH renders in `renders/review/`:
  - the top-down view and 8 obliques (headings 0–315°, 75 m out, z 92);
  - 6 eye-level views: front, door, east yard, north porch, west lawn, SW;
  - the same set again with backface culling on (`*_cull.png`). The streaks in those renders are Workbench stencil-shadow
    artefacts of open facade shells, not geometry. The runtime casts from the 244-tri `SHADOW_` proxy.
- Google imagery, viewed only and never saved:
  - Google 3D top-down and 8 obliques at headings 0, 45 … 315;
  - a close 3D oblique of the shrine and the auditorium W face;
  - Street View on Forbes, Sep 2026 (pano at 4294 Forbes Ave, headings 330, 346 and 350 at 35–75° FOV);
  - a user pano at Forbes / Bigelow, Sep 2019 (the SE corner and the SE tabernacle).

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof residual median 0.115, p95 0.431, bias −0.073, 0 model-only cells. Model max 24.34 vs DSM max 24.33. The IoU gate is missed: `iou_lidar_tolerant` is 0.8757 against ≥ 0.95. It is waived for tree canopy (crowns W/NW of the shrine and Forbes street trees). Verify's lidar-only samples all lie W of the shrine or in front of the lobby, which bears that out. The worst cells read 0.7–0.9 m over the model at u −631.6 / −619.2, v 13.2, at u −619.0, v 26.5 and on the NB NW hip, but they are DSM max artefacts. The 1 m point medians there are 22.3–22.9 and the model is 22.3–22.6 (|Δ| ≤ 0.25). The waiver text is stale (defect 5). |
| Massing | 4 | Google 3D confirms:<br>- the octagonal auditorium with a four-gable copper cross roof (4 ridges, 4 diagonal valleys);<br>- the 12-sided copper-roofed shrine on the W, joined by a low flat link;<br>- the green copper lobby roof projecting to Forbes and the entrance bay;<br>- the lower polygonal north (stage) block against the Cathedral terrace;<br>- the small flat-roofed annex and east-door block on the E.<br>Simplified: the north block roof. The 3D mesh reads as a low copper perimeter round a flatter centre with skylight frames. The model has a gable + hips, but the lidar medians agree to ~0.2 m, so this is acceptable. |
| Forbes (S) front | 4 | Matches the Sep 2026 Street View:<br>- two pointed doorways with red studded double doors, a 1.35 m reveal with an inner order, and a tympanum panel;<br>- crocketed gablets rising through the bay coping to the lidar tips at 10.3, three pinnacled piers and the blue plaque on the middle pier;<br>- the big blind pointed arch on the auditorium S gable and the SE/SW chamfer tabernacles with niches and pinnacles to ~21.<br>Off:<br>- the lancets on the two flanking lobby pieces, which are plain ashlar in Street View (defect 1);<br>- the gablets carry a roundel where the real ones have blind tracery panels (quatrefoils/trefoils);<br>- there are no pendant lanterns in the door arches (defect 6). |
| East side (yard) | 3 | The massing is right: the auditorium E face with its blind arch, the lobby E face, the two-storey annex outside the OSM outline, and the east stage door block. The windows are generic (NOTES says so): the annex S face shows a group of 3 narrow windows at the upper storey and a recessed blind panel below, not one window per storey (defect 7). |
| West side / shrine | 4 | Shrine: 12 faces, stepped buttresses, tall two-light lancets, parapet ring and copper pyramid with finial; the Google 3D close oblique shows dark lancets between buttresses. The auditorium W face is a large plain wall with one big blind pointed arch, as in 3D. The link has 5 casements as on the Pitt tour. |
| North side | 3 | The polygonal north end, stepped buttresses, two tiers of lancets and a great window over the porch are all assumed, since every north view is blocked by the Cathedral (NOTES says so). Google 3D shows more window rows on the NB walls, including low ones near the terrace, and a pointed window in the auditorium N gable over the NB roof (defect 8). The Cathedral terrace and lawn see this face. |
| Roofs | 4 | The cross-gable copper roof with ridge caps, valley flashings and down-slope standing seams clipped at the valleys reads like the top-down imagery, and so do the shrine's 12 hip caps, seams and finial and the copper lobby roof. The membrane roofs on the link, annex and porch are dark, as in the imagery. The parapets/copings sit 0.35–0.45 m over the eaves, consistent with the lidar edge points. |
| Entrances & street connection | 4 | Every walk reaches its door at sill level and none is blocked by a rail or lip:<br>- Forbes: 4 risers of 0.14–0.16 from the sidewalk (DEM 1.82 at v −7.95) to the 3.65 m landing at 2.45, then 6 risers of 0.15 to the 3.35 door landing. All five Forbes walks stop at v 1.3 (door plane 1.65), or at the central pier / bay face (v −0.5 / 0.0).<br>- East stage door: one 0.10 step from the yard (1.22 to 1.32).<br>- North porch: one 0.13 step from the terrace (4.65 to 4.78).<br>The Street View flights match (wide lower flight with cheek blocks and side rails, a broad landing, an upper flight between cheek walls with rails at both edges). The accessible entrance is not identified (NOTES says so). |
| Ground contact | 5 | Massing and facade stone run 1 m below the DEM (`zbot`). Door bottoms sit on their landings or thresholds: Forbes 3.35 on the stair landing, east door 1.32 on a slab over the 1.27 DEM, porch 4.78 on a slab over 4.71. Nothing floats. The ground-contact scan flagged only trims and windows that are attached to walls by design. |
| Model quality | 4 | 15,456 tris (≤ 60k), 6 materials (≤ 8), `SHADOW_` 244 / 3,000, `COLLIDER_` 12,748 / 16,000, glass naming ok (`MAT_GlassDark`), no inside-out closed mesh. The facade shells are open by design (the massing is closed). Small same-facing coplanar overlaps of the same material remain (defect 4). |
| Signs | 4 | `SIGN_1` is a `(...)` note on the blue plaque between the doors (not legible), which is correct. No carved lettering is visible on the building in Street View. The free-standing blue "Stephen Foster Memorial / 4301 Forbes Ave" Pitt sign east of the steps is for landscaping (NOTES hand-off). |

## Lidar metrics (re-run, no waiver)

`roof_residual_median_abs` 0.115, `roof_residual_p95_abs` 0.431, `roof_bias_median` −0.073, `iou_lidar_tolerant` 0.8757, `iou_lidar` 0.7923,
`iou_osm` 0.901, `cells_lidar_only_beyond_1m` 158, `cells_model_only_beyond_1m` 0, `gate_missed` [iou], `targets_missed` [iou].

## Prioritized defects

### HIGH

None. The massing, heights, main entrance and walkability are sound.

### MEDIUM

**1. The lancets on the two flanking lobby pieces of the Forbes front should be plain ashlar.**
- **Where:**
  - `F_LobbySE_S_Lancet`: `WINDOW_DETAIL`, u −617.75, v 1.4, world (−599.7, −148.1), z 4.30–6.60. Its surround is in `F_LobbySE_S_Trim` and its hole in `F_LobbySE_S_Stone`.
  - `F_LobbySW_S_Lancet`: u −631.05, v 0.4, world (−612.4, −152.3), z 4.30–6.70, with `F_LobbySW_S_Trim` / `F_LobbySW_S_Stone`.
  - Both are made by `lancet(w, w.L / 2, 4.30, 0.85, …)` in `src/facades.py` ("SW piece" / "SE piece").
- **Evidence:** the Sep 2026 Forbes pano (4294 Forbes Ave), zoomed to 35–50° FOV at headings 330 and 350.
  - East of the bay, the SE piece is unbroken ashlar from the plinth to a two-step cornice at the lobby top (~7.5). There is no opening; a shrub covers only the bottom ~1.5 m.
  - The SW piece is partly behind the street tree, but the part that is visible is plain ashlar too.
  - These are the most-seen faces of the building after the doors.
- **Fix:** drop both `lancet(...)` calls and their holes, leaving the plinth and parapet. A plain sunk panel is fine if wanted. Keep the Connick-glass lancets on the lobby W and E faces (`F_Lobby_W_Lancet0/1`, `F_LobbyE_E_Lancet0/1`). Imagery cannot confirm them from the street, but they are side faces and plausible.

### LOW

**2. (Hand-off check, not a model change) The free-standing Pitt sign and the planting beds belong to the landscape spec.**
- The model correctly leaves out the blue sign on two posts on the sidewalk east of the steps (about u −617, v −11), the
  clipped shrub beds on both sides of the steps, and the street trees.
- Confirm that the landscape area covering Forbes in front of the Cathedral lawn picks them up. Otherwise the front
  reads bare at eye level. No action in this lane.

**3. Roof "worst cells" are not a roof defect, so no change is needed.** Verify's worst cells are:
- (−607, −124) = u −619.0, v 26.5;
- (−616, −140) = u −631.6, v 13.2;
- (−604, −137) = u −619.2, v 13.2;
- (−621, −117) = u −630.9, v 36.7.

They read 0.7–0.9 m over the model only because they compare with the DSM's per-cell max. The point medians in 1 m bins
along the auditorium diagonals and the NB hip agree with the model within 0.25 m. Leave the roof planes as they are. The
export pass should quote this in NOTES so the `targets_missed` line is explained.

**4. Same-facing coplanar overlaps (same material, so they are not visible as z-fighting, but the overlapping faces are wasted).**
- `F_Aud_SE_Niche` and `F_Aud_SE_Stone`: 0.62 m² at u −616.36, v 10.71, z 17.33, world (−600.6, −138.7).
  `F_Aud_SW_Niche` and `F_Aud_SW_Stone`: 0.62 m² at u −634.59, v 10.71, z 17.33, world (−618.3, −143.1).
  - Here the niche's back or canopy face lies on the buttress front.
  - **Fix:** set the niche part 1 cm proud, or cut the buttress face behind it.
- Parapet coping caps overlap by 0.07 m² at external corners where two walls' caps meet:
  - `F_LobbySW_S/W_Stone` (u −632.5, v 0.5, z 7.77);
  - `F_LobbySE_S/E_Stone` (u −616.2, v 1.5, z 7.62);
  - `F_LobbyE_E/S_Stone` (u −616.35, v 3.8, z 9.02);
  - `F_EastDoor_E/S/N_Stone` (u −611.9, v 24.0 / 27.05, z 5.09);
  - `F_Link_S/W/N_Stone` (u −641.4, v 12.55 / 25.85, z 7.22);
  - `F_Porch_N/E/W_Stone` (u −624.8 / −629.95, v 44.1–44.2, z 8.37);
  - `F_Entrance_Trim` / `F_Entrance_Pinnacles` (u −629.6, v 0.26, z 8.29).
  - **Fix:** use `caps=(…)` so that only one wall of each corner pair caps it. This is a nit.

**5. The IoU waiver text is stale.**
- `hero/verify.json` `iou_waiver` and NOTES.md say "158 of the 163 lidar-only cells", but the current model has 158
  lidar-only cells in total. The Forbes steps and cheek walls now cover 5 former cells in front of the lobby.
- **Fix:**
  - Re-run `src/iou_cells.py -v`. Note that it uses the massing `_plan.json`, so add the stair footprint or count from verify's own grid.
  - Re-word the `--accept-iou` reason with the new numbers, e.g. "158 lidar-only cells: tree canopy W/NW of the shrine (HAG 11–19) and the Forbes street trees (v < 0), plus the low ramp wall/shrubs; 0 model-only".

**6. The Forbes doorway ornament is simpler than the real one (optional detail).**
- `F_Entrance_Trim` gablets (u −626.6 / −622.3, z 8.2–10.3): the real gablets are filled with blind tracery (a large
  trefoil/quatrefoil field each side of a central mullion), not a single roundel. A few sunk quatrefoil discs in place of
  the roundel would read closer.
- Each doorway arch has a pendant lantern hanging in the tympanum zone (about z 6.0–6.6, on the door centre lines). It is
  small, `cm_collide = 0`, and could share `MAT_DarkBronze`.
- No change to heights or depths.

**7. The east annex windows are generic.**
- `F_Annex_S_W1` / `F_Annex_S_W2` (u −612.85, v 12.7, world (−597.7, −135.9)) and the E-face pairs.
- The Forbes pano (heading 350) shows the annex S face over the SE lobby with a band of 3 narrow rectangular lights at the
  upper storey (just under the coping) and a recessed blind panel about 1.5 × 2 m lower down. It does not show one window
  per storey.
- **Fix:** on `Annex_S`, replace W2 with three 0.45 m lights at the same head and W1 with a 0.10 m sunk panel. Leave the E face as is (not seen).

**8. North elevation (assumed).**
- `F_NB_*` (polygonal north end, mid (−618.1, −111.1)): the Google 3D north oblique shows the NB walls with more rows of
  small windows, including a low row near the terrace level (~6–7). The model has only two tiers, at 8.6–11.3 and 13.0–15.8.
- The auditorium N gable (`F_Aud_N_Stone`, u −625.5, v 30.5, world (−614.3, −121.7)) shows a pointed window over the NB
  roof in the same view, about z 20.9–23.3 at the ridge line. The model has a plain gable there.
- **Fix (optional):**
  - Add a lower tier of small square-headed lights on `NB_NE/NNE/NNW/NW` (sill ≈ grade + 1.4).
  - Add a small lancet or blind pointed window in the N gable above the NB ridge (20.85). Keep it inside the gable outline.
- The north porch door stays as assumed.

## Fixes after review (export pass, 2026-12-11)

All in `src/facades.py` (re-runnable; it re-runs `massing.py` in-process and saves). Checked with Workbench renders in
`renders/fix/` (door.png, se.png, north.png).

1. **Medium, Forbes front flanking lobby pieces:** removed both `lancet()` calls on `LobbySW_S` and `LobbySE_S`. The
   walls are now plain ashlar between the plinth and the parapet. The lobby W/E face lancets stay.
2. **Low, niche overlap:** the buttress niche gablets now sit 1 cm proud of the buttress front (`d1 + 0.01`), so there
   are no coplanar faces on `F_Aud_SE/SW_Niche`. The parapet corner caps were left as they are: same material, not
   visible, and removing one cap per corner opens a 6 cm notch in the coping overhang.
3. **Low, waiver text:** recounted. Verify's grid has 158 lidar-only cells in total. `src/iou_cells.py` now adds the
   Forbes steps footprint. The new `--accept-iou` reason is in `hero/verify.json` and the manifest, and NOTES.md
   "Lidar check" is updated.
4. **Low, worst roof cells:** explained in NOTES.md (DSM per-cell max on the valleys and hips). No geometry change.
5. **Low, door gablets:** the roundel is replaced with blind tracery (`gablet(..., tracery=True)`): a central mullion
   with a quatrefoil each side and one over it. Each doorway now has a pendant lantern (`F_Entrance_Lantern0/1`,
   MAT_DarkBronze frame with a glazed body, z 6.12-6.72, rod to the arch crown, `cm_collide = 0`).
6. **Low, east annex south face:** W2 is now a band of three 0.45 m lights at the same head height (7.7), and W1 is a
   1.5 x 2.0 m blind panel with a raised 0.10 m frame and a sill, so it reads as sunk. The E face is unchanged.
7. **Low, north side:** added a low row of square-headed lights (0.70 x 1.10, sill at grade + 1.4) on the
   `NB_NE/NNE/NNW/NW` faces and a pointed lancet in the auditorium N gable (sill 21.10, crown 23.20, above the NB
   ridge at about 20.5 there).
8. **Landscape (no model change):** the Pitt sign, the shrub beds beside the steps and the street trees belong in the
   Forbes / Cathedral lawn landscape spec. They are flagged for that area's lane.

Re-run: `hero.mjs verify` passes (with the waiver): IoU tolerant 0.8757, roof median 0.115, p95 0.431, model-only 0. Stats:
16,767 triangles, 6 materials, shadow 244, collider 13,975 (no collapse). Pack: 568.1 kB, 6 meshes / 6 primitives,
16,757 tris, OK.
