# Spirit House: independent fidelity review

Reviewer pass 3, 2026-12-09. I did not build this model. I only reviewed it and changed nothing in it. Every probe and
render ran from read-only scripts in Blender `-b`, and none of them calls `save_mainfile`. Scripts in `renders/review/`:
- `rv_audit.py`, adapted from the Tech House review, writes `audit.txt`. It checks:
  - every object's bounds in grid G, its bottom against the DEM, materials, `cm_collide` and UVs
  - massing closure
  - buried or high openings
  - polygon-clipped coplanar overlaps across objects
  - a 0.25 m top-down ray grid over the roof, looking for holes
- `probe.py`: dumps the faces of any object inside a grid-G box. It also tests every `F_*_skin` outer-plane face for
  a normal pointing back into the house (`NORMAL_IN`).
- `multi.py`: WORKBENCH renders. They cover:
  - `top` and 8 obliques `obl000` … `obl315` (32 m out, 30 m up, named by the world heading the camera looks toward)
  - eye level: `n`, `n_close`, `ne`, `e`, `se`, `s`, `sw`, `w`, `nw`, `entry`
  - Street View position matches: `sv_front` (pano at local 633.9, -278.2, heading 155), `sv_e` (643.2, -273.8, 205)
    and `sv_wnw` (618.5, -290.0, 120)
  - close-ups: `chim`, `gable_n`, `gable_s`, `porch_nw`, `porch_roof`, `fire`, `dormer_w`
  - contact sheets: `obl_sheet.png`, `eye_sheet.png`, `sv_sheet.png`, `close_sheet.png` (made by `sheet.py`)

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `spirit_house`), and both slots
were released.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (+29.5°):
`u = x cos + y sin` runs ENE (toward Woodlawn), `v = −x sin + y cos` runs NNW (toward Margaret Morrison St). The model
is `SPIRIT_HOUSE` in `blender/spirit_house.blend`, built by `src/massing.py` and `src/facades.py`. It has 27 mesh
objects, 6,690 tris, 12 materials and 1 sign.

Evidence used:
- `hero.mjs verify spirit_house` and `hero.mjs stats spirit_house`, re-run. Both match the facade pass.
- `rv_audit.py` and `probe.py` (above).
- A grid-G histogram of the lidar points (`src/_pts.npy`) along the E wall, u 415.3–418.5, three z bands. I used it
  to check the fire landing and to rule out a projecting rear bay.
- Google Maps, Dec 2026. I only looked; nothing was saved or traced.
  - Street View, Nov 2024:
    - `jPGSciI0afSEwZTorInTBQ`, heading 155: the street front.
    - `NKwcz4cLRgW089cAO1-cTQ`, headings 205 and 192, zoomed to fov 32: the E elevation, fire escape, E dormer
      and chimney.
    - `Q42sH6S3jngFxR6rpJdlMg`, heading 125: the porch from the WNW, the W strip and the rear half of the W wall.
  - Satellite and 3D top-down at 45 m: the gable along v with the red porch roof at the NNW end, the white
    chimney cap on the E side toward the front, the E dormer at the front and the W dormer at the rear.
  - I could not get the 3D view to tilt in this session, so I have no oblique 3D views of my own. For massing I rely
    on the top-down, the three Street View panos, the lidar, and the builder's eight 3D obliques (NOTES.md).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | The builder's raw-point roof check (NOTES.md: n 2022, median \|r\| 0.046 m, p95 0.209 m) matches the lidar. The ridge is 29.95 against ridge points at p95 29.95, and the chimney cap is 30.05 against a p50 of 30.04. `cells_model_only_beyond_1m` is 0. Wall planes sit on the wall-face returns: E 415.45–415.75, W 407.5–407.7, S −583.8. I projected the plan into the street pano by hand (camera at u 414.8, v −554.2): the porch-roof ends and both wall corners land within about 0.3 m of where they are in the photo. The E porch-roof end sits about 0.8 m inside the E wall corner, and the W end lines up with the W wall corner, as in the photo. |
| Massing | 4 | All the volumes come from RANSAC planes: the 42° front-gable main block, the two shed wall dormers (E at the front, W at the rear, which the top-down confirms), the brick stack through the E dormer, the two-storey open porch frame and the red porch roof falling to the street. The E-wall histogram shows no projecting rear bay. Under the fire landing there are only returns at u 415.8–416.3, i.e. the landing itself. One point off because two parts are inferred: the porch's W edge, which is under canopy, and the rear, which is never seen. |
| Street (N) front | 5 | Matches pano `jPGS…` closely: <br>• grey shingle gable with a centred triple attic window, small eave returns and a vent <br>• porch roof with a deep grey fascia and a ceiling light <br>• upper porch: one wide railed opening, two openings in the back wall <br>• loggia: two round brick arches on a wide centre pier, black rails, a door behind the E arch and a window behind the W arch <br>• plinth with a raised panel frame, the dark "Spirit House" plaque just W of centre, and a small FDC sign to its E <br>• E strip: A/C units on both floors <br>• concrete entry stair with pipe rails on the E. |
| E elevation | 4 | Pano `NKwc…` at heading 192 matches: <br>• three window bays per floor, the front one large with A/C units on both floors <br>• a glass-block basement window <br>• grey eave frieze and downspout <br>• siding dormer with one window each side of the brick stack, light cap <br>• the porch's E side: arch below, railed opening above <br>• fire stair running from a second-floor landing down to the rear yard. <br>One point off: the two openings on the fire landing are in the wrong order (defect 1). |
| W elevation | 4 | Pano `Q42s…` matches the porch's W side (one railed arch below, a railed opening above, a basement door under a small hood) and the W strip (one window per floor, A/C on the 1st floor). It also confirms that the front half of the W wall is blank. Through the trees it shows sashes in the rear half: two on the 1st floor and one on the 2nd. That fits the assumed windows at v −578.1 and −581.3. The W dormer cannot be seen, so its mirrored windows are an assumption. |
| S (rear) gable | 3 | Never seen at eye level. The paired windows on the 1st and 2nd floors and the attic pair in a siding gable are a reasonable reading of the 3D obliques the builder cites. Because they are assumed, this row cannot score higher. |
| Roofs | 5 | Shingle main roof with verge slabs and rake boards, both dormer roofs, the red porch membrane, and the stack with a light cap. The 0.25 m top-down ray grid over the house finds **0 holes**. First hits: shingle 1,881, red membrane 253, steel 107, grey trim 115, concrete 105, cast stone 20, white 5. In `chim.png` the dark patch on the E dormer roof is the stack's shadow, not geometry. |
| Ground contact | 5 | Skins and massing are buried 0.9–4.5 m. The rear grade is 20.2 and the base is 16.23, as noted. `F_Porch` sits −0.35 m, `F_Entry` −0.3 m and the fire stair −0.1 m against the DEM. The audit finds no buried glass or door. The basement door in the porch's W side sits on grade. The only `HIGHSILL` hits are ordinary upper-floor windows and the basement-exposed street front: 1st-floor sills 20.05 over a front grade of about 17.1. |
| Model quality (web) | 4 | `hero.mjs stats` passes on every check: <br>• 6,690 of 60k tris <br>• glass naming ok (`MAT_GlassDark` is the only material that is not back-face culled) <br>• `SIGN_1`: 12 tris, `text` = "Spirit House" <br>• SHADOW 176 of 3,000, COLLIDER 5,102 of 16,000. <br>All 15 massing volumes are closed: 0 non-manifold edges, positive volume. `NORMAL_IN_TOTAL` is 0 and every mesh has UVs. `F_Trim_detail` and `F_FireStair_detail` have `cm_collide = 0`. There are 12 materials; the pack regroups them to ≤ 8 meshes. One point off for a few small coplanar slivers (defects 2–3). |

## Lidar metrics

`hero.mjs verify spirit_house`, re-run 2026-12-09, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.169 m (13 cells) | ≤ 0.3 gate ✔, ≤ 0.15 target ✘ (see below) |
| roof_residual_p95_abs | 0.425 m | ≤ 1.0 ✔ |
| iou_lidar (raw) | 0.4249 | |
| iou_lidar_tolerant | **0.5751** | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.6446 | (the OSM outline is 3.4 m off toward the street and rotated 4.5°; NOTES.md) |
| cells lidar-only > 1 m | 147 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 30.06 / 35.17 | the DSM max is canopy |

**Median residual target miss (0.169 > 0.15).** The DSM check compares only 13 cells, all near the ridge and the
dormers. Every one has a negative bias (−0.169). The 1 m max-surface DSM picks the highest return in each cell. On a
15–42° slope that lands above the cell centre, so the model reads low even when it is right. The raw-point check is
the real test, and it is well inside target: 2,022 returns, median |r| 0.046 m, p95 0.209 m, bias +0.015. I accept
this miss.

**IoU gate miss.** The builder's `src/audit.py` classifies the 147 lidar-only cells as:
- 93 multi-return tree crowns: the W canopy over the porch corner and W dormer, and the S/SE yard trees
- 31 single-return or flat crown tops, including the small tree in front of the porch and the SW yard tree
- 19 low clutter cells: shrubs on the front bank, parked cars, the fire stair
- 4 cells inside the Woodlawn outline

My own E-wall histogram finds no unmodelled structure, and every neighbouring OSM building is ≥ 6.3 m from the model
(nearest: Woodlawn and way/544174118 behind). **The waiver is fair.** Suggested reason for the export lane:
"House under W and S tree canopy: 147 lidar-only cells = 93 multi-return crowns, 31 single-return / flat crown tops,
19 low clutter (front-bank shrubs, parked cars, fire stair), 4 in the Woodlawn outline; 0 model-only cells; raw-point
roof check n 2022, median |r| 0.046 m, p95 0.209 m".

`hideProcedural`: none needed. No other OSM building overlaps the model.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. Fire-escape landing: the two openings are swapped.**
- **Where:** `F_E_skin` (`SPIRIT_HOUSE_FACADE_E`), face u 415.615, at the steel landing (z 23.05):
  - a window at v −578.35 (−578.725..−577.975, z 23.90–25.25), at the **front** end of the landing
  - the fire-escape door (`MAT_DarkBronze`) at v −580.40 (−580.85..−579.95, z 23.10–25.20), at the **rear** end, with
    its glass lite in `F_Trim_detail` (z 24.45–25.00)
- **What the photo shows:** pano `NKwcz4cLRgW089cAO1-cTQ` at heading 192 is the clearest view of this wall. The
  **front** end of the landing has a dark door, beside the first-floor light fixture. The **rear** end has a tall
  white-framed glazed opening, a French door or a wide window, that reaches down to about the landing deck, with a
  1st-floor window below it. The model has them the other way round. Both renders that match the photos (`sv_e`,
  `e`, `fire`) show it.
- **Fix:** in `facades.py`, put the door at v ≈ −578.35 and a white-framed opening at v ≈ −580.40. Make that opening
  about 1.1 m wide with a sill at about 23.15 (landing level) and a head at 25.25, glazed in `MAT_GlassDark` with
  `MAT_WhiteMetal` frames. Move the door's glass lite with it, and keep the 1st-floor window under the rear opening.
  The landing (lidar u 415.8–416.3, v −581..−577) already spans both, so it does not change.

### LOW

**2. Door thresholds: brick against concrete z-fight on both porch floors.**
- **Where:** the N-skin door reveal floors are `F_N_skin` `MAT_BrickBuff`, +Z at z 19.57 (loggia door) and 23.27
  (upper door), u 412.375..413.325, v −570.40..−570.28. Both are coplanar with the `F_Porch` `MAT_Concrete` floors,
  which run to v −570.39. The overlap is about 0.10 m² at each door: a flickering strip at both porch doors, seen from
  the loggia and from the entry landing.
- **Fix:** stop the porch floors at v −570.28 (the skin face), or drop the reveal floor 0.01 m.

**3. Small coplanar slivers in the porch frame and the door lites.**
- **Where:**
  - `F_Porch` `MAT_Concrete` slab edges are flush with the pier faces of `M_Porch_Pier_0` and `M_Porch_Pier_1`
    (u 409.25 / 413.93, v −567.95, z about 22.8; 6 faces, about 0.013 m² each). They show as concrete and brick
    flicker at the deck edge on the front piers.
  - Door glass lites in `F_Trim_detail` stand only 0.008 m in front of the door slabs (e.g. at u 415.615–415.623,
    v −580.7..−580.1). Expect flicker at distance on the iGPU depth buffer.
- **Fix:** inset the deck slab 0.01 m behind the pier faces. Move door lites 0.02 m proud, or make them the only face
  and cut them out of the slab.

**4. Legible FDC sign not carried as a sign.**
- **Where:** the small white panel on the plinth front, E of `SIGN_1`, in `F_Trim_detail`.
- **What the photo shows:** the front pano shows red "FDC" lettering on a white plate. NOTES.md says the panel has
  no legible text, but this wording is legible.
- **Fix:** optional. Make it a `SIGN_2` box panel (≤ 48 tris) with `text` = "FDC", plus a `data/signs.json` style
  (red on white) at integrate time.

**5. Assumed elevations (S gable, W dormer, W rear windows): record them as assumptions.**
- **Where:** `F_S_skin`, `F_DormerW_skin`, and the W-wall windows at v −578.1 and −581.3.
- **Fix:** no model change. Put "rear (S) gable and W dormer window layout assumed; not visible from any public
  street-level view" in the manifest `note`.

## Things checked and found correct

- **Porch geometry against the street pano:** the arch count and spring line, the E side arch as the entrance from
  the E landing, the plaque position, the upper opening head, and the porch-roof extent (see "Scale & placement").
- **E dormer front cheek:** it is flush with the street gable in siding, as the pano shows (a dark strip at the
  upper left of the gable).
- **Chimney:** it rises from the eave up the E dormer face, between the two dormer windows, with a light cap. It is
  0.1 m over the ridge and about 1.2 m over the dormer roof at the face. The pano and the white cap in the top-down
  agree.
- **Fire stair:** it runs from the landing S down to the rear yard. It is non-colliding (`cm_collide = 0` on
  `F_FireStair_detail`) and sits 0.1 m into the DEM.
- **Attic triple window:** the audit flagged it as coplanar. Probing shows the white frame's front faces are at
  v −570.335, 0.05 m in front of the glass, so only the back faces are coplanar and they are culled. Not a defect.
- **Inward-face scan:** the 37 hits in `audit.txt` come from the heuristic's two-centre split at v −570.4, which
  catches porch-side faces and the step risers. `probe.py`'s plane-aware `NORMAL_IN` check finds 0.

## Fixes after review (export pass, 2026-12-09)

All fixes are in `src/facades.py`, which is still re-runnable. The version from before these fixes is saved as `src/facades_preexport.py.bak`.
The massing did not change, so the lidar fit is the same as before.

1. **Fire-escape openings swapped (medium): fixed.** The `door()` (DarkBronze, 0.90 m, sill FIRE_Z + 0.05) now sits
   at v -578.35, the front end of the landing. At v -580.40 there is a 1.10 m white-framed two-light glazed opening
   (`sash(..., FIRE_Z + 0.10, 25.25, sill=False, lights=2)`, MAT_GlassDark with MAT_WhiteMetal frames). The
   1st-floor window under it is kept. The door's glass lite moves with the door.
2. **Threshold z-fight (low): fixed.** Both porch floors now start at v = V1 + OFF + 0.01 (-570.27), in front of the
   N skin, so they no longer overlap the brick reveal floors at z 19.57 and 23.27.
3. **Coplanar slivers (low): fixed.** The porch floor slabs are inset 0.04 m from the front and side pier faces (was
   0.01). The door glass lites (`door()`, all doors) now stand at GW + 0.02..0.03, 0.02 m in front of the door slab.
   Re-running `renders/review/rv_audit.py` no longer reports any `F_Porch` MAT_Concrete coplanar pairs, and none at
   the thresholds. COPLANAR groups went from 24 to 21. The ones left are the back-face and massing-internal cases
   that the review already cleared.
4. **FDC plate (low): done.** The white plate is now `SIGN_2` (12-tri box, MAT_WhiteMetal, `cm_collide = 0`) with
   `text = "FDC"`. **Integrate step:** the default hero text style is light letters with no background, so the
   letters will barely show on this white plate. Add this to `data/signs.json` (a shared file, so this lane does not
   edit it):
   `"spirit_house": { "SIGN_2": { "text": "FDC", "style": { "font": "sans-bold", "colour": "#c8102e", "background": "#f4f4f2", "align": "center" }, "source": "Street View, Margaret Morrison St, Nov 2024: red FDC on a white plate, plinth front" } }`.
5. **Assumed elevations (low): recorded** in the manifest `note` (S gable, W dormer, W rear windows).

**After the fixes:** `hero.mjs verify --accept-iou "<reason above>"` gives ok: true, iou_lidar_tolerant 0.5751
(waived), roof median 0.169 / p95 0.425, 0 model-only cells. Targets missed: IoU (canopy) and roof median (the 1 m
grid bias on steep slopes; the raw-point check gives 0.046 m). `hero.mjs stats` passes: 6,702 tris, SHADOW 176,
COLLIDER 5,128 (not collapsed), SIGN_1 and SIGN_2. Pack: 247.7 kB, 8 meshes / 11 primitives, 6,678 visual tris,
glass ids 94 punched / 0 open, ok: true.
