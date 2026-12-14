# 1030 Devonshire Road (`devonshire_1030`, OSM way/544174653): massing notes

**Ownership: not CMU.** Use `"cmu": false` in the manifest so the maps draw it gold. The CMU parcel research of
2026-12-09 lists the CMU-owned Devonshire houses (1004, 1008, 1011, 1016, 1019, 1021, 1026, 1033) and 1030 is not on
it. The 1026 hero's notes also record 1030 as a private house. Owners' and residents' names are left out on purpose and
must never go in the repo. OSM tags: `building=detached`, `building:levels=2`, `roof:levels=1`, footprint 160.5 m².
No build year, architect or published photos were found. Style: an inter-war (1920s-30s) brick Tudor Revival house,
like the rest of the street.

The house is on the W side of Devonshire Rd and faces E toward the street. 1026 Devonshire (CMU, white siding upper
storey) is N of it across a lawn, and a parking lot is S of it. The driveway runs along the S side to a one-storey garage
against the S gable. A big plane tree in the front lawn covers the whole front slope (crowns to z 30), and trees cover
the back and the S side (to z 25). Google 3D shows only canopy, so the forms come from the lidar where it reaches the
roof, plus three Street View panos (Sep 2023).

## Frames and lines

- World: X east, Y north, Z = NAVD88 − 272 m. Ground: DEM 8.9–9.15 around the house (front lawn ~9.05). The back
  yard falls off to the W (8.7 at x 118). `z_base` = 8.15, which is 0.5 m under the lowest DEM.
- Grid G (all numbers below): rotated +1.0° about O = (127, 142), so u ≈ x and v ≈ y here:
  `u = (x−127)cos + (y−142)sin + 127`, `v = −(x−127)sin + (y−142)cos + 142`. +u = E (street front), +v = N.
  The OSM outline is drawn at 0.99°, and the main roof planes ascend at 0.4° / −178.1° in G.
- The OSM outline is roughly right: N wall, back wall and the SE notch all match. It leaves out the garage (S of v 134)
  and puts the N-section front 0.7 m too far E (132.9 against 132.15 from the lidar).

## Massing objects (`DEVONSHIRE_1030_MASSING`, src/massing.py, 19 objects, 288 tris)

| object | what | grid extents / heights |
|---|---|---|
| `M_Main_Walls_S` | main block S section, front wall recessed | u 125.05–130.65, v 134.40–142.05, top follows the roof underside (W 14.53, E 14.28) |
| `M_Main_Walls_N` | main block N section | u 125.05–132.15, v 142.05–149.60, top W 14.53, E 12.81 |
| `M_Main_Walls_NW` | N end W of the NE notch | u 125.05–130.30, v 149.58–150.25 |
| `M_Main_Roof_S` / `_N` / `_NW` | side gable, ridge N–S, 45° both sides, one E plane cut at two eave lines | ridge u 127.75 z 17.50; W eave u 124.85 z 14.65; E eave S section u 130.90 z 14.40, N section u 132.40 z 12.93; NW piece cut at u 130.30 (z 14.99) |
| `M_FrontGable_Walls` | front cross gable (front door) | u 130.50–132.35, v 140.00–144.10, top 14.18 |
| `M_FrontGable_Roof` | 45° gable, ridge along u | ridge v 142.05 z 16.55, eaves v 139.80 / 144.30 at z 14.30; from u 128.70 (ridge dies into the main E slope) to the face u 132.35 |
| `M_BackGable_Walls` | two-storey back (W) cross gable | u 122.80–125.10, v 141.75–146.55, top 14.38 |
| `M_BackGable_Roof` | 45° gable, ridge along u, N catslide | ridge v 144.15 z 17.10 (ridge meets the main W slope at u 127.34); S eave v 141.55 z 14.50; N slope runs down to v 147.60 z 13.55 on the wing ridge; from the W wall u 122.80 |
| `M_Wing_Walls`, `M_Wing_Roof` | one-storey W wing, gabled, ridge along u | walls u 120.80–125.10, v 145.80–149.55; ridge v 147.65 z 13.40; eaves v 145.60 / 149.75 z 11.55; W gable in the wall plane u 120.80 |
| `M_West_Bay` | flat-roofed one-storey bay in the corner of the back gable and the wing | u 121.40–122.85, v 142.90–145.85, top 11.75 |
| `M_Lean_Walls`, `M_Lean_Roof` | shallow lean-to on the back of the S section | walls u 123.05–125.10, v 134.45–141.77; roof 22° from z 11.90 at u 122.85 to 12.83 at the main W wall |
| `M_Chimney_S` | ridge chimney at the S end | u 127.00–128.85, v 134.60–135.60, top 18.25 (box from z 14.6) |
| `M_Chimney_Front` | big chimney on the front slope N of the front gable | u 130.00–131.30, v 146.20–146.85, top 18.25 (box from z 13.8) |
| `M_Garage_Walls` | one-storey garage against the S gable | u 123.60–129.20, v 131.40–134.45, top 12.55 |
| `M_Garage_Roof` | hip roof: E and W faces 45°, S hip 51°, short N–S ridge against the S gable | eaves u 123.35 / 129.45, v 131.20, z 12.55; ridge u 126.40 z 15.60 from v 133.70 to the gable |

All gable triangles sit in their gable-wall planes: main S v 134.40 and N v 150.25, back gable W u 122.80, wing W
u 120.80. The facade pass adds the rakes out to the measured verges: main v 134.20 / 150.45 (0.2 m), back gable
u 122.55, wing u 120.60. The NE notch has no verge: its roof ends flush at v 149.60. Every roof slab is 0.12 m thick at
the eaves, and the walls follow the slab underside, so no gap opens under any eave.

## Elevations for the facade pass

All values are measured from the head-on Street View pano (see Sources) after solving the camera against the massing
(5 features, rms 10 px). They're good to about ±0.3 m in v and ±0.3 m in z.

Floor levels: front grade ≈ 9.0, front door threshold ≈ 9.2 (one stone step). The first floor is ≈ 9.4 and the
second floor ≈ 12.4. Ground-floor windows have sills at ≈ 10.0 and heads at ≈ 11.3. Upper windows have sills at
≈ 13.0 and heads at ≈ 14.3, tight under the S-section eave.

**E front** (S→N):
- **Garage** (front wall u 129.2, v 131.4–134.45): one paneled garage door, dark brown, ≈ 2.6 m wide × 2.2 m,
  roughly centred. A coach lantern sits on the brick N of the door. The roof is the brown-grey hip, and the S hip
  face shows to the street.
- **S section** (front u 130.65, v 134.4–140.0, recessed 1.7 m behind the gable face): red-brown brick. One upper
  window at v ≈ 137.4–138.5 (z 13.0–14.3, multi-light casement/sash) and one ground window under it at
  v ≈ 136.9–138.2 (z 9.8–11.2). The S-end ridge chimney rises behind the SE corner. A red-leaved Japanese maple
  stands in front of the S section (returns z 11.3–11.8 at u 132.8, not part of the model).
- **Front cross gable** (face u 132.35, v 140.0–144.1): brick up to the peak (z 16.55–16.7). Front door
  v ≈ 142.0–143.1, z 9.2–11.4: a natural-wood paneled door in a light stone surround with a stone step. Over it is a
  **scalloped copper (verdigris) hood**, v ≈ 141.6–143.7, z ≈ 11.8–12.4, projecting ≈ 0.5 m (lidar returns z 11.3–11.8
  at u 132.7–132.85). A small coach lantern hangs on the brick S of the door (v ≈ 141.4, z ≈ 11.0). A narrow
  vertical window sits N of the door at v ≈ 143.5–144.0, z 10.0–11.2 (Street View shows it dark, like a leaded
  sidelight). One upper window is centred over the door at v ≈ 141.9–143.0, z 12.9–14.4, and rises into the gable.
  Downspouts run down both front corners of the gable.
- **N section** (front u 132.15, v 144.1–149.6): brick under the long front slope, which comes down to the low eave
  at z 12.93. One window at v ≈ 145.3–146.3, z 11.7–12.9, set high (a stair or landing window). A small basement
  window sits near grade under it. The **front chimney** (u 130.0–131.3, v 146.2–146.85) rises from the slope behind
  it, with a cricket on its downhill side.

**N (v 150.25, and v 149.6 E of u 130.3)**: brick gable end. From the NE pano there are two windows, one above the
other, near the front corner, and a small window high in the gable under the ridge. Wall-face returns put the gable
face at v 150.2 for u 125.2–129.9 and at v 149.7 for u 130.5–132.3 (the NE notch), so the lower front part steps back
0.6 m. At the back (W) end of the N side, an **arched opening** (dark, round-headed, ~1 m wide) shows in the NE pano at
ground level next to a wood fence, either in the wing's N wall or in a garden wall. The facade pass should check
this again.

**S (v 134.4)**: brick gable end above the garage roof, with the S chimney at the ridge. Never seen straight on.

**W (back)**: never seen (trees, fence, the WQED lot below). Everything there is ASSUMED: brick, the back gable with
one window a floor, the lean-to with a back door, the bay with windows on W and S, and the wing with windows on N and W.

Roofs: brown-grey asphalt shingle, or maybe slate (Street View reads a flat dark brown-grey with fine coursing). Use
`MAT_RoofShingle`. Gutters and fascia run on every eave. The trim reads dark, not white: dark brown fascia and
window frames. Materials: `MAT_Brick` (red-brown brick, rgb ≈ 0.42/0.17/0.13, the shared hero value) and
`MAT_RoofShingle`. The facade pass will add trim (dark), glass, `MAT_Copper` (or a shared verdigris material) for the
hood, light stone for the door surround, and a wood door.

## Lidar evidence (USGS 3DEP 2024, src/)

- `fit.py`: main W plane 285 inliers (mad 0.034, 44.9°). Main E plane, N part: 80 inliers, 45.1°. Main E plane, S part:
  87 inliers, 45.2°. Back gable S slope 30 inliers, N slope 84 inliers (45.1°). Wing N slope 75 inliers (44.6°), S slope 22.
  Lean-to 88 inliers (22.4°, mad 0.022). Garage E face 38 inliers (44.3°).
- Front cross gable: about 12 raw returns lie 0.3–2.8 m above the main E plane at u 129.6–132.2, v 141.0–144.3, with a
  level ridge z 16.4–16.6 at v 142.0–142.1 and 45° slopes to both sides.
- Chimney tops: flat clusters at z 18.18–18.30. Their side-face returns fix the N faces (S stack v 135.6, front stack
  v 146.85) and the front stack's E face (u 131.3).
- S-section eave: the lowest E-plane return is at u 130.80, z 14.61. The grid cells at u 131–133, v 134.5–137 have no
  returns at all (lawn), and low returns z 11.5–11.8 under the canopy at (131–131.5, 137–137.5) rule out a roof
  there. That is the recessed front (the OSM notch, which OSM drew at u 130.4 for y < 137.5).
- N-section front: E-plane returns on the plane down to u 132.31, z 13.02 (v 147.2).
- Garage: E face returns u 127.36–129.43, v 131.89–133.92. Returns z 14.96–15.59 at u 126.3–126.8, v 133.7–134.4 are
  the top of its roof by the gable. There are no roof returns S of v 131.1, and car roofs (z 10.6–10.8) sit E of it.
- `ptcheck.py` is a model-vs-raw-return check on 1197 returns inside the plan. Median |r| is 0.061 m, p90 0.21,
  p95 0.96, and 93 % fall within 0.3 m. Per part: main S 0.054, main N 0.059, back gable 0.056, wing 0.112,
  lean-to 0.023, garage 0.099, front gable 0.093, bay 0.095, chimneys 0.02–0.03. The `M_Main_Roof_NW` part (83 returns)
  scores 0.99 only because its returns are N-gable wall-face returns (z 10.5–15.9 at v 150.03–150.24), not roof.
  Another 1066 returns sit > 1.5 m above the model; all of them are tree crowns. `python ptcheck.py -- --big` (in
  Blender) lists every return > 0.6 m below the model.

## Verify (`hero.mjs verify`, IoU waiver; the roof-residual gate still fails)

cells_compared 2, roof_residual_median_abs 15.89 (both numbers are meaningless, see below),
cells_model_only_beyond_1m 0, iou_lidar_tolerant 0.449, iou_osm 0.77. The IoU waiver (`--accept-iou`) is stored in
verify.json `iou_waiver`. `src/audit.py` sorts the 286 lidar-only cells:
- 248 are tree crowns (multi-return, spread > 1.5 m, or p90 above the chimney tops).
- 16 are 1026 Devonshire (way/544174668).
- 22 are other:
  - 6 W crown-edge cells: single-layer returns z 15.5–18.4 at x 118–120, y 142–144, 3–4 m W of the back gable. They
    are under the W tree, with no wall in OSM and nothing at that height in Street View.
  - 11 DSM-smear cells with no returns: canopy over the 1026 driveway (y 154–155) and over the drive E of the garage.
  - 2 cells of 1026's SW eave (z 14.5–15.0 at y 155).
  - 2 cells of a low object S of the garage: z 11.1–12.8 at x 130, y 129–130, rising to the S with mad 0.07. It's a
    vehicle or a shed in the driveway and isn't modelled.
  - 1 car roof.

The building-only tolerant IoU is 0.91 with all 22 "other" cells kept. Leave out the explained ones and the only
unexplained building-like cells are the 2 at the object S of the garage. The model has 0 model-only cells.

**The roof-residual gate cannot pass here as the kit stands.** Only 2 DSM cells qualify for the residual. One,
(125, 144) on the back gable, gives −0.01 m. The other, (131, 147), is plane-tree canopy at z 30.1 over the front
chimney. `pct()` takes the upper value of the two, so the median comes out at 11.9–15.9. That number says nothing
about the roof. The point-level check above (median 0.061 m) is the real roof evidence. `--accept-iou` waives only the
IoU gate, and `craig_west_annex` hit the same canopy problem. The orchestrator has to decide whether the kit gets a
roof-residual waiver, or whether the export pass runs `hero.mjs export` / `pack` / `manifest` after documenting this.
Moving geometry to game the gate is not an option. `hero.mjs stats` passes: 288 tris, shadow proxy 280 tris,
collider 280.

## Uncertainties

- **Garage W half** (u 123.35–126.4): under a tree. Its W eave is mirrored about the measured ridge line (ASSUMED),
  and so is the hip shape at the top (only the E face and points near the gable are measured). Street View confirms
  the hipped S end and the door to the street.
- **The S-section recess** (1.7 m behind the gable face) comes from the lidar and the OSM notch. In Street View the
  gable's S return face reads a little narrower than 1.7 m from the SE. The camera solve fits it within 16 px.
- **NE notch**: seen only as wall-face returns, so the reason for it is unknown. A Tudor catslide over a narrower
  lower front, or a projecting gable-end chimney breast W of it, would both fit.
- **Back gable N catslide** and its meeting with the wing ridge: measured, but the gable's N wall position (v 146.55)
  is assumed symmetric to the S wall.
- **West bay**: its flat top (z 11.75) is measured from only about 15 returns, and its walls are never seen.
- **Lean-to**: plane measured; its W wall position (u 123.05) comes from OSM (123.3) and the eave (122.85).
- **Front chimney base**: modelled as a stack from inside the roof (z 13.8). Street View shows it rising from the
  slope a little above the front eave, with a cricket.
- Window positions on the E front are ±0.3 m. The N and back elevations are mostly unseen.
- Not modelled: the copper door hood, the rakes and gutters, the object S of the garage, the trees.

## Sources

- USGS 3DEP PA_17County_D24 lidar (Apr–May 2024, QL1), via ref.json.
- Google Street View, Sep 2023. Used as reference only: nothing was saved or traced.
  - pano 40.4462308,-79.9437605 (world 147.57, 136.67), heading 270, pitch 5: front head-on, which also shows the
    garage. Camera solve against the massing: f = 360 px at a 1536×695 screenshot, heading offset −3.8°.
  - the same pano at heading 305: SE oblique, with the garage hip, the S section and the gable S return.
  - pano 40.4464105,-79.9438038 (143.90, 156.63), heading 235: NE oblique, with the N gable, the front chimney, the
    long N-section front slope and the arched opening at the back.
- Google Maps 3D / top-down: canopy only, nothing usable.
- Ownership: the CMU Devonshire parcel list of 2026-12-09 (see `blender/reference/devonshire_1020/NOTES.md`), which
  does not include 1030.

## Renders (`renders/massing_*.png`, Workbench, REF hidden)

- `massing_front`: from the head-on pano spot, matching the Street View composition (garage, S chimney, recessed S
  section, front gable, front chimney, long N slope).
- `massing_ne`: from the NE pano spot.
- `massing_sw`: back oblique (back gable, wing, bay, lean-to, garage W hip).

## Facades (src/facades.py, 2026-12-13)

`src/facades.py` re-runs `massing.py` (no verify, no save), rebuilds every other child collection of `DEVONSHIRE_1030`
(`_FACADE_E/N/S/W`, `_ENTRY`, `_ROOFS`, `_TRIM_DETAIL`), adds box UVs (1 unit = 1 m), runs the lidar check and saves.
Each wall gets a brick skin 0.12 m proud of its massing face, and the openings are recessed back to the glass plane
(0.03 m). The massing is still the shadow and collider source, and nothing in it moved. The pre-pass .blend is backed
up as `src/_pre_facades.blend.bak`.

**Re-survey (Street View, Sep 2023, same 3 views as the massing pass; reference only).** It confirmed the elevation
list above and added:
- Windows are dark steel casements: pairs of leaves, 4 lights a leaf (3 on the N-section landing window), with brick
  rowlock sills. Trim is dark brown everywhere (fascias, gutters, downspouts with leader heads). No shutters.
- A **narrow 2nd-floor window in the front gable's S return face** (u ≈ 131.5, z 13.0–14.0).
- The sidelight N of the front door is **leaded with diamond panes**. The door is natural oak with raised panels, a
  small 4-light window high up and a knocker, in a light stone surround (jambs + lintel). A black lantern hangs S of
  the surround at door-head height.
- The hood is a **bell-cast copper (verdigris) canopy**: peaked in the middle, concave flanks flaring at the sides,
  with a scalloped valance.
- The garage door is a dark-brown sectional door (4 sections) with a row of lights in the top one. A **green coach
  lantern** sits over the door, not beside it.
- N gable (NE pano): the two stacked casements and the narrow attic light sit under the ridge (u ≈ 127.85). The
  round-headed opening is just W of them, at u ≈ 126.45, about 0.9 m wide. It is modelled as an arched doorway in the
  N gable (a dark plank door, a brick rowlock arch). Whether it is a door, a gate or a recess is not certain.
- NE notch: from the NE pano it reads as a brick end wall that rises flush to the long front slope, so the roof ends on
  it without a verge. It is modelled that way, with a dark metal flashing on top. The NW roof piece's cut edge at
  u 130.30 gets a fascia.
- Chimneys: plain stacks with a corbelled course and a thin stone cap. No pots are visible.

**Materials (7):** `MAT_Brick`, `MAT_RoofShingle` (massing), `MAT_TrimDark` (0.12/0.10/0.09, the 1011 / 1094 value:
casements, fascias, gutters, downspouts, garage door, lanterns, flashing), `MAT_Glass` (shared dark residential glass),
`MAT_CastStone` (door surround, step, thresholds, chimney caps), `MAT_DoorOak` (front door), `MAT_CopperPatina` (hood,
garage lantern cap). There are no signs, because no house number is legible in Street View.

**Rakes and eaves:** rakes 0.15 m thick out to the measured verges (main v 134.20 / 150.45, front gable to u 132.55,
back gable u 122.55, wing u 120.60) with dark rake boards. Fascia and K-gutter run on every eave: main W (both
sides of the back gable), S-section front, N-section low eave, both front-gable side eaves, back-gable S eave, wing N
and S, lean-to, and the garage on three sides. The bay gets a dark metal coping over its flat roof.

### Entrances

| entrance | faces | where (grid G) | sill / threshold | built |
|---|---|---|---|---|
| Front door (main) | E, onto the front walk to Devonshire Rd | front gable face u 132.35, door v 142.00–143.00 | threshold 9.20; grade 9.04 | oak door, stone surround, copper hood (v 141.62–143.68, z 11.86–12.44, 0.5 m out), lantern, leaded sidelight, one stone step (u 132.47–133.09, v 141.72–143.28, top 9.18, rise 0.14 from grade) |
| Garage door | E, onto the driveway | garage face u 129.20, v 131.65–134.15 | at grade 9.09 (+0.02) | sectional door, 2.18 m high, coach lantern over it |
| Arched N door | N, onto the side yard by the 1026 driveway / fence | N gable v 150.25, u 126.0–126.9 | grade 8.95 (+0.05) | round-headed doorway, dark plank door, threshold. PARTLY ASSUMED (seen only as a dark arch) |
| Back door | W, back garden | lean-to W wall u 123.05, v 140.10–141.00 | grade + 0.15 | ASSUMED: dark half-glazed door, stone step |
| Garage side door | W, back garden | garage W wall u 123.60, v 132.68–133.53 | grade + 0.08 | ASSUMED |

All collider risers are ≤ 0.15 m. The door recesses are walkable up to the closed door.

### Landscape hand-off

- Front walk: from the front step (u 133.1, v 142.5) a concrete walk runs S to the driveway (about v 140 → the drive at
  u ~133, v 135) and N along the front to the 1026 side walk. Street View shows a curved walk from the step to the
  public sidewalk past the plane tree.
- Driveway: concrete, along the S side from Devonshire Rd to the garage door (u 129.2–~140, v 131.4–134.5), widening
  in front of the garage. Two cars are parked there in Sep 2023.
- Planting: a low clipped hedge (boxwood) in front of the S section (u 131–132.5, v 134.5–140), shrubs both sides of
  the step, a red-leaf Japanese maple in front of the S section (u ≈ 132.8, v ≈ 137.5), and the big plane tree in the
  front lawn.
- N side: a wood privacy fence and gate at the back of the N side yard (u ≈ 120–124, v ≈ 150–153) and a low black iron
  fence by the arched door. Bins stand there in Street View.
- The low object S of the garage (x 130, y 129–130, z 11.1–12.8) is a vehicle or shed in the driveway and is not part
  of the house.

### Checks

- Renders (Workbench, REF hidden): `renders/facades_front.png` (head-on pano spot, eye 1.6 m over grade),
  `facades_ne.png` (NE pano spot), `facades_door.png` (front door close-up), `facades_sw.png` and `facades_nw.png`
  (back obliques, all ASSUMED). The front and NE renders match the Street View layout: window positions, door, hood,
  sidelight, lanterns, downspouts, garage door, both chimneys and the NE notch.
- `hero.mjs stats`: ok. 3318 tris, 62 objects, 7 materials. SHADOW 280 tris, COLLIDER 1533 tris.
- `hero.mjs verify` (IoU waiver updated with the new counts): the same roof-residual gate failure as the massing pass
  (2 cells: back gable −0.01 m, plane-tree canopy at z 30.1, so median 15.89). iou_lidar_tolerant 0.457 (was 0.449),
  cells_lidar_only 282 (was 286), model_only 0, model_max_z 18.32 (the chimney caps).
- `src/audit.py`: 244 tree, 16 neighbour (1026), 22 other (the same 22 as before). Building-only tolerant IoU 0.915.
- `src/ptcheck.py`: the massing roof parts are unchanged (0.02–0.11 m each). Over all objects: 1252 returns, median
  0.069 m, 90 % within 0.3 m. The overall p95 rose to 2.0 m because the new rakes, gutters and chimney corbels now
  catch wall-face and verge returns just below their overhangs (`F_Roof_detail` 34 returns, `F_Roofs` 92). Those
  are not roof misfits.

### ASSUMED in this pass (never seen)

Every back (W) opening: the main W upper windows (v 136.6, 139.6, 149.0), the back gable upper window, the bay's
triple W window and S window, the wing's N and W windows, and the lean-to's back door and two windows. Also the garage
S window and W side door, the bare S gable, the window head soldier courses (too faint to confirm), and the N-section
basement light's size.
