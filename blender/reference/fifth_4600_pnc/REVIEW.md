# PNC Bank, 4600 Fifth Avenue (`fifth_4600_pnc`, OSM way/34264357): independent review

Review pass 3, 2026-12-13. I did not build this model and I changed nothing in it. The .blend was never saved: every
probe and render ran in Blender `-b` from scripts with no `save_mainfile`. Scripts and output are in `renders/review/`:
- `audit.py` → `audit.txt`. It covers:
  - per-object bounds in grid G, materials, `cm_collide`, `text`, and massing closure and volume;
  - coplanar same- and opposite-facing overlaps inside the model;
  - rays into the four roof corners and along the west pier band at Z 12.5–13.7 (the zone between the girder top 12.97
    and the slab soffit 13.55);
  - `REF_terrain` over the whole footprint, column feet against the terrain;
  - the main door (Fifth Ave), the lot door (Henry St), the W covered walk and the undercroft: collider tops and rays
    from the sidewalk, then the same through `COLLIDER_FIFTH_4600_PNC`, built in memory with `kit/proxies.build_all`
    (as `hero.py stats` does) and removed;
  - headroom over the walks and the lot, the `SIGN_*` faces, the dark-panel bays of `F_Hall_N`.
- `multi.py` renders in WORKBENCH (back-face culling, cavity, shadows). REF is hidden except the terrain, and the
  `fairfax_apartments` and `rand_building` heroes are appended for context. Views:
  - aerial: `top`, `obl000`–`obl315` (0 = from the north), `air_sw`, `air_se`, `air_ne`, `air_nw`, `roof`, `roof_well`;
  - street, at the NOTES pano spots: `st_craig` (S Craig head-on), `st_nw`, `st_henry`, `st_fifth`, `st_sw`; plus
    `st_corner_nw`, `st_corner_sw` (roof corners), `st_door`, `st_walk` (down the covered walk), `st_atm`, `st_lot`,
    `st_soffit`, `st_east`, `st_east_n` (the gap to Fairfax).
- `verify.log` / `stats.log`: `hero.mjs verify` and `hero.mjs stats`, re-run. The numbers match NOTES.md exactly
  (`verify_facadepass.json` is the facade pass's copy).

Every render and the Chrome session held a `render-lock.mjs` slot (owner `fifth_4600_pnc`), released afterwards.

Frame: grid G from NOTES.md, O = (-279.23, 160.42), TH 5.5°. Roof W 1.55, E 24.85, S -1.35, N 43.85; glass hall u 4.40–22.60,
v 19.30–41.60. `FIFTH_4600_PNC` has 39 mesh objects, 3,254 tris, 8 materials and four signs.

Evidence. Google imagery was viewed only; nothing was saved or traced:
- Street View Sep 2026, pano `cNJwnGx…` (S Craig St, head-on to the SW column, u about -12, v 7). **The box sign on the
  west girder is clearly legible: "PNC BANK" in white with the PNC mark (orange disc), on a blue face with a thin orange
  curved base line.** Scaled from the 0.70 m column under it (68 px) and the 1.965 m pier pitch (183 px): about
  **3.4 m wide × 1.15 m tall**, centred on the column, its bottom about 0.4 m above the girder soffit and its top level
  with the girder top. Piers about 0.37 m wide.
- Street View Sep 2026, pano `fLDdWgq…` (SW corner, Henry / S Craig, heading 35): the SW and SE girder ends with their
  2 × 5 anchor plates. **Above each girder end the corner is solid concrete up to the slab edge**; the first void of
  the pier band starts about a pier's width in from the corner. The same holds at the NW corner (pano `o4szDmr…`, Nov
  2024) and the NE corner (pano `0bbbyNV…`, Nov 2020).
- Street View Sep 2026, pano `9fhoiEG…` (Fifth Ave head-on, heading 175; Fairfax on the left = east). 11 bays, the glass
  double door in bay 5 with "4600" above it, the transom, **the dark solid bay with the walk-up ATM at the right-hand
  (WEST, NW) end**. The Nov 2020 pano `0bbbyNV…` from the NE shows the same: the dark ATM bay next to the PNC pylon at the
  NW end, glass at the NE end. A band of light-grey panels / counters fills the lowest ~1.1 m of every glass bay.
- Street View Nov 2024 pano `o4szDmr…` (NW corner): two blue walk-up ATMs in the W glass near the north end, as built.
  The north W column (v 32) is behind the utility pole, so still unverified.
- Google Maps top-down (Dec 2026): dark membrane, light coping, the light penthouse and units at about u 6–19, v 20–25.5,
  which matches the massing.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median abs 0.02 m, p95 0.06 m, bias -0.02, 0 model-only cells, model max 16.03 against DSM 16.07. The five worst cells (0.28–0.31 m under) are at world (-273..-269, 185), G about (10.5, 23.7), just south of `M_Penthouse_Hi` (v 24.00–25.15). A 1 m max-surface DSM cell straddling the strip edge explains this, so it is not a defect. The IoU gate miss (0.8285) is explained cell by cell in NOTES (`src/lidar_only.py`): street trees, the bus shelter, wires, poles, the PNC pylon and the east canopy, all of which I saw in the panos. Masked IoU 0.991. Following the lidar, not the OSM ring (1.5 m W / 1 m N), is right. **The waiver is justified.** |
| Massing | 4 | One long-span slab on two edge girders and four columns, the glass hall set back under the north 60 %, the open undercroft, the penthouse and the sunken well, all matching the panos and the top-down. All 21 massing solids are closed with positive volume. Against it: the open corners above the girder ends (defect 1). The north column pair is still a mirrored guess (NOTES says so; the utility pole hides v 32 in every W view). |
| West front (S Craig St) | 3 | Pier band (23 ribs, 0.42 m at 1.965 m) and girder depth match the head-on pano, as do the SW column at v 10.5, the hall glass from v 19.3, 13 bays, and the two blue ATMs in bays 1–2 from the north. Against it: the main PNC BANK box sign is a 1.3 m wide panel carrying a `(...)` note, where the real one is a 3.4 m "PNC BANK" sign (defect 2), and the corner slots (defect 1). |
| North front (Fifth Ave) | 3 | 11 bays, centred glass double door, "4600", transom at about 2.8 m, the thin slab edge and the girder ends with plates all match. Against it: the dark ATM bay is at the wrong end (defect 3). The light lower panel band is missing (defect 5). |
| South / undercroft (Henry St) | 4 | Open undercroft the full width, white coffered soffit with downlights, both south columns, the hall's S glass with the centred pair of dark lot doors, as in pano `3iSTY…`. The rail, wall and ramp are landscape hand-offs. |
| East (gap to Fairfax) | 4 | Girder and pier band as on the W, with the hall's E glass behind; the 2020 NE pano agrees as far as it goes. Unseen detail is plausibly inferred. |
| Roofs | 4 | Flat membrane at 13.80 (level to 6 cm), coping ring, penthouse with coping and the louvred higher strip, the sunken well with lining and three units plus a duct. This matches the top-down layout. The units are plain boxes, which is enough at this height. |
| Entrances & street | 5 | **Main door** (N, bay 5, u 12.67–14.33): the threshold plate top is 7.793 against plaza 7.77–7.78, a 2 cm lip. Rays from the plaza at 0.1–2.0 m, through the model and the in-memory collider, stop at the door glass (v 41.60 / 41.67). **Lot door** (S): sill 7.458 against lot 7.43–7.45. Collider rays stop at the threshold front (v 19.0, 3 cm riser) or the door (v 19.25–19.30). **Walk-up ATMs**: blue surrounds 0.32 m proud of the W glass, reached from the covered walk (rays stop at u 4.08). The covered walk has 6.0 m clear headroom, and the undercroft is open from Henry St straight to the hall's S wall (no collider in the way). Nothing blocks a door, and there are no steps. The accessible ramp is landscape (NOTES). |
| Ground contact | 5 | Every column, base course, ATM and hall wall starts at Z_BASE 6.25, buried 0.4–1.5 m under the terrain (6.55–7.80). The base course stops 0.22 m over the paving bay by bay, and door sills sit 2 cm over grade. Nothing floats; no door is buried. |
| Model quality (web) | 4 | 3,254 / 60k tris, SHADOW 252 / 3k, COLLIDER 1,342 / 16k (nothing boxed). Glass is `MAT_GlassDark`, double-sided. Shared material names, detail is `cm_collide = 0`, there are no zero-area faces, and box UVs are on every mesh. The coplanar overlaps in `audit.txt` are all buried (hall split faces, the hall tops under the slab soffit, the duct / unit against the well lining, the coping bottoms on the membrane); none is visible. Against it: the edge beams are open tubes at their ends (defect 1), and the sign panels sit only 4–6 mm off their backing (defect 4). |
| Signs | 2 | `SIGN_2` / `SIGN_3` "PNC BANK" on the ATM headers and `SIGN_4` "4600" are right. But the building's main identifier, `SIGN_1`, is a `(...)` note on an undersized panel, although the wording is legible in the Sep 2026 pano (defect 2). |

## Lidar metrics (re-run)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.02 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.06 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | 0.8285 | ≥ 0.95 gate ✘ (waiver), ≥ 0.97 target ✘ |
| iou_osm | 0.8546 | |
| cells_lidar_only_beyond_1m | 232 | explained in NOTES (trees, bus shelter, wires, poles, pylon, east canopy) |
| cells_model_only_beyond_1m | 0 | 0 ✔ |

The export pass needs `--accept-iou` with the NOTES reason (masked tolerant IoU 0.991).

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The four roof corners are open above the girder ends, and the N / S edge beams are open-ended tubes.**
- **Where:** `S_Ribs_EdgeBeams`.
  - The edge beams span only u 2.35..24.05 (between the girders), are built with faces `"SND"` (no W / E end faces), and
    the first / last ribs are at v -0.54 and 42.90.
  - So over each girder end (u 1.55..2.35 and 24.05..24.85) there is nothing between the girder top 12.97 and the slab
    soffit 13.55, from the end face (v -1.35 / 43.85) back to the first rib (v -0.75 / 43.11).
  - World around SW (-277.2, 159.6), NW (-281.5, 203.9), SE (-254.8, 161.8), NE (-259.1, 206.1).
- **Audit:**
  - "CORNER VOIDS": rays from the S at u 1.95 / 24.45, Z 13.1–13.45, pass the end face and hit the first rib at v -0.54.
  - Rays from the W at v -0.9 and 43.4 hit nothing at all: the whole 23 m width is see-through.
  - "WEST BAND": v -1.3, -1.0, -0.6, 43.3 and 43.7 return None.
- **What shows:** `st_corner_sw.png` / `st_corner_nw.png` / `st_sw.png` show a 0.8 × 0.58 m dark notch above each anchor-plate
  face and a slot through the band at both ends of each long elevation. In panos `fLDdWgq…`, `o4szDmr…` and `0bbbyNV…`
  every corner is solid concrete from the girder soffit to the slab edge.
- **Fix (`src/facades.py`, STRUCTURE section):** add four concrete end blocks over the girder ends, from the end face to
  the first / last rib, Z GIRDER_TOP..SLAB_BOT:
  - `gbox(ST, u0, u1, SOUTH, RIBS[0] - RIB_W/2, GIRDER_TOP, SLAB_BOT, CONC, "WESN")` for (u0, u1) = (WEST, WEST + GIRDER_W) and
    (EAST - GIRDER_W, EAST);
  - the same with v from `RIBS[-1] + RIB_W/2` to NORTH.
  - Give the inner face (toward the undercroft) `fm={"E": WHITE}` on the W pair and `{"W": WHITE}` on the E pair if you want it painted.
  - The edge beams then butt into these blocks and their open ends are closed; still add `"WE"` end faces to the edge-beam
    `gbox` so no tube is left anywhere.
  - Re-run verify (roof cells unaffected).

**2. `SIGN_1`, the main "PNC BANK" box sign on the west girder, is undersized and carries a note instead of its wording.**
- **Where:**
  - `F_W_boxsign` / `SIGN_1`: v 9.85..11.15 (1.3 m), Z 11.62..12.86, orange strip Z 11.62..11.90.
  - `text = "(PNC box sign: … not legible …)"`.
  - World around (-278.9, 171.0).
- **Evidence:** pano `cNJwnGx…` (Sep 2026, head-on from the S Craig St walk at the SW column) reads clearly
  **"PNC BANK"**, white letters and the PNC mark on blue, with a thin orange curved line along the bottom. It is about
  **3.4 m wide × 1.15 m tall**, centred on the SW column (v 10.5). Its bottom is about 0.4 m over the girder soffit (Z ≈ 11.85)
  and its top about level with the girder top (Z ≈ 12.97). This is the sign every Craig St visitor sees.
- **Fix (`src/facades.py`, SIGN_1 block):**
  - `SV0, SV1 = 8.80, 12.20`; `SZ0, SZ1 = 11.85, 12.97`.
  - Make the orange strip a thin base line, `SZO = SZ0 + 0.07`.
  - Keep the 0.15 m stand-off.
  - `SIGN_1["text"] = "PNC BANK"`, its panel from `SZO + 0.02` to `SZ1 - 0.04`, 0.012 m proud of the box face (see defect 4).
  - Hand-off for `data/signs.json` (integrate): `fifth_4600_pnc.SIGN_1` `{"font": "sans-bold", "colour": "#ffffff",
    "background": "#0b3c7a", "align": "center"}`. Do not draw the logo as geometry.

**3. The dark solid bay with the Fifth Ave ATM is mirrored: it is modelled at the NE end, but it is at the NW end.**
- **Where:**
  - `F_Hall_N`: the dark panel at u 20.98..22.57, Z 7.68..10.55 ("N FACE" in `audit.txt`).
  - In `F_Hall_N_detail`, the ATM screen and shelf in the same bay.
  - World around (-261.5, 203.9).
  - `curtain_wall(WN, …, solid=(0,))`, and the N wall runs from (hu1, hv1) to (hu0, hv1), so bay 0 is the **east** end.
- **Evidence:**
  - In pano `9fhoiEG…` (Sep 2026, heading 175, Fairfax on the left = east), the dark bay with the ATM is the right-hand
    (west) end bay, and the left (east) end bay is glass.
  - The Nov 2020 NE pano `0bbbyNV…` agrees: glass at the NE corner, the dark ATM bay at the NW end beside the pylon.
  - `st_fifth.png` shows it on the left.
- **Fix:** `solid=(10,)` and compute `_a, _b = bay(WN, 10)` for the ATM screen / shelf. That is u 4.40..6.05, world around
  (-278.0, 202.3). This puts the Fifth Ave ATM on the same corner as the two S Craig St ATMs, which is how the bank is laid out.

### LOW

**4. The sign panels sit only 4–6 mm off their backing.**
- **Where:**
  - `SIGN_2` / `SIGN_3` at w 0.324 against the ATM surround front at w 0.32. The audit lists `SIGN_2` / `F_Hall_W` as a
    same-facing coplanar pair (0.40 m²).
  - `SIGN_1` 4 mm off `F_W_boxsign`.
  - `SIGN_4` 6 mm off the door-bay glass at v 41.60.
- **What happens:** the text decal itself uses polygon offset, but at 80–150 m the depth buffer resolves 4–6 mm poorly,
  so the panel can flicker against its backing. For the blue-on-blue panels it is harmless; for `SIGN_4` (glass on glass)
  it shows as shimmer.
- **Fix:** stand the panels 0.012–0.015 m proud (forbes_craig used 2 cm).

**5. The light lower panel band of the hall glazing is missing.**
- **Evidence:** in both Fifth Ave panos (2020, 2026) and the NW pano, every glass bay of the N and W faces shows
  light-grey panels / counters over its lowest ~1.1 m. The model's glass is uniformly dark, so the N front reads darker
  and heavier than the real one.
- **Fix (optional):** in `curtain_wall`, add for N and W bays (not door, ATM or solid bays) a flush light panel from the
  base course top to about grade + 1.15 m, 5 mm proud of the glass with a 0.04 m mullion-coloured rail on top.
  - Use a new `MAT_PanelLight` (0.78, 0.79, 0.79). NOTES' "8 materials, the pack limit" is a misreading: the pack limit is
    8 *meshes*. Materials are one primitive each and are never merged; forbes_craig_apartments ships 14.
  - Or reuse `MAT_TrimWhite`.

**6. Hand-offs and notes (not model defects; lanes cannot edit shared files).**
- `data/signs.json` (integrate): `SIGN_1` style as in defect 2. `SIGN_2` / `SIGN_3` `{"font": "sans-bold", "colour": "#ffffff",
  "align": "center"}`, and `SIGN_4` `{"font": "sans", "colour": "#f2f2f2"}`, as NOTES suggests.
- Integrate: `tree_hero_clash.py --hero fifth_4600_pnc`. The S Craig St street trees stand 1–3 m off the W roof edge
  (crowns at u -1..-3 reach over the slab), and a Fifth Ave tree is near the NE.
- Landscape (NOTES list, confirmed in the panos):
  - the accessible ramp with handrails and the orange / blue bollards at the hall's S end;
  - the blue accessible-parking hatching;
  - the Henry St rail with its drive gap and the buff wall on the E edge of the lot;
  - the PNC BANK pole sign at the NW plaza corner, and the PNC blade pylon and wayfinding post in the Fifth Ave plaza;
  - the bus shelter, the yellow benches, the "OAKLAND" banners and the street trees on S Craig St.
- Manifest: `"cmu": false`.

## Uncertainties (not scored as defects)

- **The north column pair (v 32):** every W view of it is blocked by the utility pole. In the 2020 NE pano, a light
  column stands on the E girder line roughly where E2 (v 32) or E1 (v 10.5) would be, so I cannot tell which. Keep the
  mirrored guess.
- The hall's E face and the east canopy (blue, u 24.85–28.4, v 23.9–26.8): the 2020 NE pano shows a blue awning in the gap
  that looks like Fairfax's side entrance. Leaving it out is right.
- The hall floor level is not seen. The transom is level and the sills follow the plaza / lot, which fits every view.

## Fixes after review (export pass, 2026-12-13)

All in `src/facades.py` (re-runnable; the pre-fix copy is `src/facades_preexport.py.bak`). Check script and output:
`renders/fix/check_fixes.py` → `renders/fix/check_fixes.txt` (headless, no save).

1. **Open roof corners (medium), fixed.** Four concrete end blocks over the girder ends, from the end faces to the first /
   last rib (v -1.35..-0.55 and 43.11..43.85), Z 12.98..13.55, faces W/E/S/N, inner face MAT_TrimWhite. The N / S edge
   beams now have W / E end faces too. Rays from the W at v -1.3, -0.9, -0.6, 43.4, 43.7 and Z 13.1-13.45 all stop at the
   west face (u 1.55); rays from the S at u 1.95 / 24.45 stop at the end face (v -1.35).
2. **SIGN_1 (medium), fixed.** The box sign is v 8.80..12.20 (3.4 m), Z 11.85..12.97, 0.15 m stand-off, centred on the SW
   column, with a 7 cm orange base line. `SIGN_1` text "PNC BANK", panel v 8.84..12.16, Z 11.94..12.93, 12 mm proud of the
   box face. Hand-off for `data/signs.json`: `{font sans-bold, colour #ffffff, background #0b3c7a, align center}`.
3. **Mirrored ATM bay (medium), fixed.** `solid=(10,)` and the ATM screen / shelf in `bay(WN, 10)`: the dark panel now
   spans u 4.44..6.02 (NW end), and the NE end bay is glass.
4. **Sign stand-off (low), fixed.** SIGN_2 / SIGN_3 at w 0.335 (15 mm off the ATM surround), SIGN_4 at w 0.015 (15 mm off
   the door glass), SIGN_1 and the orange line 12 mm off the box face.
5. **Light lower panel band (low), fixed.** In the N and W glass bays (not the door, solid or ATM bays), a MAT_TrimWhite
   panel 5 mm proud of the glass from the base-course top to grade + 1.15 m, with a 4 cm dark rail on top (TRIM_DETAIL,
   no collision). NOTES' "8 materials, the pack limit" is corrected; no new material was needed.
6. Hand-offs unchanged (signs.json styles, tree_hero_clash, landscape list, `cmu: false` is set in the manifest).

Re-run after the fixes: `hero.mjs verify --accept-iou` (NOTES reason): roof median 0.02 m, p95 0.06 m, tolerant IoU
0.8285 (waived; masked 0.991), 0 model-only cells, ok. `hero.mjs stats`: 3,462 tris, 8 materials, SHADOW 252 / 3k,
COLLIDER 1,538 / 16k (nothing boxed or collapsed). Pack: 116.1 kB, 8 meshes / 8 primitives, 3,454 visual tris, ok.
