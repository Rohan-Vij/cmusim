# Hunt Library: independent fidelity review

Reviewer pass 3, 2026-12-02. I reviewed the model only and changed nothing. The .blend was never saved; every probe and
render ran from scratch scripts outside the repo, and the renders and the Chrome session held `render-lock.mjs`.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are the building grid G from NOTES.md
(TH = −15.5°, u ESE along Frew St, v NNE toward the lawn). Model: `HUNT_LIBRARY` in `blender/hunt_library.blend`
(39 objects, 6,898 tris, 8 materials), built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me (identical to the previous `hero/verify.json` / `hero/stats.json`).
- The kit's depth-fighting scan (a copy of `cohon_uc/src/overlap_check.py` pointed at `HUNT_LIBRARY`, 6 cm window).
- A DEM check under the lowest vertices of every object, and of the door sills.
- Raw-point profiles from `src/_pts.npy`:
  - N–S across the whole building (u 250–270, 0.5 m bins)
  - W–E across the penthouse ends (v −382…−372)
  - the 0.2 m strips under the cornice cap (u 240–280) on S and N
  - a residual map of every point against a hip-roof plane fit
- Blender WORKBENCH renders:
  - a top-down ortho view, and 8 obliques (heading 0–315° every 45°, 35° tilt, 150 m, 35 mm, target (149.8, −432.8, 30))
  - eye-level cameras (1.6 m): Frew St SW and SE, the south door, the north lawn approach, under the canopy, the
    north-east lawn, the west and east ends, the south crown looking up, and a low aerial over the roof
- Google Street View (viewed only, nothing saved):
  - Frew St, Nov 2024, at G (250.4, −407.4): the south door, steps and planters, and the crown looking up
  - the north entrance, Nov 2017: along the facade (heading 130) and under the canopy (heading 200)
  - a lawn photosphere, Oct 2015, at about G (252, −325)
- Google Maps satellite / 3D: the top-down, and one oblique from the SSW at about 60° tilt.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median \|r\| 0.080 m, p95 0.139 m, bias −0.078, model-only cells 0, model max 44.85 against DSM 44.91. The cornice ring, glass line and canopy agree with the lidar to 0.1–0.3 m. The exception is the penthouse walls, 1.4–1.8 m outside the lidar wall line (defect 2). |
| Massing | 3 | The box, the cap ring, the set-back fifth floor with its hip roof and the north canopy all read correctly in the Google top-down and obliques. Two errors in the massing: the crown is closed where it should be open (defect 1), and the penthouse walls stand at the eave outline (defect 2). |
| South (Frew St) elevation | 3 | The fin rhythm, the trapezoid fins, the per-floor rhythm (tall vision light, two short lights, a teal band) and the teal base light all match Street View Nov 2024. But the top 1–1.5 m between the fin tops is open sky in every photo, and the model has a solid aluminium wall there. The south door is close but simpler than the real one (defect 7). |
| North (lawn) elevation & entrance | 4 | The four door bays, the thin tapered blade canopy with its dark inverted-hip perforated soffit, and the single rust-red pier all match Street View 2017. The crown has the same issue as the south side. Minor: the door sills sit above grade (defect 5), and the pier proportions and material are uncertain (defect 6). |
| West / east ends | 3 | These use the same system as the long sides, and the fin phase is lidar-fitted. I found no usable Street View of the ends: the only nearby pano is an interior one, and the Frew St pano at the east end is screened by trees. The crown defect applies here too. |
| Roofs | 3 | The hip-roof planes are lidar-true (slope 0.168, ridge 44.17), and the standing seams and ridge vent are right. But the roof is modelled down to a 42.2 eave at the wrong wall line, with no sunshade band (defect 2). The colour is darker and more bronze than the pale beige in the aerial (defect 8). |
| Ground contact | 4 | Nothing floats. All fins, glass, the plinth, the pier and the steps reach 0.3–1.1 m below the DEM. The north door sills are 0.15–0.25 m above the DEM with nothing under them (defect 5). |
| Model quality (web) | 4 | Budgets are comfortable: 6.9k tris, SHADOW 164 / 3,000, COLLIDER 4,020 / 16,000, glass naming ok, 8 materials. But about 620 m² of glass sits 3 cm behind opaque spandrel and plinth faces (defect 3), and there are a few exact same-material coplanar pairs (defect 9). |

## Lidar metrics

`hero.mjs verify hunt_library` (re-run 2026-12-02; identical to the previous `hero/verify.json`):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.080 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.139 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.078 m | |
| iou_lidar (raw) | 0.8225 | |
| iou_lidar_tolerant | **0.8861** | ≥ 0.97 ✘ (gate 0.95 ✘): **needs the waiver** |
| iou_osm | 0.9219 | |
| cells lidar-only > 1 m | 287 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 44.85 / 44.91 | |

**IoU waiver: I endorse it.** I converted verify's lidar-only samples to G:

| World (x, y) | G (u, v) | What it is |
|---|---|---|
| (112, −435) | (224.1, −389.3) | west of the west face (u < 230.2): shrub mound |
| (142…161, −453…−456) | (258…276, −398…−399) | south of the S cap (v < −394): the Frew St tree line |
| (167…175, −415…−419) | (272…280, −355…−358) | north of the N cap (v > −359.9): the NE-corner tree crown |
| (183, −441) | (294.1, −376.0) | east of the E cap (u > 289.85): trees at the east end |

None of them lies inside the cap outline. The text proposed in NOTES is accurate. The fixes below (defects 1, 2)
do not change the plan outline, so the IoU will stay at about 0.886.

The worst verify cells are not structure errors:
- **Ridge vent (cells around world (149, −433), model 44.04–44.12 against DSM 44.35–44.91).** Raw points with z > 44.3
  near the ridge span u 258.49–261.31 and v −377.29…−376.53, which is exactly `M_RidgeVent`. The DSM cells straddle
  the vent edge, so this is a sampling effect.
- **Penthouse eave (cells (146, −420), (142, −442), (138, −418), (153, −445), model 42.32–42.36 against lidar
  42.10–42.18).** These cells are on the flat sunshade band described in defect 2. They will drop to about 0 once that
  band is modelled.

My own lidar checks:

- **N–S profile** (u 250–270, median z per 0.5 m in v):

  | v | median z | reading |
  |---|---|---|
  | −394.0…−392.5 | 39.98–40.05 | cap |
  | −392.0…−389.5 | 37.96–37.98 | deck |
  | −389.0…−387.5 | 41.99–42.17 (p10 37.96) | **flat band at 42.0–42.1 with deck returns under it** |
  | −387.0 → −377.25 | 42.51 → 44.15, linear | hip plane, slope 0.168 |
  | −377.0…−376.5 | 44.18 / 44.08 | ridge, with the vent at p90 44.69 |
  | −376.5 → −367.5 | 44.08 → 42.54 | north plane |
  | −367.0…−365.5 | 41.99–42.36 (p10 37.95–38.12) | the same flat band |
  | −365.0…−362.5 | 37.96–38.00 | deck |
  | −362.0…−360.0 | 39.97–40.11 | cap |

- **W–E ends** (v −382…−372):
  - West: the flat band at 42.0–42.1 runs over u 233.5–235.0, and the hip slope starts at u 235.3–235.5 (42.41–42.48).
  - East: the hip slope ends at u 284.0–284.3 (42.44–42.50), and the flat band runs over u 284.5–286.0.
- **Wall returns between 38.3 and 39.5:**
  - S side: v −387.25…−386.75 (5 points)
  - N side: v −367.25…−366.5 (50 points)

  So the penthouse walls stand at about v −387.2 / −366.9 and u 235.3 / 284.3.
- **Hip-plane fit:** a plane with walls at u 235.3 / 284.3 and v −387.2 / −366.9, ridge 44.17 and slope 0.168 fits every
  roof point inside the walls with a median residual of 0.00 and a p95 |r| of 0.081. The only points more than 0.25 m
  above the plane are the vent (u 259–261, v −377, up to +0.8). There are no other roof bumps, so no dormers or
  skylights stand proud of the roof.
- **Under the cornice cap** (0.2 m strips, u 240–280):
  - At the glass line and the fin zone (S v −393.8…−392.2, N v −361.8…−360.2) there are hundreds of returns at
    38.0–38.5 (the deck edge reaches the glass line) and at 39.5–40.5 (the cap), but almost none at 38.5–39.5. On S
    there are 0–5 per strip.
  - A solid wall at the glass line up to 39.5, as modelled, would show returns there, as the walls below do (z < 36,
    hundreds per strip). So the band under the cap is open.
  - The cap's inner edge is at about v −392.3 (S), against −392.0 in the model, which is within tolerance.

## Prioritized defects

### HIGH

**1. Closed crown: there is a solid aluminium parapet wall between the fin tops, where the real building is open to the
sky under the cap.**
- **Where:**
  - `M_ParapetS`, `M_ParapetN`, `M_ParapetW`, `M_ParapetE` (HUNT_LIBRARY_MASSING, made in `facades.py`
    `massing_edits()` step 2)
  - The parapet is the glass line to the parapet inner edge (S v −392.9…−392.0, N v −361.5…−361.05, W u 231.0…232.0,
    E u 288.0…288.95) from z 37.8 to 39.52.
  - It is visible along every face, for example the S face centre at G (260, −392.9, 38.7) = world (145.9, −431.8, 38.7).
- **Evidence:**
  - Street View Nov 2024 from Frew St, pitch 35°: between every pair of fin tops, under the white cap, there is **blue
    sky**. The top-floor glazing stops about 1–1.5 m below the cap, and the fins plus the cap form an open screen above
    the roof deck.
  - The lawn photosphere (2015) shows the same light gaps along the north crown.
  - Lidar under the cap: no returns at 38.5–39.5 at the glass line (see above).
  - In the model's `crown_s` render, a flat dark grey wall fills every gap. This is the building's signature
    silhouette from the street.
- **Fix:**
  - In `massing_edits()`, rebuild `M_Parapet*` as a low deck curb only: z 37.8 → 38.45, same plan. Alternatively, move
    the parapet to the inner edge as a thin guard (0.15 m wide at PU0/PU1/PV0/PV1, 37.8 → 39.1), so the glass-line band
    from 38.45 to 39.5 is open.
  - Keep the fins at `Z_CAPB + 0.02` (they now carry the cap visually). Keep `M_Cornice*` unchanged: same plan and top,
    so verify is unchanged.
  - Give the cap underside the same `MAT_AluminiumPanel`. It is visible from below as the white soffit seen in the
    photos.
  - The glass and spandrel already stop at `Z_DECK − 0.15`. Close the top with an aluminium head bar at 37.85–38.45
    across each bay (in `FAC_*_Bars`), so the deck slab edge is not seen as a raw cut.
  - Re-render `crown_s`: sky should show between the fin tops.

**2. Penthouse (Hunt Institute) walls are at the eave outline, 1.4–1.8 m too far out. The real roof ends at the walls,
with a flat, partly open sunshade band at 42.0–42.1 around it.**
- **Where:**
  - `M_Penthouse`: walls u 233.95 / 286.1, v −388.9 / −365.0, 37.8 → 42.2
  - `M_PenthouseRoof`: eave 42.2 at the same outline
  - `ROOF_Penthouse_Walls` (sill panel, window band 38.75–41.65, fascia), `ROOF_Penthouse_Mullions` (212 fins) and
    `ROOF_Penthouse_Eave`
  - `ROOF_StandingSeams` and `ROOF_RidgeHipCaps` (they run down to 42.2 at the old outline)
  - The S wall centre is at G (260, −388.9) = world (146.7, −428.0).
- **Evidence:**
  - Lidar (tables above):
    - The hip plane starts at the lidar wall line u 235.3 / 284.3, v −387.2 / −366.9, at about 42.45.
    - Outside that line, out to the current outline, there is a **flat band at 42.0–42.1 whose p10 is the deck
      (37.96)**, so lidar sees through it: slats or a grille, not a solid eave.
    - The wall returns at 38.3–39.5 sit at v −387.2 and −366.9.
  - Google 3D oblique from the SSW: a white lattice-like band rings the hip roof, and the glazed band below it lies in
    deep shadow.
  - The verify worst cells at 42.3 against 42.1 are this band.
- **Fix:**
  - `massing.py`: HU0, HU1, HV0, HV1 = 235.3, 284.3, −387.2, −366.9, with `M_Penthouse` 37.8 → 42.45.
  - `M_PenthouseRoof`:
    - eave 42.45 on the new walls, ridge 44.17 along v −377.05 (midpoint of −387.2 / −366.9; lidar ridge −377.25…−376.85)
    - ridge ends at u 245.45 / 274.15, which keeps the equal pitch at 0.168
  - Keep `M_RidgeVent` as it is.
  - New `ROOF_Penthouse_Sunshade` (cm_collide 0, `MAT_AluminiumPanel`):
    - a flat frame at 41.95–42.10 from the new walls out to the old outline (233.95…286.1, −388.9…−365.0)
    - an outer fascia 0.25 m deep
    - slats about 0.08 m wide at about 0.3 m pitch, running perpendicular to each wall, so the deck shows through as in
      the lidar and the aerial
  - Rebuild `ROOF_Penthouse_Walls`, the mullions and the seams on the new rectangle. Keep the 0.7125 m mullion module
    and recompute its count. The window band can rise to about 41.8, under the sunshade.
  - Re-run verify: expect the 42.3-against-42.1 cells to drop to 0.0–0.1, and roof p95 to stay at about 0.14 or below.

### MEDIUM

**3. Depth fighting: the single glass sheet on each face sits 3 cm behind the opaque spandrel and plinth lights, over
about 620 m².**
- **Where:**
  - `FAC_{SOUTH,NORTH,WEST,EAST}_Glass` (`MAT_GlassTeal`, one quad per face at w = −0.06)
  - behind `FAC_*_Spandrel` (`MAT_SpandrelGlass` and `MAT_Concrete`, w = −0.03)
- **Pairs found by the scan:**

  | Glass | Covered by | Area |
  |---|---|---|
  | S | SpandrelGlass | 141 m² |
  | S | Concrete | 70 m² |
  | N | SpandrelGlass | 140 m² |
  | N | Concrete | 62 m² |
  | W | SpandrelGlass | 78 m² |
  | W | Concrete | 39 m² |
  | E | SpandrelGlass | 78 m² |
  | E | Concrete | 17 m² |

- **Smaller pairs:**
  - `M_PenthouseRoof` slab edges against the `ROOF_Penthouse_Walls` fascia: 45.8 m² at 3 cm. This is mostly hidden by
    `ROOF_Penthouse_Eave`, and goes away with defect 2.
  - Glass and spandrel against the `M_Parapet*` faces: 1.5–2.9 m² at 3–6 cm. This goes away with defect 1.
- **Effect:** the sim camera has near 0.1 and 24-bit depth. At 3 cm separation, the teal glass will shimmer through the
  spandrel bands and the plinth from about 250 m: from across the Mall, from Frew St's far end and from the air.
- **Fix:**
  - In `facades.py`, emit the glass only where it shows: split `skin` into per-floor strips F + 0.08 … F + T2 (vision
    and clerestory), and do not run it behind the spandrel or plinth bands.
  - Alternatively, move the glass to w = −0.12 (`GLASS_W`) and the core inset to −0.20 (`INSET`), which gives ≥ 9 cm
    everywhere.

**4. The fins and cap read too dark and too metallic; the real aluminium reads near-white in every photo.**
- **Where:** `MAT_AluminiumPanel` (base 0.80/0.81/0.82, metallic 0.6, roughness 0.40, set in `facades.py`, and
  0.78… in `massing.py`). It is used by every fin, the cap, the bars and the penthouse trim.
- **Evidence:**
  - Street View 2017 and 2024: the fins and cap are bright silvery-white against the teal glass, even on the shaded
    north side.
  - In the Workbench obliques and eye renders the fins come out mid-grey, and dark grey on shaded faces.
  - In the sim (`MeshStandardMaterial`), metalness 0.6 takes most of its colour from the environment map, so these
    fins will go darker still at most sun angles.
- **Fix:**
  - Base about (0.86, 0.87, 0.88), metallic ≤ 0.2, roughness about 0.35.
  - Set it in one place: `massing.py` and `facades.py` currently disagree.
  - The name is new to the kit, so changing the colour affects no other hero.

### LOW

5. **North door sills are 0.15–0.25 m above grade, with nothing under them.**
   - `FAC_NORTH_Doors` bottom is at 22.50 between u 248.7 and 254.2. The DEM 1 m out is 22.27–22.37.
   - `runs(zlow, F0, skip_doors=True)` leaves the concrete plinth out of the door bays, so the teal glass sheet shows
     under the sills.
   - Street View 2017 shows the doors flush with the red-granite plaza paving.
   - Fix: add a concrete threshold slab in front of bays k = −8…−4, from the glass line to the canopy pier (w 0…1.5),
     with its top at 22.5 and its bottom at the DEM − 0.3, and the same 0.12 m sill bar in the bay. Or include the door
     bays in the plinth run up to F0.
6. **Canopy pier proportions and material (moderate confidence).**
   - `FAC_NORTH_CanopyPier` is a 1.15 → 1.45 m tapered square at G (251.4, −351.5).
   - In Street View 2017 looking ESE along the facade, the pier shows a broad west face, about as wide as it is tall
     (about 3 m), and reads as polished red-brown stone with reflections and marks rather than weathered steel.
   - Fix:
     - Re-measure from the 2017 panos at the entrance.
     - If it is a slab, make it about 1.2 m along u and about 2.5–3 m along v, still under the soffit.
     - If confirmed, rename the material `MAT_GraniteRed` (keep 8 materials by replacing `MAT_CortenSteel`).
7. **South (Frew St) entrance is simplified.**
   - `FAC_SOUTH_DoorSteps` has 3 steps 2.8 m wide on one door bay (k = −12). `FAC_SOUTH_Doors` has 1 bay.
   - Street View Nov 2024 shows:
     - 5 visible risers about 3 bays wide, with a central handrail
     - the concrete cheek planters carrying large round pots
     - dark entrance glazing over about 2 bays, the landing's left half
     - posters in the base lights
   - The rise is set by the DEM (21.96 at the sidewalk against floor 22.5), so a 5-riser stair would need the sidewalk
     ~0.2 m lower or the landing higher. Check the sidewalk grade before adding risers.
   - Fix: widen the stair to span bays k = −13…−11, and add a second door bay at k = −13. A handrail with
     cm_collide 0 is optional.
8. **Hip roof colour.**
   - `MAT_RoofMetal` is (0.55, 0.47, 0.38), a bronze.
   - The Google top-down and the oblique show a pale beige-grey standing seam, about (0.72, 0.66, 0.57).
   - Lighten it. The seams are visible in the aerial, so keep them.
9. **Same-material coplanar or overlapping faces.** These cause no visible flicker, but they double faces in the
   collider and the shadow:
   - The W/E end fins at v = MV ± 11 × 1.425 = −392.65 / −361.3 sit inside the corner posts, with coincident outer faces
     at w = 0.65 (about 3.1 m² per corner, `FAC_WEST/EAST_Fins` against `FAC_SOUTH/NORTH_Fins`). Drop k = ±11 on W/E;
     the corner posts already cover them.
   - The `FAC_*_Bars` top bar (37.8–37.9) bottom face is coplanar with the `M_Parapet*` bottom (2.4–4.65 m²). This goes
     away with defect 1.
   - `M_Cornice*` against `M_Parapet*`: 0.65–1.16 m² at 39.5.
10. **NW deck vent.**
    - `ROOF_DeckVent_NW` (u 232.45–233.65, v −363.5…−362.3, 37.95–39.2) rests on 2 lidar returns only.
    - It is not visible in the Google top-down at that corner.
    - It is harmless; keep it or drop it.

## Not defects (checked)

- **Fin rhythm and section.** 41 fins per long side and 23 per end at 1.425 m with a fin on each centre line, from the
  lidar phase fit in NOTES. In Street View the fin face against the glass gap (about 0.35 against 1.05 m) and the
  wedge section are consistent. I did not count end to end and found nothing that contradicts it.
- **Floor rhythm.** In Street View from Frew St I counted four storeys of glazing below the cap. Each has a tall vision
  light, two short lights with transoms, and a pale-teal opaque band at the slab, plus a teal base light at the
  ground. This matches FLOORS 22.5 + 3.875 k and T1/T2.
- **North entrance.** Four door bays under the canopy, k = −8…−4, centred under the canopy. These match the 2017 pano
  under the canopy. The diamond-lattice door grilles are not modelled, which is acceptable at this budget.
- **Canopy.** A thin flat-topped blade with a silver tapered edge and a dark perforated inverted-hip soffit on one pier,
  about 3.5 m above the plaza. This matches Street View 2017. The canopy runs through fins k = −8…−3: 0.39 m² of exact
  overlap with `FAC_NORTH_Fins`, which is where the real canopy meets the fins, so it is acceptable.
- **Ridge vent and the worst DSM cells.** These are explained above.
- **Cap.** 0.5 m deep (39.5–40.0) and about 1.5 m wide. In Street View it is thin and white, with its soffit visible
  from below. This matches the model.
- **Ground contact.**
  - fins: 0.29–0.36 m below the DEM
  - glass, spandrel and plinth: 0.37–1.09 m below
  - steps: 0.25–0.35 m below
  - pier: 0.30 m below
  - The west-end concrete plinth (grade 21.7 against floor 22.5) is intended.
- **Budgets.** `hero.mjs stats` is ok:
  - triangles 6,898 / 60,000
  - glass naming ok (`MAT_GlassTeal`, `MAT_SpandrelGlass`)
  - 8 materials
  - SHADOW 164 / 3,000
  - COLLIDER 4,020 / 16,000
  - no `SIGN_` panels, and none is needed: no lettering was visible on the facades, the canopy or the pier in the views
    I used
- **Normals.** I did not run a separate normals check. I checked the code instead: every solid is built by `MB.convex()`
  (faces flipped away from the centroid) or by `convex_hull` + `recalc_face_normals`, and every single-sided panel by
  `MB.poly(..., out)`. None of the renders shows a culled face. The canopy soffit renders black under the canopy only
  because Workbench's studio light comes from above.

## Fixes after review (export pass)

All fixes are scripted. To rebuild, run `massing.py` and then `facades.py` in one headless call:
`blender -b blender/hunt_library.blend --python .../src/massing.py --python .../src/facades.py`.
`facades.py massing_edits` is now idempotent: it removes any old `M_Parapet*` and rebuilds the cap and the curb by name.

| # | Defect | Fix |
|---|---|---|
| 1 | Closed crown (high) | Removed `M_ParapetS/N/W/E`. In their place, `M_DeckCurbS/N/W/E` (glass line to the parapet inner edge, 37.9 to 38.40, membrane top) and a full-length aluminium head bar in `FAC_*_Bars` (37.78 to 38.47). Between the fin tops it is now open from 38.47 to 39.5 under the unchanged cap (`M_Cornice*`, 39.5 to 40.0). The fins and corner posts still run up to 39.52. In the eye-level Frew St render, sky shows between the fin tops. |
| 2 | Penthouse walls too far out (high) | `massing.py`/`facades.py`: HU0..HV1 = 235.3 / 284.3 / −387.2 / −366.9, walls 37.8 to 42.45, eave 42.45, ridge 44.17 along v −377.05, ridge ends u 245.45 / 274.15. Walls, mullions (0.7125 m module, 190), seams (224) and hip caps are rebuilt on the new rectangle. The window band now runs to 41.80. New `ROOF_Penthouse_Sunshade` (ROOF_DETAIL, `cm_collide 0`, MAT_AluminiumPanel): it runs from the new walls out to the old outline at 41.95 to 42.10. It has a 0.25 m outer fascia, an inner beam, slats 0.08 m wide at a 0.3 m pitch parallel to the walls (18 runs), and cross ribs on the 1.425 m module (102). |
| 3 | Glass behind opaque bands (medium) | The single glass quad per face is replaced by per-floor strips that cover only the glass that shows: F+0.08 to F+T2; on the ground floor, base-light top to T2; in door bays, door head to T2. There is now no glass behind a spandrel or plinth. The penthouse head panel stops at 42.15, under the roof-slab edge (42.15 to 42.45), so those two no longer overlap. The overlap check (`overlap_check.py`, gap < 6 cm) no longer reports any glass-behind-opaque pair. Its remaining pairs are buried: fin backs against the back of the stair landing and the north threshold below grade, plus the bar corner joints of 0.18 m² noted before. |
| 4 | Aluminium too dark/metallic (medium) | MAT_AluminiumPanel = (0.86, 0.87, 0.88), metallic 0.2, roughness 0.35. The value is the same in `massing.py` MATS and in `facades.py` mat(). |
| 5 | North door sills (low) | The plinth now runs full width, under the door bays too. New `FAC_NORTH_Threshold`: a concrete slab in front of door bays k = −8…−4, from the wall to w 1.5, top 22.5, bottom DEM−0.3. |
| 6 | Canopy pier (low, moderate confidence) | Not changed. It needs the 2017 entrance panos re-measured, and this pass made no imagery session. |
| 7 | South entrance (low) | The stair now spans bays k = −13…−11 (3 bays), with door bays at k = −13 and −12. The rise is still set by the DEM: sidewalk 21.96 to floor 22.5 gives 4 risers. The landing front is 3 cm behind the fin faces, and the step and planter ends are clear of the fins. No handrail. |
| 8 | Roof colour (low) | MAT_RoofMetal = (0.72, 0.66, 0.57). |
| 9 | Coplanar overlaps (low) | Dropped the W/E end fins k = ±11, leaving 21 per end. The bar/parapet and cornice/parapet pairs went away with fix 1. |
| 10 | NW deck vent (low) | Kept. It is harmless. |

Every mesh still gets box-projected UVs (1 unit = 1 m) from `box_uv()` in both scripts.

Verify after the fixes was run with
`--accept-iou "lidar-only cells are trees and shrubs outside the cap outline (west shrub mound, Frew St tree line, NE crown, east-end trees); the building outline itself fits"`:
- roof median 0.092 m (was 0.080), p95 0.170 m (was 0.139), bias −0.091
- `iou_lidar_tolerant` 0.8861 (unchanged; waived)
- 0 model-only cells, gate ok

The new worst cells (model 38.0 against DSM 42.4 to 42.5) are rays that fall between the sunshade slats onto the deck.
The 1 m max-surface DSM records the slat and eave tops there. This is expected for a partly open lattice, and the
p95 is unaffected. The ridge-vent cells from the review are no longer among the 15 worst.

Budgets (`hero.mjs stats`):
- triangles: 8,184
- materials: 8
- SHADOW: 164
- COLLIDER: 5,520, no collapse
- glass naming: ok

Pack: 268.8 kB, 8 meshes / 8 primitives, glass ids 94 open / 34 punched, ok.

The check renders (Workbench, under the render lock) are in the session scratchpad:
`C:/Users/Rohan/AppData/Local/Temp/2fdc9845b22cef31/b1493a90-af6b-4215-8953-6ea953df74a2/scratchpad/hlfix/`
(crown_s, crown_up, pent_sw, eye_frew_sw, eye_s_door, eye_n_entry, ...).
