# Spirit House (`spirit_house`, OSM way/27591497): massing notes for the facade pass

CMU housing at **5170 Margaret Morrison St**, on the S side of the street between Woodlawn Apartments (E, 7 m away)
and the Roselawn Terrace houses (W). The task brief gives 1920, 2.5 storeys, brick, ~123 m2 and ~13 m. The ~123 m2 is
the OSM outline. The lidar body is 8.00 x 13.43 m = 107 m2, plus a 5.9 x 2.95 m front porch. The ridge is 13.0 m above
the street-side grade (16.9) and 9.8 m above the rear grade (20.2). No architect or published drawings were found.
Street View on Margaret Morrison St (Nov 2024, camera at world (633.5, -279.5), heading 155) shows the street front
clearly. Google 3D obliques (8 headings at 62 m, plus top-down) show the roof, both dormers, the rear gable and the
red porch roof. The W side and the rear are under tree canopy (crowns z 31-39).

**The house is a front-gable 2.5-storey buff-brick house.** The 42 deg gable faces the street (NNW). A full-height
**two-storey front porch** spans most of the street front under a low red shed roof. It has an arched brick loggia
below and an open porch above. Each long side has a big **shed wall dormer** springing from the ridge, the E one
toward the front and the W one toward the rear. A small brick **chimney** sits on the E dormer face. A steel
**fire stair** runs up the E side of the porch.

## Frame

`G` = world rotated **+29.5 deg** (CCW): u = x cos + y sin, v = -x sin + y cos. In world terms, x = u cos - v sin
and y = u sin + v cos.
- **+u = ENE**, toward Woodlawn / Forbes Ave. **+v = NNW**, toward Margaret Morrison St. The ridge runs along v.
- Faces: **N** = street gable (faces compass 330.5 deg), **E** = toward Woodlawn, **S** = rear gable, **W** = toward
  Roselawn Terrace.
- The OSM outline is drawn at 25.0 deg, but the roof says 29.5. At 25 deg the z 28 contour of each slope drifts
  0.5 m over 7 m. At 29.5 deg it drifts < 0.1 m (`src/contour.py`). Margaret Morrison St runs at 29.8 deg, and
  Woodlawn Apartments (`woodlawn_apartments`) uses 29.1.
- The OSM outline is also 3.4 m too far toward the street. OSM is v -581.8..-566.7; the lidar body is
  v -583.83..-570.40. Do not trust the OSM outline for anything.

Analysis tools in `src/`, all on `_pts.npy` (ref.json points, written by `frame.py`):
- `grid.py`: max / p90 / spread / count maps at any angle and cell size.
- `planes.py`: RANSAC plane over a G window.
- `contour.py`: per-slice slope fits, used to find the frame angle.
- `edges.py`: main planes, eave edges and wall-face returns per v slice.
- `dormers.py`: dormer planes and extents, chimney.
- `audit.py` (Blender, read-only): classifies lidar-only cells, plus a raw-point roof check.

## Massing objects (`SPIRIT_HOUSE_MASSING`, 9 objects, 104 tris)

| Object | Grid G | z | Evidence |
|---|---|---|---|
| `M_Main_Walls` | u 407.60..415.60, v -583.83..-570.40 | base 16.23 -> 26.37 | Wall-face returns (z 19.5-25): W 407.5-407.7, E 415.45-415.75. S: 51 returns at v -583.80..-583.86. N gable above the porch roof: 40 returns at -570.30..-570.45. |
| `M_Main_Roof` | eaves u 407.40 / 415.85, verges v -584.15 / -570.10, ridge u 411.62 | eave 26.21, ridge 29.95 | E plane z = 393.03 - 0.8821 u (369 inliers, mad 0.04, 41.4 deg). W plane 41.7 deg at the rear, 39.7 at the front. Ridge cap: 134 points, p95 29.95. Eave-edge medians 415.85 / 407.40. Verge points end 0.30 m past both gable walls. |
| `M_Dormer_E` + `_Roof` | u 411.62..415.60 (face in the E wall plane), roof to u 415.80; v -575.40..-570.40 | roof z = 140.516 - 0.2686 u: 29.95 at the ridge -> 28.89 at the face, 28.84 at the edge | 287 inliers, mad 0.028, 15 deg. The N cheek is flush with the street gable wall (dormer points to v -570.45). The main eave and gutter carry on below the dormer face (returns z 26.2-26.5 at u 415.5-416.1). |
| `M_Dormer_W` + `_Roof` | u 407.60..411.62 (face in the W wall plane), roof to u 407.45; v -581.05..-575.15 | roof z = -89.820 + 0.2910 u: 29.95 at the ridge -> 28.77 at the edge | 268 inliers, mad 0.024, 16 deg. Dormer points run v -581.11..-575.00; the main slope resumes at -575.25. Its N half is under the W canopy. |
| `M_Chimney` | u 415.05..415.85, v -573.40..-572.25 | 28.0 -> 30.05 | 25 flat-topped returns, z 29.93-30.13 (p50 30.04). No wall returns below it on the E face, so it is a stack rising through the E dormer at its face, not an outside chimney. |
| `M_Porch` | u 409.25..414.25, v -570.40..-567.95 (pier lines) | base 16.23 -> 26.01 | Closed placeholder for the open porch. Pier returns z 19-23 at u 409.24-409.48, v -567.93..-568.10 (the NW pier). **Open it in the facade pass.** |
| `M_Porch_Roof` | u 408.80..414.70, v -570.40..-567.45 | top z = -64.077 - 0.0130 u - 0.1686 v: 26.74 at the gable wall -> 26.24 at the front, 0.30 slab | 194 inliers, 9.6 deg, falling to the street. The front edge is p1 -567.47. The E edge is at 414.70. The W edge is under canopy and set from the NW pier plus the E side's 0.45 m overhang. |

World anchors (x, y):
- Walls: NW (635.64, -295.74), NE (642.60, -291.80), SE (649.21, -303.49), SW (642.25, -307.43).
- Porch roof front corners: NW (635.23, -292.58), NE (640.36, -289.68).
- Chimney centre: (643.66, -293.98).

Ground (DEM, bilinear):
- 16.9-17.0 in front of the porch and 17.0-17.2 along the street gable.
- It rises steadily to 19.8-20.3 along the rear gable, a 3.2 m fall front to back.
- The W side is a little higher than the E side (W 17.1 -> 20.8, E 17.2 -> 19.6).
- The base is 16.23 (DEM min within 1.5 m of the porch, minus 0.5), so the rear walls run 4 m into the ground.

## Elevations, materials, openings (for the facade pass)

- **Walls:** buff / tan **brick** with darker mortar lines. `MAT_BrickBuff` (0.55, 0.45, 0.32) has the same name and
  colour as Woodlawn next door. The porch piers, arches and chimney are the same brick. Whether a stone course caps the loggia
  plinth could not be made out.
- **Main roof and dormer roofs:** dark grey asphalt shingle, `MAT_RoofShingle` (0.30, 0.29, 0.28), the shared name.
- **Street gable (N) above the porch roof:** grey shingle siding (`MAT_SidingGrey`), with small eave returns at
  both corners. A centred **triple attic window** with white trim sits just above the porch roof (sill about 27.0).
  The verge overhangs 0.3 m with a white/grey rake board. The massing gable triangles sit on the verge line. The
  facade pass should move them back to the wall plane v -570.40 and add verge slabs, as `bramer_house` did.
- **Front porch (N):**
  - About 9.4 m tall from the front grade, under a low **red** shed roof (`MAT_RoofMembraneRed`, top-down and 3D).
    The roof has a deep fascia and overhangs the piers by about 0.5 m.
  - **Below:** a brick plinth about 2.5 m high (basement level, a dark name plaque on its face). On it sits the
    **loggia**: two round **brick arches** with dark metal rails between them, spanning u 409.25..414.25.
  - **Above:** an **open upper porch** with brick corner piers, a centre post, a low brick or rail parapet, and a
    porch ceiling with a light.
  - The porch is nearly centred on the front: 1.65 m of plain wall to the W of the W pier, 1.35 m to the E. The E
    strip has a single window on each floor (an AC unit on the upper one).
  - Brick steps climb from the sidewalk (16.5) on the W-centre line to the loggia. Leave them to landscaping or
    add a simple stair.
  - Levels are estimated from Street View, scaled to 9.34 m between the front grade and the porch roof, ±0.4 m:
    - The loggia floor (first floor) is about 19.6. The arches spring at about 21.6 and peak at about 22.3.
    - The upper porch floor (second floor) is about 23.0-23.3, and its opening runs up to about 25.7 (fascia
      soffit).
- **Floor levels (estimate, ±0.4):**
  - The basement is about 17.2, exposed only at the front.
  - The first floor is about 19.6, near the rear grade (20.2).
  - The second floor is about 23.0.
  - The attic is about 26.0, entirely inside the roof. The eave is at 26.21, so the two shed dormers are what make
    it a usable half storey.
- **E elevation (toward Woodlawn):**
  - Brick wall up to the 26.2 eave. Upper-floor and ground-floor windows sit in vertical pairs (Google 3D heading 270).
  - The **E dormer** (v -575.40..-570.40) has a row of windows in a face 2.5 m tall above the eave line. The
    chimney (u 415.05..415.85, v -573.40..-572.25, cap 30.05) rises through the dormer at its face. Give the
    chimney a light cap; it shows white in 3D.
  - The **steel fire stair** runs from the ground at the E of the porch, about u 414.3-416.5, v -566.8..-570, up to
    the second-floor porch level. It is open steel, so `cm_collide = 0` or a thin `_DETAIL`.
- **W elevation (toward Roselawn):** brick up to the eave. The **W dormer** (v -581.05..-575.15) has its face in
  the wall plane. Hardly anything is visible through the trees. Use window pairs matching the E side.
- **S (rear) gable:** brick wall and brick (or siding) gable. Google 3D (heading 315) shows paired windows on the
  first and second floors and an attic pair in the gable. There is a small door or areaway at the W corner (unsure).
  The rear yard is about 20.2.
- **Window module:** double-hung windows about 0.9 x 1.6 m in brick openings with stone sills, white or cream
  frames. Main gable pairs are about 2.2 m on centre.

## Lidar check (massing)

`node scripts/hero.mjs verify spirit_house`:
- `iou_lidar_tolerant` 0.5565: 153 lidar-only cells, 0 model-only cells.
- `roof_residual_median_abs` 0.169, `p95` 0.425. Only 13 cells are compared, all near the ridge and dormers. The
  bias is -0.169: the 1 m max-surface DSM sits above the cell centre on 15-42 deg slopes.
- `iou_osm` 0.60: the OSM outline is 3.4 m off and rotated, see Frame.

Raw-point roof check (`src/audit.py`): over 1993 returns on the model's roof, median |r| is **0.045 m** and p95 is
**0.214 m**. The bias is +0.015. 2.1 % of the points lie > 0.3 m under the model; those are edge and gutter
returns.

Lidar-only cells (`src/audit.py`; none of them Spirit House structure):
- **97** multi-return tree crowns (z spread > 2 m): the W canopy over the porch corner and the W dormer, crowns to
  z 38, and the S / SE yard trees.
- **4** in the Woodlawn Apartments outline.
- **21** low clutter < 4 m: shrubs on the front bank, parked cars on Margaret Morrison, the fire stair.
- **31** single-return / flat crown tops.
  - (639-641, -288): a flat patch about 4 m above grade, 2 m in front of the porch. This is the small tree in front
    of the porch in Street View (May 2024 lidar, leaf-on).
  - (646-649, -284..-291): crowns between Spirit House and Woodlawn.
  - (638-640, -307..-309): the SW yard tree.
  - The rest are scattered single returns on the street bank.

The IoU gate miss is canopy, not geometry. Pass `--accept-iou` with the classification above at export.

## Uncertainties

- **Porch W edge:** it is under canopy, so u 408.80 is inferred from the NW pier returns and the E overhang.
  Street View from u 413.7 shows the W porch side almost lined up with the W wall corner. That is consistent with a
  pier at 409.25 and the wall at 407.60, seen in perspective.
- The **porch roof** may be a shallow hip, not a pure shed. Its u slope is only -0.013/m, so it is modelled as a
  shed falling to the street.
- The **chimney** is short (cap 30.05, 0.1 m over the ridge) and may be a vent stack or flue box, not a masonry
  chimney.
- The **W dormer** face and windows are unseen, so they are assumed to mirror the E dormer.
- Floor levels and the porch's internal levels are Street View estimates, ±0.4 m.
- The rear (S) has no addition above 1.5 m. Rear steps or a stoop below lidar height are possible.

## Sources

- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024, QL1), in `ref.json`.
- OSM way/27591497 (building=dormitory, addr 5170 Margaret Morrison St, GNIS 2430793).
- Google Street View (Margaret Morrison St, Nov 2024) and Google Maps 3D: reference only, nothing saved.

## Facades (facade pass, 2026-12-09)

Script: `src/facades.py`. It re-runs `massing.py`, rebuilds every other child collection of `SPIRIT_HOUSE`, adds box
UVs (1 unit = 1 m), runs the lidar check and saves. It is re-runnable. The `massing.py` it builds on is backed up as
`src/massing_prefacades.py.bak`.

**Massing changes made in this pass (`massing.py`):**
- The `M_Main_Roof` gable triangles now sit in the gable wall planes (v -583.83 / -570.40). The 0.30 m verges out to
  the lidar rakes (v -584.15 / -570.10) are shingle slabs with grey rake boards in `SPIRIT_HOUSE_ROOFS`.
- The closed `M_Porch` placeholder is replaced by an open frame (all `MAT_BrickBuff`):
  - `M_Porch_Plinth`: base -> loggia floor 19.55.
  - `M_Porch_Pier_0..4`: 0.64 m corner piers NW / NE up to the roof slab; the 0.68 m front centre pier up to 22.32;
    0.28 m rear pilasters against the gable wall.
  - `M_Porch_Deck`: 22.30..23.25, the loggia ceiling and upper porch floor.
- `SPIRIT_HOUSE_MASSING` is now 15 objects and 176 tris. It is still the shadow source.

**Evidence** (Street View Nov 2024, reference only, nothing saved):
- Pano `jPGSciI0afSEwZTorInTBQ`, about (633.9, -278.2), heading 155: the street front square-on.
- Pano `NKwcz4cLRgW089cAO1-cTQ`, (643.2, -273.8), heading 205: the E elevation.
- Pano `Q42sH6S3jngFxR6rpJdlMg`, (618.5, -290.0), heading 120: the porch from the WNW and the W wall.
- The Street View `60y` URL parameter is the *vertical* FOV (about 104 deg horizontal). Matching renders use
  `--lens 14 --size 1200x543` (`renders/sv1..3.png`). `renders/obl_*.png` and `renders/front_porch.png` are model
  checks.
- Levels are scaled from the front view (grade 16.9 -> porch roof 26.24 = 452 px), +-0.3 m:
  - loggia floor 19.55
  - arches spring 21.50, crown 22.26 (semicircles over 1.52 m openings)
  - upper porch floor 23.25
  - upper opening head 25.62

**Corrections to the massing notes from Street View and the lidar:**
- The **entry steps** are E of the porch, not on the W-centre line. Concrete steps with black pipe rails climb from
  the sidewalk (v -564.3, z 16.55) to a landing at 18.95 beside the porch (lidar 18.6-19.3 at u 415.8-417.8,
  v -572..-567). From the landing, two steps lead up through the porch's **E side arch**, which is the loggia
  entrance and has no rail.
- The **fire stair** is on the E wall toward the rear, not at the porch:
  - A steel landing at z 23.05 (lidar 23.0-24.4 at u 415.8-416.3, v -581..-577) with a door and a window.
  - A steep stair runs from the landing S down to the rear yard (v -584.7).
  - It is in `SPIRIT_HOUSE_FIRESTAIR_DETAIL` (non-colliding).
- The **chimney** is a brick stack from the eave up the E dormer face, between the dormer's two windows, with a light
  cap (Street View heading 205).

**Collections:**
- `FACADE_N/E/S/W` (skins, porch, entry): 0.12 m skins over the massing walls with recessed openings, glass at 0.015.
  `MAT_BrickBuff` runs to the eave (26.21). `MAT_SidingGrey` covers the gables and dormer faces. On the street gable
  the siding also covers the E dormer's flush front cheek.
- `F_Porch`:
  - the arch spandrels, 10 segments each: two front arches, the E side (entrance) arch and the W side arch
  - grey header beams over the open upper porch
  - concrete floors
  - the W-side basement door with a small hood and a pad
- `F_Entry`: the steps and the L-shaped landing.
- `ROOFS`: verge slabs, the E dormer front verge, the chimney stack.
- `TRIM_DETAIL` (non-colliding):
  - white double-hung frames, cast-stone sills and lintels, window A/C units
  - arch header rings, black porch rails and pipe rails
  - porch ceiling and two ceiling lights, grey porch-roof fascia
  - eave fascias and gutters, the 4 eave returns, the grey eave frieze (E/W)
  - downspouts, gable vents, the plinth's raised brick panel frame, the small FDC panel
- `SIGN_1` (in `FACADE_N`): text "Spirit House", the dark plaque on the plinth front (u 410.85..411.75,
  z 18.22..18.60).

**Openings** (sill / head):
- **N (street):**
  - E strip (u 414.96) and W strip (u 408.40): one window per floor, 1st floor 20.05 / 21.75, 2nd floor 23.65 / 25.30.
    The E strip has A/C on both floors, the W strip on the 1st floor only.
  - Loggia back wall: a door behind the E arch (u 412.85) and a window behind the W arch (u 410.65).
  - Upper porch back wall: a door at u 412.95 and a window at u 410.75.
  - Triple attic window, u 411.62, 27.05 / 27.95. Gable vent at 28.80-29.15.
- **E:**
  - bays at v -572.05 (0.95 m wide, A/C on both floors), -574.30 and -576.45 (0.75 m)
  - a glass-block basement window at v -574.30
  - a window at the landing (v -578.35)
  - the fire-escape door (v -580.40) with a 1st-floor window under it
  - dormer windows at v -574.45 and -571.30, 27.30 / 28.25
- **W:** the front half is blank (Street View). Windows at v -578.10 and -581.30 on both floors, and dormer windows
  at v -576.65 and -579.55, are ASSUMED.
- **S (rear):** paired windows at u 409.75 and 413.45, 1st floor 20.95 / 22.05, 2nd floor 23.65 / 25.30, plus an
  attic pair. The positions are ASSUMED (Google 3D shows the pairs).

**Materials:**
- From the massing: `MAT_BrickBuff`, `MAT_SidingGrey`, `MAT_RoofShingle`, `MAT_RoofMembraneRed`.
- Shared names and values: `MAT_GlassDark`, `MAT_WhiteMetal`, `MAT_CastStone`, `MAT_Concrete`, `MAT_MetalPanelDark`
  (grey trim), `MAT_RailSteel` (black steel), `MAT_DarkBronze` (doors), `MAT_SignPanel`.

**Stats:** `node scripts/hero.mjs stats spirit_house`: 6690 tris, 27 objects, 12 materials, SHADOW 176, COLLIDER 5102,
all ok.

**Lidar check (`node scripts/hero.mjs verify spirit_house`), no regression:**
- `iou_lidar_tolerant` 0.5751 (massing 0.5565)
- `cells_model_only_beyond_1m` 0
- `roof_residual_median_abs` 0.169, p95 0.425 (unchanged)
- `model_max_z` 30.06

Lidar-only cells (`src/audit.py`): 147 = 93 tree crowns + 31 flat crown tops + 19 low clutter + 4 Woodlawn. Raw-point
roof check: n 2022, median |r| 0.046 m, p95 0.209 m.

Verify still exits 2 on the IoU gate. As at massing, that is canopy, not geometry: the export needs `--accept-iou`.

**Open points for the review:**
- The rear and the W wall windows are assumed.
- The landing along the E wall (v -572.4..-570.4) rests on sparse lidar.
- The SIGN_1 wording is "Spirit House", read off the plaque at a distance; a second, smaller line was not legible and
  is left out.
- The small white FDC panel is plain: no legible text.
