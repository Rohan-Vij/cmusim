# Hamerschlag Hall: independent fidelity review

Reviewer pass 3, 2026-12-02. I reviewed the model only and changed nothing. The .blend was never saved, and all my
renders and probes ran from scratch scripts outside the repo. The renders went through `render-lock.mjs`.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are the campus grid G from NOTES.md
(TH = −15.5°). Model: `HAMERSCHLAG_HALL` in `blender/hamerschlag_hall.blend` (149 objects, 26,732 tris, 16 materials),
built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me (identical to `hero/verify.json` / `hero/stats.json`), plus:
  - a raw-point radial profile around the drum axis (−121.64, −288.18), in 0.5 m rings
  - raw-point boxes over the roof vents and the gutter decks
  - a coplanar-overlap scan: triangles from different objects with different materials, the same normal, a plane
    offset ≤ 3 cm and a sampled overlap area
  - a signed-volume check of every closed component (no inverted components)
  - a DEM check under the bottom vertices of every object
- Blender WORKBENCH renders:
  - top-down, and 8 obliques (heading 0–315° every 45°, tilt 40°, 130 m, 35 mm, target (−104, −290, 18)), each also
    with backface culling on (no holes)
  - comparison cameras: on the Mall axis (u 80, eye 16.2, 50 mm), across Junction Hollow (u −175, 50 mm), close
    tower views from the W and the SE, the lower court, the Mall-level plaza, and the north service court
- **HABS drawings, Machinery Hall Tower, 1966** (Library of Congress, public domain; Wikimedia Commons
  `HABS PA,2-PITBU,24A-` sheets 2, 3 and 4; loc.gov/pictures/item/pa0044.sheet.00002a). They give the tower top
  plan (33′-4″ = 10.16 m crown diameter), the section-AA plan (12 piers around a spiral stair and the flue), the
  W / E / N elevations, and section B-B. **They belong in the manifest's `sources`.**
- Published photos (Wikimedia Commons, viewed only):
  - "Hamerschlag Hall, Carnegie Mellon University, 2023-04-27, 02": the Mall front on axis, with the tower behind
  - "Hamerschlag Hall (5598665188)": the Mall axis, 2011
  - "Pittsburgh cmu hammerschlaghall": the hollow (W) side over Roberts Hall, tower close
- Google Maps 3D (viewed only): an oblique from the W (heading 90, two zooms), one from the SSW (heading 0), and a
  top-down. Other headings would not load (grey tiles).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median \|r\| 0.116 m, p95 0.645 m, bias −0.06, model-only cells 0, model max z 48.92 against DSM 48.97. The tower stage heights agree with the HABS elevations to about 0.3 m (attic 30.6–33.8, arcade base 36.1, crown 48.9 scaled from the 10.16 m crown plan). Two local misses: the drum deck is 0.5 m high (46.5 against 46.0 lidar), and the S-wing vent is 0.8 m high. |
| Massing | 4 | Hipped hollow-side pavilions either side of the square tower, the long gabled E wing to the Mall, and the arcade band with its terrace all match the Google top-down and the W / SSW obliques. The crown is a little too fat (r 2.9 against about 2.6). |
| Tower ("the domed tower") | 3 | Correct: 12 round arches (HABS plan AA has 12 piers), the stage heights, the cornice radius and the railing. Wrong: the crown is soot-dark with a large black hole, but it is cream and capped. The drum deck sits 0.5 m high. The attic has blank panels where HABS shows small windows. Coplanar caps z-fight on all three tower decks. |
| Mall front (E gable) | 4 | Matches the 2023 photo closely: cream pediment, green copper raking cornice, vertical tympanum panels, horizontal cornice only over the doubled corner pilasters, the great arch with a tiled half-dome exedra, the door surround and the arched lunette. Missing: the two narrow windows that flank the door, and the podium + lower stair flight in front (outside the footprint). |
| Hollow-side (W) facades | 4 | 6 arched top-storey bays per wing over rectangular rows, the tower's big arch with a roundel and the flanking narrow windows: all match the W photo and the Google oblique. Small differences: the arch glazing, possibly single rather than paired slits, slender pipe vents rather than brick stacks, and the green eave gutter. |
| N / S / E (plaza, court) faces | 4 | Pass 2 built these from Street View. My plaza and court renders agree with its description (8 two-storey bays with green spandrels, 10 arched band windows). I found nothing in the photos that contradicts them, but no new imagery resolves them better. |
| Roofs | 3 | The roof planes are lidar-true. Problems: z-fighting caps on the tower roof, the attic and the drum deck; the terrace paving 3 cm over the band roof; the S-wing "chimney" is really a long, lower vent housing; the wing eaves lack their copper gutters. |
| Ground contact | 4 | Nothing floats. Every wall reaches below the DEM. The S porch door sill is 6.85 against grade 6.57–6.78. The exedra floor (16.43) and the band arches sit on their courts. The Mall entrance is missing its lower flight (DEM 15.4 at u 13–22, then 14.1 from u 25). |
| Model quality (web) | 3 | 26.7k tris, budgets ok, glass naming ok, `SIGN_1` is a proper note, normals ok (no inverted closed components, no holes with culling). However, about 710 m² of exactly coplanar faces with different materials sit on the hero tower, and 395 m² more sit 2–3 cm apart. With the sim's camera (near 0.1, no log depth) these will flicker. The collider is 7,752 / 8,000, which is tight. |

## Lidar metrics

`hero.mjs verify hamerschlag_hall` (re-run 2026-12-02; identical to `hero/verify.json`):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.116 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.645 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.059 m | |
| iou_lidar (raw) | 0.912 | |
| iou_lidar_tolerant | **0.9484** | ≥ 0.97 ✘ (gate 0.95 ✘): **needs the waiver** |
| iou_osm | 0.681 | (the OSM ring is wrong here, NOTES §Frame) |
| cells lidar-only > 1 m | 160 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 48.92 / 48.97 | |

My own checks:

- **IoU waiver: I endorse it.** I converted the verify sample cells to G:
  - (−104, −268) → (u −28.6, v −286.0): Scott's Bertucci pavilion
  - (−103, −251) → (u −32.2, v −269.4): Scott's bridge deck, 3 m N of the N wing
  - (−133, −283) → (u −52.6, v −308.2): the Roberts link at the tower foot
  - (−137, −327) → (u −44.6, v −351.7): S of the S porch, site stairs

  All are neighbours or landscape, as `src/iou_cells.py` says. The NOTES waiver text stands.
- **Drum radial profile** (raw points, z > 34):

  | r (m) | n | median z | p90 | max | reading |
  |---|---|---|---|---|---|
  | 0–1.5 | 62 | 48.89–48.92 | 48.97 | 49.03 | **covered crown top at 48.9**: not an open flue |
  | 2.0–2.5 | 529 | ~46.1 | 48.8 | 49.4 | crown edge (r ≈ 2.5–2.7) |
  | 3.0–4.5 | 1,835 | **45.95–46.05** | 46.05 (3.0–3.5) | 47.3 | **flat drum deck at 46.0**; railing tops 47.1–47.35 |
  | 5.0 | 438 | 35.5 | 45.98 | 47.35 | cornice edge ≈ r 5.2 |
  | 5.5–6.5 | 758 | 34.25–34.31 | | | attic roof (model 34.4, fine) |

  So the model's deck at 46.5 (`M_DrumCornice`, `F_Drum_CorniceLip`) is 0.5 m high, and the black `F_Stack_Flue`
  disc (r 2.35) sits where the lidar sees a solid top.
- **Roof vents** (raw points, G boxes):
  - N wing (u −45…−43, v −282…−280 and −289…−287): max 26.73 / 26.99, against `F_Roof_Chimney0/1` tops 26.99 ✔
  - S wing (u −45…−43, v −331…−329): max 26.75, against `F_Roof_Chimney2` 26.99 ✔
  - S wing (u −43…−40, v −338…−333): median 26.28, max **27.26**, elongated over 5 m in v. `F_Roof_Chimney3`
    (1.9 m square, top **28.04**) is the verify worst cell (−129, −312): model 28.04 against lidar 27.04.
- **Gutter decks** `M_WingNFlat` / `M_WingSFlat` (24.5): medians 24.39 / 24.42, p10 23.6. That is fine; the 23.6
  cells in `worst_cells` are the gutter edge.

## The "domed" tower: what it really is

NOTES says there is no hemispherical dome, and every source confirms it. HABS sections B-B and the W / E / N
elevations (1966) show:

- a 12-arch arcade (piers with engaged columns) around a spiral stair that winds round the boiler flue
- an entablature with an ornamented frieze, and a cornice
- a low parapet / railing on the deck
- a short, **flat-topped cylindrical crown**: the flue casing, with a round-headed opening on each axis and a
  cornice band at the top

The 2023 Mall photo and the hollow-side photo show the same, with today's metal railing and two antenna masts on
the crown. The domed silhouette comes from the stepped stages: square base → octagonal attic → round arcade →
cornice → narrow crown. **The model has the right composition, so do not add a dome.** What spoils it is colour and
finish (defects 1–2, 4).

## Prioritized defects

### HIGH

**1. The crown is soot-dark with a big black hole. The real crown is cream terra cotta and capped.**
- **Where:**
  - `M_Stack` (`MAT_StackDark` 0.36/0.34/0.31, r 2.9, z 46.45–48.90, centre (−121.64, −288.18))
  - `F_Stack_Band` (`MAT_StackDark`, z 48.30–48.60)
  - `F_Stack_Flue` (`MAT_Void`, r 2.35, z 48.92)
- **Evidence:**
  - The 2023 Mall photo and the W photo both show the crown the same cream as the drum, with a slightly darker top
    lip and antenna masts.
  - The Google 3D mesh reads light.
  - The lidar has 62 returns at 48.9 inside r 1.5, so the top is covered, not an open 4.7 m hole. From any raised
    view the model reads as a dark smokestack, which is the opposite of the landmark.
- **Fix** (`facades.py`, drum section):
  - `M_Stack` and `F_Stack_Band` → `MAT_TerraCotta`.
  - Cap the top at 48.90 with a `MAT_RoofMembrane` disc.
  - If a flue is wanted, use a small `MAT_Void` disc r ≈ 1.2 (HABS section B-B flue ≈ 2.35 m across) at least
    0.10 m above the cap, not 2 cm.
  - Optionally add a short mast or two (`cm_collide = 0`, `_DRUM_DETAIL`).

**2. Coplanar caps with different materials z-fight on all three tower decks.**
- **Where:**
  - `F_Tower_Cornice2` (solid octagon slab, top 30.90, `MAT_TerraCotta`) against the `M_TowerBase` roof
    (`MAT_RoofMembrane`, 30.90): **432 m²**. `F_TowerN/S/W_Skin` tops also sit at 30.90 under it (≈15 m²).
  - `F_Tier_Cornice` (top 34.40, TerraCotta) against the `M_TowerTier` top (RoofMembrane, 34.40): **193 m²**.
  - `F_Drum_CorniceLip` (top 46.50, TerraCotta) against the `M_DrumCornice` top (RoofMembrane, 46.50): **86 m²**.
- **Effect:** offset 0.0 cm. These are separate pack meshes, so with the sim camera (near 0.1, far 4000, no
  logarithmic depth, `src/main.ts:142`) the whole tower roof, the attic ring and the drum deck shimmer from every
  raised or aerial view.
- **Fix:** build the cornice / tier-cornice / lip trims as **rings**: an outer band from the wall line out to the
  lip, with no interior cap. Alternatively, delete their top faces inside the massing outline, so the only horizontal
  surface inside is the massing roof. Do not just nudge by 1–2 cm (see defect 3).

### MEDIUM

**3. Near-coplanar layers (2–3 cm) will still depth-fight at distance.**
- **Where:**
  - `F_Roof_TerracePaving` (top 15.75, `MAT_Concrete`) over the `M_SouthBand` roof (15.72, `MAT_RoofMembrane`):
    **378 m²**, visible from the Mall plaza, Porter / Wean and the tower.
  - `F_Stack_Flue` 2 cm over the `M_Stack` top: **17 m²** (folds into defect 1).
  - `F_MallE_Door` glass 3 cm in front of a `MAT_DarkBronze` plane of `F_MallE_Trim` (5 m², near (−73.9, −301.7, 18.9)).
- **Effect:** at 24-bit depth and near 0.1, the depth step is about 2.4 cm at 200 m.
- **Fix:**
  - Delete the band's roof face (the paving covers it) or give it `MAT_Concrete`.
  - Fix the door by dropping the bronze backing face, or move it ≥ 0.10 m behind the glass.

**4. Drum deck and railing 0.5 m too high; crown slightly too fat.**
- **Where:**
  - `M_DrumCornice` (44.95–46.50)
  - `F_Drum_CorniceLip` (46.15–46.50)
  - `F_Drum_Rail` (46.50–47.56)
  - `M_Stack` (r 2.9, from 46.45)
- **Evidence:**
  - Lidar ring r 3.0–4.5: deck median 45.95–46.05 (n ≈ 1,800); railing tops 47.1–47.35; crown edge r ≈ 2.5–2.7.
  - HABS: crown 33′-4″ plan scales the body to r ≈ 2.4 and the cap to r ≈ 2.66; the cornice top scales to ≈ 45.6–46.0.
- **Fix:**
  - Deck / cornice top 46.0 (lip 45.65–46.0).
  - Railing 46.0–47.3.
  - Crown body r 2.55 from 46.0 to 48.5, with a cap / cornice band r 2.75 at 48.5–48.9.
  - Keep the arcade (36.3–45.0) as is.
  - Re-run verify: the median should not move and the drum cells will improve.

**5. Octagonal attic: blank panels where HABS shows windows; the W face has a pediment.**
- **Where:**
  - `F_Tier_Panel0/2/4/6` (raised panels on the axis flats, 31.7–33.6)
  - `F_Tier_Scroll1/3/5/7`
  - `M_TowerTier` (30.85–34.4, apothem 7.8)
- **Evidence:**
  - HABS E and N elevations: a brick attic with a stone base and cornice and **small square windows**, five across
    each elevation (three on the axis flat, one on each diagonal in view), about 0.9 m square at about 31.6–32.5.
  - The HABS W elevation and the W photo show a low pediment over a small door / window at the centre of the
    W flat (the stair exit to the drum), between scroll consoles.
- **Fix:**
  - Replace each axis-flat panel with 3 small dark windows (`MAT_Glass` in a `MAT_TerraCotta` surround).
  - On the W flat, use a door-height opening under a shallow triangular pediment.
  - Keep the diagonal scrolls; they match the W photo.
  - All of this goes in `_TOWER_DETAIL` / `cm_collide = 0`, because the collider has little room left.

**6. Mall entrance: the podium and lower stair flight are missing.**
- **Where:** in front of the Mall gable on the axis v −310.15, u 13.3…25, world from about (−67, −305) to (−55, −311).
- **Evidence:**
  - 2023 photo: an upper flight (about 1.7 m) between granite cheek walls in the arch, then a podium / landing the
    full width of the pavilion, then a narrower lower flight (about 1.3 m) flanked by two pedestal blocks down to
    the Mall walk.
  - DEM: 15.3–15.45 at u 13–22, then 14.30 at u 25 and 14.1 beyond.
  - Today the sim has a 1.1 m terrain ramp where the real thing has steps, on the building's front door axis.
- **Fix:** either add a podium slab (top about 15.4, u 13.3–22, the pavilion width) and a lower flight u 22–25 down to
  14.1 with two pedestal blocks (collidable, `MAT_Concrete` / granite), or record it as a `landscape-area` hand-off.
  It lies outside the OSM footprint, so the landscape route is reasonable. Say which in the manifest notes.

### LOW

7. **The S-wing "chimney" is a long, lower vent housing.**
   - `F_Roof_Chimney3` / `F_Roof_ChimneyCap3` at (u −41.6, v −335.5), world (−129.7, −312.2), top 28.04.
   - The lidar feature spans u −43…−40, v −338…−333 with max 27.26 (median 26.3). This is verify's worst cell.
   - Replace it with a box about 3 × 5 m, top 27.0, in `MAT_AHU` or `MAT_MetalRoof`.
   - The W photo also shows the N-wing vents as **slender light pipes**, not brick stacks. Consider round
     `MAT_AHU` pipes r ≈ 0.3 for `F_Roof_Chimney0/1` (keep tops 26.7–27.0).
8. **Drum frieze ornament missing.**
   - HABS and the 2023 photo show a frieze of square panels with saltire / rosette ornaments between the arch heads
     and the cornice. The model has a plain `F_Drum_Architrave` band (44.55–45.05) and plain drum above the arches.
   - Add 24 shallow raised panels (12 rosettes over the piers, 12 plain panels) at about 43.6–44.4, in `_DRUM_DETAIL`.
9. **Exedra: the narrow windows flanking the door are missing** (already an open point in NOTES).
   - The 2023 photo shows a tall slit window either side of the door surround, in the tile lining.
   - About 0.5 × 2.6 m each, either side of `F_MallE_Door` (−73.7, −301.4), `MAT_Glass` in a `MAT_TerraCotta`
     surround, `cm_collide = 0`.
10. **Tower W arch glazing and flanking slits.**
    - The W photo shows the big arch as a deep recess whose head holds **twin round-headed lights** over a pane grid.
      `F_TowerW_Arch_0` is a single arched sash.
    - The flanking narrow windows (`F_TowerW_Slit17_*`, `F_TowerW_Slit22_*`, arrays of 2) read as **single** windows
      per level each side in that photo.
    - Confidence is low (small, backlit photo). Check a closer image before changing the slit count.
11. **Hollow-side wing eaves lack the green copper gutter.**
    - The W photo shows a green eave line on both pavilions, like the E wing (`F_EastN_Trim` / `F_EastS_Trim` use
      `MAT_CopperPatina`).
    - Add the same gutter strip to the eave part of `F_WingNW/SW/NN/SS/NE/SE_Trim` (z ≈ 22.6).
12. **Arcade arches have no base rail.**
    - HABS shows a low balustrade / rail band across the foot of every arch (≈ 36.3–37.2).
    - Optional: a thin `MAT_TerraCotta` band or `MAT_DarkBronze` rail inside each opening, in `_DRUM_DETAIL`.
13. **Collider headroom.**
    - `COLLIDER_HAMERSCHLAG_HALL` is 7,752 / 8,000.
    - Every fix above that adds geometry should go in a `_DETAIL` collection or carry `cm_collide = 0`, except the
      podium / steps of defect 6 (if modelled here).
    - Re-run `hero.mjs stats` after the fixes.

## Not defects (checked)

- **No dome.** HABS sections and elevations, two photos and the lidar centre returns all show a flat-topped crown
  over a round arcade. See the section above.
- **Arcade count.** There are 12 arches. HABS plan AA has 12 piers, and 5–6 arches show across each elevation and
  photo.
- **Tower stage heights.** Scaled from HABS (crown plan 10.16 m): attic 30.6–33.8, arcade base 36.1, crown top 48.9.
  The model has 30.85–34.4, 36.3 and 48.9.
- **Hollow-side wings.** 6 arched top-storey bays on each W face, hipped roofs and eave 22.6. They match the W
  photo and the Google W oblique.
- **Mall front composition.** Pediment, raking copper, tympanum panels, broken horizontal cornice, doubled corner
  pilasters, the exedra with red tile and the lunette all match the 2023 photo.
- **Normals.** No closed component is inverted, and the culled obliques show no holes.
- **Ground contact.**
  - All skins and the massing reach below the DEM.
  - The S porch door sill is 6.85 against grade 6.57–6.78.
  - Bottoms above the DEM are windows, upper skins over plinths, or the band / terrace stack. None floats.
- **Budgets.** `hero.mjs stats` is ok:
  - triangles 26,732 / 60,000
  - glass naming ok (`MAT_Glass`, `MAT_SkylightGlass`)
  - `SIGN_1` is a "(…)" note
  - SHADOW 580 / 3,000
  - COLLIDER 7,752 / 8,000

## Fixes after review (export pass, 2026-12-02)

All fixes are scripted: `src/massing.py` (heights, crown) and `src/facades.py` (everything else), re-run with
`blender -b blender/hamerschlag_hall.blend --python blender/reference/hamerschlag_hall/src/facades.py`.

| # | Defect | Fix |
|---|---|---|
| 1 (high) | Soot-dark crown with a 4.7 m black hole | `M_Stack` is now `MAT_TerraCotta` walls with a solid `MAT_RoofMembrane` top at 48.9. `F_Stack_Band` became `F_Stack_Cap`, a `MAT_TerraCotta` ring (r 2.75 to 2.55, 48.5-48.9, no cap). The flue is a small dark stub (r 1.1, 48.85-49.05) with a `MAT_Void` top 0.15 m above the crown. |
| 2 (high) | Coplanar caps on the three tower decks | New `ring_band()` helper: each trim is an outer wall plus top and bottom annuli from the lip in to the wall line, with no interior cap. Rebuilt as rings: `F_Tower_Frieze`, `F_Tower_Cornice1/2` (in to the TB outline), `F_Tier_Base`, `F_Tier_Cornice` (in to apothem 7.8), `F_Drum_CorniceLip` (in to r 5.25), and also `F_Drum_PlinthCap` (in to r 5.3, same-material overlap of 87 m²). |
| 3 (med) | Near-coplanar layers | `F_Roof_TerracePaving` removed; the `M_SouthBand` roof face is now `MAT_Concrete`. The Mall door and transom moved 0.10 m forward, so the glass is 0.13 m in front of the bronze backing. The flue is covered by fix 1. Also fixed: the `F_PlinthN_Trim` coping no longer caps over `M_PlinthN` (top only from w -0.35 to 0.12), and the band sill course was lowered 5 cm off the window sill noses. |
| 4 (med) | Deck 0.5 m high, crown too wide | `Z_CORN` 46.5 → 46.0 (`M_DrumCornice` 44.95-46.0), lip 45.65-46.0, rail 46.0-47.3 (rails at 46.74 / 47.24). Crown body r 2.9 → 2.55 (45.95-48.9) with the cap band r 2.75 at 48.5-48.9. Arcade unchanged. |
| 5 (med) | Blank attic panels | `F_Tier_Lights` (`_TOWER_DETAIL`, no collision): three 0.9 m square `MAT_Glass` lights in `MAT_TerraCotta` surrounds (z 31.6-32.5) on the N, E and S flats. The W flat has two lights flanking a 1.0 x 1.7 m dark door with a terra-cotta surround under a shallow triangular pediment. |
| 6 (med) | Missing Mall podium and lower flight | `F_MallE_Podium` (collidable): a `MAT_Concrete` landing the full 21.5 m pavilion width, from the gable to G u 22.0 with its top at 15.4. A 10 m wide lower flight runs u 22-25 down to the DEM foot at 14.3 (7 risers of 0.157 m), flanked by two terra-cotta pedestal blocks capped at 16.15. The upper flight in the arch now starts on the landing (15.4 → exedra floor 16.43). |
| 7 (low) | S-wing "chimney" is a vent housing; N-wing vents are pipes | `F_Roof_Chimney3` became `F_Roof_VentHousing`, a `MAT_MetalRoof` box over u -43..-40, v -338..-333 with its top at 27.0. Chimney0/1 became `F_Roof_Vent0/1`, pairs of `MAT_AHU` pipes r 0.3 with tops at 26.95 (no collision). Chimney2 is unchanged. |
| 8 (low) | Plain colonnade frieze | `F_Drum_Ornament` (`_DRUM_DETAIL`): 12 raised panels with diamond rosette bosses over the piers and 12 plain panels over the arch crowns, z 43.8-44.5. |
| 9 (low) | Exedra slit windows | `F_MallE_ExedraLights`: two 0.5 x 2.6 m `MAT_Glass` lights in terra-cotta surrounds on exedra facets 3 and 8, flanking the door (no collision). |
| 10 (low) | Tower W arch | `F_TowerW_TwinHeads` (`_TOWER_DETAIL`): a terra-cotta tympanum inside the reveal turns the arch head into twin round-headed lights over a central mullion. The slit counts are unchanged (low confidence; needs a closer photo). |
| 11 (low) | Wing eave gutters | `F_<wall>_Gutter`: a `MAT_CopperPatina` strip on all six hollow-side wing walls (WingNW/SW/NN/NE/SS/SE), no collision. |
| 12 (low) | Arch-foot balustrade | `F_Drum_Balustrade` (`_DRUM_DETAIL`): a 0.65 m terra-cotta band inside each of the 12 openings. |
| 13 (low) | Collider headroom | All new detail is `cm_collide = 0` or in a `_DETAIL` collection. The podium and steps are the exception, because people walk on them. |

A scratch scan (horizontal up-facing faces from different objects within 5 cm of each other in z and overlapping
in plan) now finds only faces enclosed inside `M_DrumCornice` (the architrave and core tops at 45.0-45.05) and
two 1.4 m² same-material corner caps at the east wing eaves. Workbench renders of the tower from the SE, from
above, and from the W and the Mall axis show no flicker.

Checks after the fixes:
- `hero.mjs verify --accept-iou`: `iou_lidar_tolerant` 0.9484, unchanged and still only neighbours. Roof
  median |r| 0.118 m, p95 0.627 m (was 0.645), `cells_model_only_beyond_1m` 0, model max z 49.05 (flue stub)
  against DSM 48.97. The old worst cell (S-wing vent, +1.0 m) is gone.
- `hero.mjs stats`: 28,345 triangles, shadow 580, collider 7,762 / 8,000, not collapsed.
- `hero.mjs pack --glass-id`: 686.9 kB, 8 meshes / 15 primitives, 28,335 triangles, collider 7,754, ok.
