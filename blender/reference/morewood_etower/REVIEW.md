# Morewood E-Tower: independent fidelity review

Reviewer pass 3, 2026-12-01. I reviewed the model only and changed nothing: the .blend was opened read-only in
background Blender and never saved, and all probes and renders ran from scratch scripts outside the repo.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Building grid G as in NOTES.md (TH = −24.0°,
`x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`). Model: `MOREWOOD_ETOWER` in `blender/morewood_etower.blend`.

## Headline: the facade pass left nothing in the .blend

The task notes say the facade pass was interrupted part-way and should be continued "from whatever is already in
the .blend". **Nothing from it is in the .blend.** What I found (checked 12:55–13:30):

- `blender/morewood_etower.blend` was last saved at 10:23, which matches the massing pass (`src/massing.py` 10:22).
- The file holds `REF`, `MOREWOOD_ETOWER` (empty) and `MOREWOOD_ETOWER_MASSING` (8 boxes). There is no
  `MOREWOOD_ETOWER_FACADE_*`, `_ROOFS`, `_*_DETAIL` or `SIGN_*` collection or object.
- There are 3 materials: `MAT_BrickRed`, `MAT_RoofMembrane` and `MAT_MetalPanel`. There is **no glass material**.
- `src/facades.py` does not exist. No other file under `blender/reference/morewood_etower/` was written by a facade
  pass (`NOTES.md` 10:39 and `hero/*.json` 12:18–12:20 come from the massing pass and from verify/stats runs).
- No Blender process was open on `morewood_etower.blend` while I worked. The only ones running were other lanes on
  `smith_hall.blend` and `morewood_gardens.blend`.

As things stand, an export would ship 8 brick boxes with no windows, doors, parapet, coping or sign. **The facade
pass has to run again from scratch before export.** The massing is good and can stay as it is. Its numbers are
below, and the facade findings from NOTES.md plus this review give that pass a starting point.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | The roof is lidar-exact: median residual 0.02 m, p95 0.15 m, 0 model-only cells. Model max 36.50 against DSM max 36.55. My own wall-return histograms (z 14–30) agree with every wall line within ~0.3 m: W end 139.5–139.9 (model 139.7), E end 188.0–188.25 (model 188.25), bar S west 74.5–74.75 (74.45), bar N west 87.0–87.25 (87.30). |
| Massing | 4 | The L plan (slab, leg, leg bay), penthouse, overrun and two vents all match the lidar. The mid-bar depth step is real but overstated, the leg side walls sit ~0.3 m outside the wall returns, and the elevator overrun is 1.4 m short to the east (see defects). There is no parapet; NOTES deferred it to the facade pass, and that pass never ran. |
| South facade (Forbes, bar + leg + leg bay) | 1 | Not modelled: plain `MAT_BrickRed` box faces. NOTES calls for 7 cream window bays east of the leg, the leg bay's central vertical window strip, and the UHS ground-floor frontage. |
| North facade (courtyard, breezeway) | 1 | Not modelled. NOTES calls for 10–11 window bays and the main residential entrance toward the breezeway and Morewood Gardens. |
| West facade (Morewood Ave end + leg W) | 1 | Not modelled. NOTES calls for one central window bay, larger ground-floor openings, and ~3 bays on the leg's W face. |
| East facade | 1 | Not modelled. NOTES calls for one central window strip, plus the bays on the leg's E face. |
| Roofs | 3 | The deck, penthouse, overrun and vents are correct in height and roughly in position. Missing: the continuous parapet/coping (top 31.85–31.93, 0.9–1.0 m above the deck, which the lidar shows clearly), the penthouse rim (+0.3 m), and the leg-side ledge at 31.0. The roof membrane material is right. |
| Ground contact | 4 | Every volume starts at ~9.5, about 1 m below the 10.5–10.75 DEM, so nothing floats. There are no doors yet, so no door can float or be buried. |
| Model quality (web) | 2 | Clean: 112 tris, 8 boxes, the shadow and collider proxies are 112 tris each, the material names follow the shared vocabulary, and the only coincident faces are hidden internal ones at u 163.8 and u 183.1. As a hero it is not usable yet: no glass (so night lighting has nothing to light), no `SIGN_` panel, and the walls are untextured flat colour. |

## Lidar metrics

`node scripts/hero.mjs verify morewood_etower`, re-run 2026-12-01 13:0x. The result is identical to the
massing pass's `hero/verify.json`.

| Metric | Value | Target / gate |
|---|---|---|
| roof_residual_median_abs | 0.02 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.15 m | ≤ 1.0 ✔ |
| iou_lidar (raw) | 0.622 | |
| iou_lidar_tolerant | **0.736** | ≥ 0.97 ✘, gate 0.95 ✘: **needs the waiver** |
| iou_osm | 0.876 | |
| cells lidar-only > 1 m | 350 | |
| cells model-only > 1 m | 0 | 0 ✔ |
| model_max_z / dsm_max | 36.50 / 36.55 | |

`node scripts/hero.mjs stats morewood_etower`: ok. 112 tris, 3 materials, no glass, no signs. Shadow and collider
proxies are 112 tris each.

My own checks:

- **IoU waiver: I endorse it.** Re-running `src/verify.py` gives 350 lidar-only cells. 241 are rough (tree crowns)
  and 109 are smooth, so IoU_tol excluding trees is 0.90. Of the 109 smooth cells:
  - ~75 lie at v 88.5–94 north of the bar. This is the flat 14.9 roof. I checked it with a v profile at u 140–150:
    deck 30.95 to v 86.0, parapet 31.7–31.9 at v 86.5–87.0, **no returns at v 88.0–89.0**, then a 14.9–15.4 roof
    from v 89.5. The Morewood Gardens lane models that podium (`morewood_gardens/src/massing.py`: "abuts the podium
    at v 88.7; nothing here crosses v 89.2").
  - The rest are small grade-level objects SW and SE of the leg and E of the bar, ≥ 1.5 m outside the walls.

  The NOTES waiver text is accurate and can be used unchanged.
- **Wall lines** (wall-height returns, z 14–30, 0.25 m bins):

  | Face | Lidar peak | Model | Note |
  |---|---|---|---|
  | W end | 139.5–139.9 | 139.70 | ✔ |
  | E end | 188.0–188.25 | 188.25 | ✔ |
  | Bar S, west of leg (u 141–149) | 74.50–74.75 | 74.45 | ✔ |
  | Bar N, west (u 141–160) | 87.00–87.25 | 87.30 | ✔ |
  | Bar S, mid (u 164–182) | 74.00–74.25 (tail to 73.5) | 73.85 | 0.2 m proud |
  | Bar N, mid (u 164–182) | 87.25–87.50 | 87.62 | 0.15–0.2 m proud |
  | Bar S, east (u 184–188) | 74.25–74.50 | 74.30 | ✔ |
  | Bar N, east (u 184–188) | 86.75–87.0 | 87.10 | ✔ |
  | Leg W (v 63–72) | 147.25–147.50 at every height band | 147.00 | 0.3 m out (roof ledge at 31.0 reaches 147.0) |
  | Leg E (v 63–72) | 160.50–160.75 at every height band | 160.95 | 0.3 m out (ledge reaches 161.0) |
  | Leg bay S | 60.00–60.25 | 60.10 | ✔ |

  So the mid-bar step is real: about 0.45 m on the S face and 0.25 m on the N face. The model's step is 0.60 m and
  0.32 m. On the leg, the wall face is about 0.3 m inside the model on both sides, and the roof edge (31.0 ledge)
  overhangs it. That fits a projecting coping or cornice over a recessed wall.
- **Roof furniture.** All four items are within 0.1 m of the lidar tops except the overrun's plan:
  - `M_ElevOverrun`: lidar points above 36.1 span u **154.7–158.4**, v 78.2–80.0, median 36.40. The model spans
    u 155–157, so it is 1.4 m short to the east. This explains the worst cells (176, 9) 36.50 and (174–176, 10)
    36.3, where the model has the penthouse deck (35.75).
  - `M_Penthouse`: deck median 35.65 over u 149.8–160.5, v 78.2–87.4. ✔
  - `M_VentBar`: u 171.9–173.0, v 80.1–81.4, top 32.15–32.26. ✔
  - `M_VentLeg`: u 153.4–154.8, v 70.8–71.9, top 32.2. ✔ (The model's v 70–72 is a little long.)

## Defects (priority order)

### High

1. **No facades at all: the facade pass produced nothing.** The `MOREWOOD_ETOWER` collection has only `_MASSING`.
   - Fix: run `passes/facades.md` again from scratch, with the NOTES.md facade section as the brief.
   - Collections: `MOREWOOD_ETOWER_FACADE_S/N/W/E`, `MOREWOOD_ETOWER_ROOFS` and `MOREWOOD_ETOWER_WINDOW_DETAIL`.
   - Content: cream vertical window bays (pairs of windows per floor over `MAT_Trim` spandrels, glazing `MAT_Glass`)
     on brick piers. 7 bays on the S face east of the leg (u 161–188). 10–11 bays on the N face. One central bay on
     each of the W (v ~79–83) and E ends. ~3 bays on the leg's W face, bays on the leg's E face, and the leg bay's
     central vertical strip (u 152.6–159.9, v 60.1).
   - Floors: 7 storeys from ground 10.6 to deck 30.95. Use a ground floor of ~3.3–3.6 m and ~2.8 m typical floors,
     but read the sill rows in Street View.
   - Keep `src/facades.py` re-runnable, and do not touch `_MASSING`.
2. **No glass material, so no night lighting and no windows read.** This follows from defect 1.
   - Fix: add `MAT_Glass` (shared name) for the glazing. Light spandrels must not be called `*Glass*` unless they are
     opaque glass, in which case use `*SpandrelGlass*`.
3. **No entrances.** The ground floor holds UHS/CaPS, but no door exists, so the walk-up experience is a blank wall.
   - Fix: model the main residential entrance on the N (courtyard/breezeway) face, plus the UHS entrance(s), which
     NOTES lists as unverified. Check door positions in Street View on Morewood Ave and Forbes Ave, and from the
     Morewood Gardens courtyard.
   - Place the thresholds at grade 10.6, with no step unless imagery shows one.
4. **No parapet or coping.** The lidar shows a continuous parapet round the whole main roof, which every oblique
   view shows.
   - Top: 31.85–31.93, 0.9–1.0 m above the 30.95 deck. Band 0.6–1 m wide. Examples: v 86.5–87.0 on the N side at
     u 140–150, and u 147.75–148.25 and 159.75–160.25 on the leg.
   - Fix: add a parapet ring (`MAT_Brick*` with a light `MAT_Concrete`/`MAT_Trim` coping) to
     `MOREWOOD_ETOWER_ROOFS`, following the wall line of `M_Main`/`M_BarMid`/`M_BarEast`.
   - On the leg's W and E sides, the parapet sits ~0.8 m inboard over a 31.0 ledge that reaches the outer edge
     (147.0 / 161.0). Model that as a lower coping or cornice.
   - The leg bay (`M_LegBay`, top 31.05) has no parapet.
   - Add the penthouse rim: +0.3 m on `M_Penthouse`, top ~36.0.

### Medium

5. **`M_ElevOverrun` is 1.4 m short to the east.** The lidar shows u 154.7–158.4, v 78.2–80.0, top 36.40
   (world centre ≈ (175.9, 8.4)). The model has u 155–157, v 78–80, top 36.50.
   - Fix (in `src/massing.py`): use u 154.7–158.4. Optionally set the top to 36.45.
   - This removes the worst roof cells at (174–176, 9–10).
6. **Leg side walls ~0.3 m too far out.** On `M_Main`'s leg, the W face (world ≈ (161.5, 1.4)) is modelled at
   u 147.0 and the E face (world ≈ (174.3, −4.3)) at u 160.95. Wall returns at every height band (z 14–20, 20–26,
   26–30) peak at **147.25–147.50** and **160.50–160.75**.
   - The 147.0 / 161.0 edge is the roof ledge or coping at 31.0, not the wall.
   - Fix: either move the leg walls in to u ≈ 147.35 / 160.65 and add a 0.3 m coping/ledge band at 30.5–31.05 out to
     147.0 / 160.95, or keep the massing and push the facade's window plane in. The first option is truer and keeps
     the facade layer simple.
   - Check it against the Street View corner on Forbes first.
7. **The mid-bar depth step is overstated.** `M_BarMid` S face is at v 73.85 against lidar 74.0–74.25 (world
   ≈ (188.1, −2.9)), and its N face is at v 87.62 against lidar 87.25–87.5 (world ≈ (193.7, 9.7)).
   - The step is real (≈ 0.45 m S and ≈ 0.25 m N), but the model makes it 0.60 m and 0.32 m.
   - Fix: S face to v ≈ 74.05, N face to v ≈ 87.45.
   - Decide from Street View whether the step is a wall offset or projecting window bays. If it is window bays, put
     them in the facade layer and let the massing run flush.
8. **Breezeway or connector to Morewood Gardens is unowned.** There is a 1.5–2.0 m strip with **no lidar returns**
   at v 88.0–89.5 between the E-Tower N wall (87.3) and the Morewood Gardens podium roof (14.9, from v 89.5).
   - A strip with no returns is what a glazed or skylit link roof looks like to lidar. NOTES and CMU Housing both
     say the building is joined to Morewood Gardens by a breezeway on its N side.
   - Morewood Gardens' massing stops at v ≥ 88.7 (its own frame), and E-Tower stops at 87.3–87.62, so as things
     stand the sim will show a gap between the two.
   - Fix: confirm the link's position and form in imagery (around world (173, 20), u ~150, v 88). Then model it in
     **one** of the two heroes, whichever lane owns the courtyard face (E-Tower is natural, since the residential
     entrance is there), with `MAT_Glass` or `*Atrium*` glazing. Record the decision in both NOTES files.

### Low

9. **No `SIGN_` panel.** If imagery shows building lettering ("E-Tower"?) or the UHS sign, add `SIGN_<n>` with
   `text` set to the real wording. Leave it out if no lettering is visible.
10. **`M_VentLeg` is slightly long in v.** The model has v 70–72 and the lidar v 70.8–71.9. Trim it to v 70.8–71.95.
    This is cosmetic.
11. **Unverified grade-level objects** at the leg's SE corner (u 161–164, v 60–62.5, z ~13.5–14, world ≈ (163, −2)
    … (166, −12)), SW of the leg (u 141–145, v 62–66) and E of the bar (u 191–193). These may be a canopy, a
    dumpster enclosure or shrubs. If the SE one is a canopy over a UHS door on Forbes, it belongs to the facade pass.
    Check it in Street View.
12. **Construction year and architect unknown** (NOTES). The manifest `sources` has only Housing/Piper pages.
    Add a published photo or drawing if one turns up.

## What I could not check

(Placeholder left unfilled by the review pass; see "Fixes after review" below for what the fix pass could and could not check.)

## Fixes after review (pass 4, 2026-12-01 20:xx)

The facade pass ran and saved at 19:30, after this review was written, so high defects 1-4 (no facades, no glass,
no entrances, no parapet) were already resolved: `_FACADE_S/N/W/E`, `_WINDOW_DETAIL`, `_ROOFS` with `MAT_Glass`,
doors on Forbes / the W end / the N courtyard, a parapet ring with coping at 31.90 and a penthouse rim. Changes in
this pass (`src/massing.py`, then `src/facades.py`, both re-run headless and saved):

| # | Fix |
|---|---|
| 5 | `M_ElevOverrun` now u 154.7-158.4, v 78.0-80.0, top 36.45. The (174-176, 9-10) cells dropped out of the worst list except (175-176, 10) at 0.6 m, which is the overrun's lidar edge. |
| 6 | Leg walls moved in to u 147.35 / 160.65. `facades.py` builds a concrete cornice at 30.50-31.00 that reaches out to 147.0 / 160.95 (the lidar ledge), the leg-side bays end inside it, and the leg-side parapet inset is now 0.40 m (band 147.75-148.05 / 159.95-160.25, lidar 147.75-148.25 / 159.75-160.25). |
| 7 | `M_BarMid` faces to v 74.05 (S) and 87.45 (N): steps of 0.40 m and 0.15 m. |
| 8 | **Breezeway modelled as `M_Breezeway`** (massing, so it casts and collides). The review's "return-free strip = glazed link roof" reading does not hold: ref.json keeps only returns > 1.5 m above bare earth (its `notes`), so return-free cells are open ground. The strips at u 138-151 and u 157-163 have no returns from v 87.5 out to v 90 and v 105 respectively: open light-well and courtyard ground. The one structure across the gap is a smooth (std 0.1 m) roof at **u 152.3-156.0** that falls from 19.2 at the N wall (v 87.5) to 18.25 at v 89.5 and runs on into Gardens' `M_Podium_South` roof (17.6-17.8 from v 90). The model is a brick block u 152.3-156.0, v 87.25-89.6 with a sloped membrane roof (19.30 to 18.20), overlapping the Gardens podium (which starts at about v 88.4 in this frame), plus a glazed storefront at grade on its W and E faces. The glazing is unverified: no street pano sees the courtyard. |
| 9 | No `SIGN_`: no lettering was recorded from the Forbes/Morewood panos and no imagery survey ran in this pass, so it is left out rather than guessed. |
| 10 | `M_VentLeg` trimmed to u 153.4-154.8, v 70.8-71.95. |
| 11 | Grade-level objects left unmodelled (unverified; no imagery check in this pass). |
| 12 | Construction year/architect still unsourced (Gardens' NOTES give 1961 without a source). |
| - | Massing objects now get box-projected UVs (1 unit = 1 m), like the facade meshes. N courtyard bay count (11) and the residential entrance position remain unverified. |

Checks after the fixes:
- `hero.mjs verify`: roof median 0.02 m, p95 0.15 m, model-only 0, `iou_lidar_tolerant` 0.7526 (was 0.7494), lidar-only 328. `src/verify.py`: 227 rough (tree) cells, 61 smooth cells in Morewood Gardens, IoU_tol excluding trees and neighbours **0.9615**. Verify passes with the `--accept-iou` waiver in the manifest.
- `hero.mjs stats`: ok. 13,458 tris, 73 objects, 8 materials, `MAT_Glass` the only glass. Shadow proxy 124 tris, collider 692 tris (no collapse).
- Pack: `public/models/morewood_etower.glb` 294.1 kB, 8 meshes / 8 primitives, 13,458 tris, 1 glazing primitive (726 punched glass tris), pack.json ok.
- WORKBENCH renders (scratch only): the breezeway block sits between the N wall and the Gardens podium, and the leg cornice caps the leg bays.
