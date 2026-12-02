# Wean Hall: independent fidelity review

Reviewer pass 3, 2026-12-02. I did not build this model and changed nothing in it. `blender/wean_hall.blend` (saved
03:33 by `src/facades.py`) was opened in background Blender only by read-only scratch scripts and never saved.
`hero.py verify` and `stats` wrote their JSON to scratch, so `hero/*.json` is unchanged. Frame: X = east, Y = north,
Z = NAVD88 − 272 m. Building grid G as in NOTES.md (TH = −16.0°, `x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`).
World coordinates below are given as (x, y).

## State of the model

The massing and facade passes are both complete. `WEAN_HALL` holds `_MASSING` (57 closed volumes, every one manifold
with positive volume), `_FACADE_NORTH/_SOUTH/_EAST/_WEST`, `_LOUVRE_DETAIL` and `_ROOFS`: 172 meshes in all.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median \|r\| 0.04 m, p95 0.84 m, bias 0.00, 0 model-only cells. Model max 44.30 against DSM max 44.29 (plant stack). Wall lines follow the lidar, not the offset OSM outline. |
| Massing | 4 | The slab, joint, north tower, north annex, bump, NE tower, east block, west/NW wings, annex and the lobby under it all match the lidar and the Google 3D obliques. Two places are wrong by more than 2 m: the **south crown over the annex** (defect 1) and the **north tower's cap beam** (defect 8). Several items are about 1 m off (defects 6, 7, 9–13). |
| North facade (Hamerschlag Dr) | 4 | Google 3D from the north shows the same scheme: 8 storeys of narrow + wide window pairs, a blank stair shaft with the NSH bridge entering low, a slit-windowed NE shaft, and cooling towers in front of the crown. The bay counts (12 west, 13 annex) are consistent. There is no street entrance, and none was confirmed (defect 14). |
| South facade (mall) | 4 | Google 3D from the mall matches 3 storeys of window pairs (15 bays east of the annex), the sill bands, the floor-5 ribbon east of the annex and the blank board-formed annex box over a recessed glazed lobby. The ribbon's module is wrong (defect 3). |
| Louvre crown | 3 | It is the building's signature feature. In the imagery it reads as deep rectangular bays between solid concrete piers, with 3–4 heavy slats per bay. The model reads as a continuous stack of thin blades (defect 2). Over the annex the real crown is a solid wall with two small windows, not louvres (defect 1). |
| East / West | 4 | Both are mostly hidden by Doherty and Scott. The visible parts (the NW wing's west face, the notch, the east block above the sheds) are detailed. |
| Roofs | 4 | Mechanical deck, cap beams, end caps, cooling towers with fan shrouds, plant deck and stack, duct, PV and the red annex roof are all present. A few items are about 1 m off (defect 13). |
| Ground contact | 4 | The lobby's east doors sit at 13.90 on a DEM of 13.90–13.95. The lobby storefront sills track grade within 0.1 m on all three faces (S 13.93–14.09 / DEM 13.94–14.01; W 14.33–14.63 / DEM 14.24–14.63). On the north face, windows are dropped where their sill would be below the street. The SW storefront stands above a 2 m-wide sunken areaway (DEM 12.4–13.1 at u −7…11), which is plausible. Volumes start below the DEM, so nothing floats. |
| Model quality | 4 | 29,198 visual tris (budget 60k). 10 materials. `MAT_Glass` and `MAT_GlassDark` are the only glass and the naming is clean. SHADOW 808 / 3000, COLLIDER 2,036 / 8000 (collapsed at the 48 m step, 19 objects boxed). Coplanar ray probes on all walls, the lobby and the roofs found **no z-fighting pairs**. There is no `SIGN_` panel, and the bridge stub's materials do not match NSH's bridge (defect 4). |

## Lidar metrics

`hero.py verify` re-run (scratch JSON). The figures are identical to `hero/verify.json`:

| Metric | Value | Target / gate |
|---|---|---|
| roof_residual_median_abs | 0.04 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.84 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | **0.9132** | ≥ 0.97 ✘, gate 0.95 ✘: **needs the waiver** |
| iou_lidar / iou_osm | 0.8435 / 0.9154 | |
| cells lidar-only / model-only > 1 m | 412 / 0 | model-only 0 ✔ |
| model_max_z / dsm_max | 44.30 / 44.29 | |

**IoU waiver: I endorse it.** I classified every lidar-only cell in an 8 m band around the outline, which is wider than
verify's 6 m band. The cells are:

- 174 cells of Doherty Hall (u > 109.5);
- 164 cells of Scott Hall (u < −14; its 23 m roof abuts the west wing);
- ~110 street trees on Hamerschlag Dr.

The remaining 172 are:

- low objects along the north wall (trees, 3–14 m);
- the Scott Hall link roofs at the notch;
- a flat 4 m-high platform north of the east block (defect 15);
- a strip at ~17.9 along the annex's west face (defect 12).

None of these, apart from defect 12, is a missing part of Wean.

Worst roof cells (G):

| Place | Model | DSM | Note |
|---|---|---|---|
| u 37.8–41.9, v −266 | 35.1 (louvre blades) | 31.9 | defect 1 |
| u 41.7, v −247.1 | 39.4 | 36.6 | defect 8 |
| u 90.5–91.4, v −246.5 | 37.3 | 39.0–39.4 | defect 6 |
| u 77–81, v −254.5 | 39.8 (PV) | 38.5 | defect 13 |
| u −15.4, v −265.5 | 31.8 | 33.1 | defect 11 |

`hero.py stats`: ok (numbers as in the scorecard).

## Imagery used (none saved)

- **Google Maps 3D, opened in Chrome under the render lock.**
  - An oblique from the mall (heading 15°, close and far).
  - An oblique from Hamerschlag Dr / Newell-Simon (heading 196°).
- I did not open Street View: no pano exists at the mall point I tried.
- My renders (scratch only, not kept):
  - WORKBENCH top-down and 8 obliques at 45° steps (160 m out, 100 m up);
  - eye-level views at the north street, the mall east and west, the annex lobby from SE and SW, and the notch;
  - close-ups of both crowns, the NE corner, the roof, the west end and the east end.
- The renders show no gaps, flipped faces or floating parts.

## Defects (priority order)

No high-severity defects. The model can be exported once the mediums below are fixed or consciously deferred.

### Medium

1. **The south crown over the annex should not be louvred.**
   - Where: G u ≈ 34.5–46.5, v −264.5…−268.5; world centre ≈ (−34.4, −266.9). Objects: `FAC_Louvre_S_J`, the west
     end of `FAC_Louvre_S_E` and the east end of `FAC_Louvre_S_W`; the south slope faces of `M_SlabJoint`,
     `M_SlabEast` and `M_SlabWest`; and `M_SouthAnnexLink`.
   - Lidar:
     - The DSM is **31.9 (deck level) from v −265 to −268.5** across u 35–46. The model's blades there are at
       34.2–35.3, which gives the top three worst cells (+3.2 m).
     - At v −264 the DSM is 35.8–38 (a wall top).
     - The link roof reads **28.5–29.3 flat** at v −269…−271, against the model's slope of 30.05 → 27.1 (−1.9 m at
       v −269).
   - Imagery: above the annex, the crown band is a **solid concrete panel with two small windows** across the annex's
     width. The louvre bays stop on either side of it.
   - Fix (`massing.py`, then `facades.py`):
     - Over u 34.5–46.5, end the crown slope. Put a flat roof at ~31.9 from the slab face out to v ≈ −264.5.
     - Raise a vertical concrete wall at v ≈ −264.5 from 31.9 up to the cap band (39.35), with two ~1.2 m windows near
       z 35.5. Place them as in the imagery, roughly at the thirds of the panel.
     - Exclude this span from the louvre blades.
     - Make `M_SouthAnnexLink`'s roof flat at ~28.9 from v −268.5 to −271.7.
2. **The crown's louvre treatment reads wrong.**
   - Where: `FAC_Louvre_N_W`, `FAC_Louvre_N_E`, `FAC_Louvre_N_E2`, `FAC_Louvre_S_W`, `FAC_Louvre_S_E`,
     `FAC_Louvre_S_J`, `FAC_Louvre_NEScreen`; z 32.95–37.05 on both long faces.
   - Imagery from both sides shows deep rectangular bays between **solid concrete piers**. The piers are about every
     6.3 m (9 piers across the east-of-annex span, in line with the 6.3 m arcade module). Each bay has **3–4 heavy
     horizontal slats**, concrete-coloured and in deep shadow.
   - The model has 0.08 m blades every 0.45 m (9 per slope), with only thin fins at 6.3 m. At eye level and from the
     air this reads as fine grey striping.
   - Fix in `facades.py`'s louvre builder:
     - Piers ~0.6 m wide spanning the full slope depth, in `MAT_Concrete`, on the 6.3 m module (u = 49.75 + 6.3 k,
       continued west of the annex).
     - Slats ~1.0 m apart, ~0.15 m thick, ~0.6 m deep.
     - Keep `MAT_Void` behind them.
   - This also cuts triangles.
3. **The floor-5 ribbon east of the annex has the wrong module.**
   - Where: `FAC_SlabSE_W5_0_0`, G u 49.9–93.7, z 14.30–16.25.
   - Imagery shows **8 wide openings on a ~6.3 m module**, each split by thin **pale/white** mullions. The ribbon ends
     about 2 bays short of the east block (u ≈ 88), and the last bays are solid.
   - The model has 14 openings of 2.9 m on the 3.15 m bay, with dark-bronze frames.
   - Fix:
     - Array a ~5.6 m, 3-light opening on 6.3 m from u ≈ 47.9, ending at u ≈ 88.
     - Use a light mullion material from the shared vocabulary (e.g. `MAT_MullionSilver`) for this ribbon.
4. **The bridge stub's materials don't match Newell-Simon's bridge.**
   - Where: `M_BridgeStub`, G u 40.8–46.0 (NSH frame), v ≈ −229…−237.6, z 8.95–13.45; world ≈ (−22.2, −235.0).
   - The stub uses `MAT_GlassDark` sides and a `MAT_MetalPanel` roof. NSH's `M_BridgeWean` uses `MAT_Glass` sides and a
     `MAT_CopperRoof` roof (green in imagery, and NOTES says "green barrel roof"). The bridge therefore changes
     colour at v_nsh −228.6, right over Hamerschlag Dr.
   - Fix in `massing.py` `bridge_stub()`: use `MAT_Glass` for the side walls and `MAT_CopperRoof` (same name and
     colour as NSH) for the barrel. Drop `MAT_GlassDark` if nothing else uses it; the material count stays at 10.
5. **Export must carry the IoU waiver.**
   - A plain `hero.mjs verify wean_hall` fails the gate: I reproduced `ok: false` with "iou_lidar_tolerant 0.9132
     (>= 0.95)". It would also overwrite `hero/verify.json` without `iou_waiver`.
   - Fix: run `node scripts/hero.mjs verify wean_hall --accept-iou "<reason>"`, repeating the Scott / Doherty / street
     tree reason, so that `metrics.iouWaiver` reaches the manifest.

### Low

6. **The north crown on the east half sits about 1 m too far south.**
   - Where: G u 47–96, v −242…−248.
   - Lidar against model:

     | v | DSM | Model |
     |---|---|---|
     | −246 | 38.3–39.4 | 36.1–36.6 |
     | −244 | 35.0–37.8 | 33.8–34.7 |

   - The west half fits (v −246: DSM 36.5–38, model 36.5).
   - Fix: on the north-annex segment, move the slope and the cap beam's north edge ~0.8 m north (cap edge at
     v ≈ −245.9).
7. **The south cap band is about 0.8 m too wide.**
   - Where: `M_SlabEast` / `M_SlabWest` south cap band (39.35) along u 52–95.
   - At v −263.0…−263.8 the DSM is 37.2–37.5, against the model's 39.35 (+2.0 m, about 60 cells).
   - Fix: end the band at v ≈ −263.0 and start the slope there. This is the main contributor to the 0.84 p95.
8. **The north tower's cap beam is in the wrong place.**
   - Where: G u 38–44, v −246.7…−247.9; world ≈ (−28.7, −249.0). Objects: `M_SlabEast`'s cap beam (39.40) and
     `M_NorthTower`.
   - The lidar sees the tower's 36.6 roof here (36.6–37.9) and a continuous 39.1–39.5 parapet along v −238 and at
     u ≈ 36 / 44. The model's tower roof stops at v −246.7 and the cap beam runs across.
   - Fix: stop the cap beam at the tower parapets (u ≈ 35.5 and 44.5) and run the 36.58 tower roof south to
     v ≈ −248. Also check the tower's west parapet, which the lidar puts at u ≈ 36, not on the joint.
9. **The NE tower is about 1 m too narrow.**
   - Where: `M_NETower` east face at G u 99.4; world ≈ (30.5, −256.4).
   - At u 100, v −235…−242 the DSM is 40.1–41.3, against the model's 31.8 (east block roof).
   - Fix: extend the east face to u ≈ 100.4, and trim `M_EastBlockPar_N` to match.
10. **The east nub's roof is low.**
    - Where: `M_EastNub`, G u 105–110, v −255…−261; world ≈ (32.2, −277.6).
    - The DSM is 31.0–31.5 (north half) and 32.1–32.9 (south half), against the model's 30.8.
    - Fix: raise the roof to ~31.2, or add a ~1.5 m plant box over v −259…−261.
11. **The west stair head is stepped or sloped, not flat.**
    - Where: `M_WestStair`, G u −16.5…−8.8, v −262…−268; world ≈ (−84.6, −251.4).
    - The DSM rises from 33.0 at u −16…−14 to 35.3 at u −11…−10, then 34 at u −9.
    - The model is flat at 35.3 over u −15…−9 (v −263…−268) and has nothing over u −16.5…−15 or at v −262.
    - Fix: two steps (33.2 over u −16.5…−13, 35.3 over u −13…−8.8) from v −262 to −268.2.
12. **A projection along the annex's west face is missing.**
    - Where: G u 30.5–32.9, v −272…−283; world ≈ (−46.2, −275.4).
    - The DSM is 16.3–19.0, about 3 m above the mall, in a strip 1.5–2 m wide west of the annex wall. The model has
      nothing there.
    - This is likely a canopy or the raked soffit's lip over the west approach. It is not the trial canopy north of
      the annex that the facade pass removed.
    - Fix: check in Street View, then add a thin slab, top ~17.9, over u 31.0–32.9.
13. **Several rooftop items are about 1 m off.**
    - `M_Duct` (u 47–71, v −252.8…−256.5) sits ~1 m north of the lidar: 40.6 against DSM 38.45 at u 62–67,
      v −253…−254.
    - `M_PlantStack` reaches ~1 m too far north: 44.3 against 38.9 at u 40.6–41.6, v −248.3…−250.5. The lidar stack
      runs v ≈ −251…−258.
    - `FAC_Roof_PV` modules at 39.8 sit over roof that the lidar reads at 38.5 (u 74–82, v −254.5). Re-check the row
      spacing against the DSM.
    - Fix: shift these in `massing.py`.
14. **No sign, and no north entrance confirmed.**
    - There is no `SIGN_` panel. A "Wean Hall" name panel at the campus entrance (lobby, G u ≈ 44.4, v −272…−283) or on
      the annex should be confirmed in Street View.
    - No Hamerschlag Dr door is modelled. The 3D view labels a "Lower Level" on the north side; check it for a street
      entrance.
15. **Out of scope for the hero:**
    - a flat platform north of the east block (G u 96–99, v −218…−231, top ~0.9, about 4 m above the DEM; a loading
      dock or raised walk);
    - the sunken areaway in front of the SW storefront (u −7…11, v −268.5…−270, DEM 12.4–13.1).

    Both belong in a landscape spec.
16. **The crown edge overhangs the wall.**
    - Just outside both long walls the DSM is ~32.6–33.4: v −268.4 at u 6–29, and v −242.3…−242.7 on the north.
    - This suggests the crown's base and parapet project ~0.5 m past the wall line.
    - Optional: add a 0.5 m drip ledge at 32.95–33.05 when the crown is rebuilt for defect 2.

## What I could not check

- **Street View.** The Google 3D obliques were enough for bay counts, the crown and the annex, but I did not open
  Street View, so these are unconfirmed:
  - lobby door positions;
  - the SW storefront and ledge (17.10–17.45);
  - the annex soffit's rake;
  - building signage.
- **Collider shape near the lobby.** The collider collapses at the 48 m step. The lobby recess under the annex should
  still be checked with the integrate step's probe walk (walk under the annex soffit to the east doors at
  G u 44.4, v −277, z 13.9).

## Fixes after review

Export pass, 2026-12-02. All changes are in `src/massing.py` and `src/facades.py` (re-run in that order; both are
idempotent). Lidar checks used `src/lidar_probe.py` (vprof / dsmprof / grid / blobs).

| # | Defect | What changed |
|---|---|---|
| 1 | South crown over the annex | The slab is now built in six u segments, each with its own crown section (`NORTH` / `SOUTH` / `SLAB_SEGS` in `massing.py`). Over u 34.5–46.5 the south side has no louvres: cap band 39.35 (v −262.3…−263.1), a solid concrete panel (face v −264.0, top 37.2) and the 31.85 deck out to a 33.05 parapet at the wall. `facades.py` gives the panel a skin with two 1.2 × 1.2 m windows at the thirds (z 34.9–36.1). Raw points: deck 31.80–31.89 from v −264.5 to −267.0, panel top 36.9–37.3. The link roof was **not** flattened: the raw points rise 27.2 (v −269) → 28.3 (−270) → 29.2 (−271) → 30.1 (parapet), which the existing slope already matches within ~0.3 m. |
| 2 | Louvre treatment | `louvre()` rebuilt: 0.6 m concrete piers 0.5 m deep on u = 49.75 + 6.3 k plus one at each end of every run, and per bay 3–4 slats (0.15 m thick, 0.6 m deep, ~1 m apart) over `MAT_Void`. Runs follow the new sections (N_W, N_J, N_E, N_E2, S_W, S_J, S_E, NEScreen). |
| 3 | Floor-5 ribbon east of the annex | 7 wide 3-light openings (5.42 m) with `MAT_MullionSilver` mullions between piers at u = 47.45 + 6.04 k. The pier positions come from lidar wall returns in the glass band (z 14.4–16.2), which cluster every ~6.04 m (47.5, 53.4, 59.4, 65.4, 71.3, 77.6, 83.6, 89.8), so the last opening ends at u 89.5 and the wall east of it is solid. |
| 4 | Bridge stub materials | `M_BridgeStub` uses `MAT_Glass` sides and `MAT_CopperRoof` (NSH's name and colour) for the barrel. `MAT_GlassDark` is gone; `MAT_MullionSilver` and `MAT_CopperRoof` are new (11 materials). |
| 5 | IoU waiver | `hero.mjs verify wean_hall --accept-iou "<Doherty / Scott / street trees>"`; `iou_waiver` is in `hero/verify.json` and `metrics.iouWaiver` in the manifest. |
| 6 | North crown east half | North section `"east"` (u ≥ 43.6): eave −242.6, slope to 36.55 at −246.1, cap beam −246.1…−247.3 (raw cap peak in the −246.5 bin east of the tower, −247 in the west). |
| 7 | South cap band too wide | South section `"east"` (u ≥ 46.5): band v −262.3…−263.1 at 39.35, slope from 37.4 (DSM 38.48 at −261, 39.3 at −262.5…−263, 37.5 at −263.5). The west half keeps −260.6…−263.8, which its DSM confirms. |
| 8 | North tower cap beam | Section `"tower"` over u 37.3–43.6: no cap beam, the 36.58 roof runs to v −248. The tower / joint slopes now end at v −246.7 so their roofs abut the tower roof instead of overlapping it. West parapet left at u 34.7–35.5 (the lidar column u 35–36 is the parapet). |
| 9 | NE tower too narrow | `M_NETower` east face at u 100.2 (raw roof 41.4 in the u 99–100 column, 31.9 in 100–101); the NE tower / east block north skins split at 100.2. |
| 10 | East nub roof low | `M_EastNubPlant` box (u 105.2–109.9, v −261…−258, top 32.3) on the 30.8 nub roof. |
| 11 | West stair head | `M_WestStairLow` 33.2 over u −16.5…−13 and `M_WestStair` 35.3 over u −13…−8.8, both v −268.15…−262.0 (south face 5 cm behind the parapet face). |
| 13 | Rooftop items | `M_Duct` v −257.0…−253.5; `M_PlantStack` north edge −250.9; PV row 3 at v −256.9…−254.8 (lidar blob); PV rows 39.20 with modules 39.25–39.60 (lidar 39.4–39.6). Two plant boxes the new worst cells pointed at: `M_RoofBoxS` (u 47–53.5, v −262.2…−259.6, 39.45) and `M_NETowerPlant` (u 96.8–99.9, v −242.6…−238.6, 41.9). |
| — | UVs | `facades.py` now gives every mesh without UVs (all massing volumes) world-space box UVs (1 unit = 1 m); facade meshes already had them. |

Not done:

- **12 (strip west of the annex)**: the raw points are not a flat canopy. At u 31–32 they rise from 17.8 (v −272) to 21.6
  (v −278…−282), which looks like an exterior stair or a raked element. It stays unmodelled until Street View confirms what it is.
- **14 (sign, north door)**: Street View was not opened in this pass, so there is no confirmed wording or door position.
  There is still no `SIGN_` panel.
- **15**: belongs in a landscape spec. **16** (drip ledge): optional, skipped.

Results after the fixes:

- **verify** (with the waiver): roof median |r| 0.04 m, **p95 0.54 m** (was 0.84), bias −0.01, IoU tolerant 0.9132
  (gate waived; the lidar-only cells are unchanged at 412), model-only cells beyond 1 m 0, model max 44.30 against
  DSM 44.29.
- **stats**: 30,084 visual tris, 11 materials, glass naming ok, SHADOW 1,032, COLLIDER 2,202. Nothing collapsed: 20
  facade skins under 48 m were boxed, and massing is never boxed.
- **pack** (`--glass-id`): `public/models/wean_hall.glb`, 663.1 kB, 8 meshes / 11 primitives, 30,084 tris, SHADOW 1,010,
  COLLIDER 2,180, ok.
- **Renders** (WORKBENCH, scratch only, under the render lock): the crown panel and its windows, the pier-and-slat bays on
  both crowns, the 7-bay ribbon, the green bridge stub, the NE tower and the west stair steps all read correctly. No gaps,
  floating parts or flipped faces.
