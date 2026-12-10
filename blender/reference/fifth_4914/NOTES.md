# 4914 Fifth Avenue (`fifth_4914`, OSM way/544174658): massing notes for the facade pass

CMU-owned detached house, built 1920, two storeys plus attic, about 181 m2 (OSM `building=detached`,
`building:levels=2`, `roof:levels=1`). It stands on the **SE corner of Fifth Ave and Devonshire Rd**, at the N end of the
row of CMU houses on the E side of Devonshire (1011 Devonshire, way/544174667, is S of it). Rodef Shalom is across
Fifth to the N, and a flat-roofed brick block plus a tree line are E of it. I found no architect or drawings.

It is a **dark red-brown brick Tudor Revival** house with a steep (47-49 deg) dark slate roof. The pieces are:
- a side-gabled main block, ridge E-W, with a big exterior end chimney on the W gable (Devonshire side);
- a lower E section with a hipped E end and a small shed dormer on the hip;
- a through cross gable (ridge N-S) whose N gable projects 0.85 m toward Fifth Ave and whose S gable is almost flush;
- a smaller N wall gable W of the cross gable;
- a tall exterior chimney at the W edge of the S gable;
- a one-storey NW wing with a W-facing gable, and a low N porch roof.

The house is almost invisible from Fifth Ave: a 1 m stone wall and a tall arborvitae hedge (Street View Sep 2026)
hide it. The **S side is the garden / entry side**. A concrete walk runs from Devonshire Rd along the S face, and an
arched entry door is on the S face.

## Frame

Grid **G** is rotated +0.93 deg CCW from world: `u = x cos + y sin`, `v = -x sin + y cos`, so `x = u cos - v sin`,
`y = u sin + v cos`. +u is east (away from Devonshire Rd), +v is north (toward Fifth Ave). `src/massing.py` has
`G()`. The probes `src/grid.py` (height grids), `src/fit.py` (plane fits and edges) and `src/walls.py` (wall-return
histograms) are plain python on `src/_pts.npy`, written by `src/probe.py`. `src/audit.py` is Blender, read-only, and
writes `src/_audit.json`. All of them work in G.

Ground (DEM, NAVD88 - 272) is 7.6-8.0 on the W/N (Devonshire / Fifth corner) and 8.0-8.4 on the S and E. It falls
about 0.6 m toward the Fifth / Devonshire corner, and Fifth Ave itself is at 5.5-6.0. `Z_BASE` = 7.04 (lowest DEM
within 1.5 m, minus 0.3).

## Measured volumes (all in `FIFTH_4914_MASSING`; 23 objects, 296 tris)

All roof planes are least-squares fits to the lidar returns, with median |residual| 0.02-0.04 m.

| Object | Plan (G) | z | Notes |
|---|---|---|---|
| `M_Main_Walls` | u 159.70..170.60, v 230.00..238.00 | 7.04..13.02 | N wall from 16 wall returns at v 238.0-238.1 (eave overhang 0.45). S and W walls are hidden by shrubs; set with the same overhangs |
| `M_Main_Roof` (+ `_Rake0S/N`) | fascia v 229.55 / 238.45, W rake u 159.45 | fascia 13.22 (S) / 13.30 (N), ridge 18.42 at v 234.06 | S slope 49.1 deg, N slope 49.4 deg. The ridge returns themselves are at 18.08 (rounded ridge / cap). The E end at u 170.6 is a plain brick gable stub above the lower E roof, with no overhang |
| `M_East_Walls` | u 170.60..179.30, v 230.15..237.20 | 7.04..12.60 | N wall from 8 returns at v 237.2 (overhang 0.40) |
| `M_East_Roof` | fascia v 229.75 / 237.60, hip eave u 179.70 | eave 12.80, ridge 17.39 at v 233.66, hip from u 175.55 | slopes 49.3 / 49.5 deg, hip 47.9 deg. The ridge is offset 0.4 m S of the main ridge |
| `M_Dormer_E` | face u 178.25, v 233.05..234.30 | top 15.72 at the face, 0.30 m/m shed | small shed dormer on the E hip (15 returns 0.4-1.3 m above the hip plane; Google top-down shows a light face here) |
| `M_Cross_Walls` | u 167.90..174.45, v 229.65..238.85 | 7.04..12.65 | through cross-wing. N gable wall from 25 returns at v 238.80-238.95, so it projects 0.85 m past the main N wall. The S gable is almost flush (rake edge v 229.40 vs main S eave 229.55) |
| `M_Cross_Roof` (+ 4 rakes) | eaves u 167.55 / 174.79, rakes v 229.40 / 239.05 | eave 12.85, ridge 16.84 at u 171.24 | the S half fits ridge 16.92, the N half 16.76; one prism with the mean ridge (rake residuals +-0.2-0.4 m) |
| `M_NGable_Roof` (+ `_RakeW/E`) | W eave u 164.41, ridge u 167.42, runs into the cross-wing W slope at u 167.85; face v 238.0, rake v 238.40 | ridge 16.57 | N wall gable flush with the main N wall (ridge returns stop at v 238.46). Its roof is buried back to v 235.39 in the main N slope |
| `M_NWWing_Walls` | u 156.95..160.00, v 238.00..241.10 | 7.04..10.10 | one storey plus attic, projecting 2.75 m W of the main W wall and 3.1 m N |
| `M_NWWing_Roof` (+ rakes) | eaves v 237.90 / 241.30, W rake u 156.80 | eave 10.30, ridge 12.15 at v 239.60 | single (hard) returns, flat 12.0-12.2 along the ridge from u 157 to 159.5. W-facing gable, seen in Street View left of the big W chimney |
| `M_NPorch` | u 160.00..162.80, v 238.00..241.30 | 10.15..10.45 | low roof over the N entry, between the NW wing and the cross-wing. **Uncertain**: the returns are single but spread 9.8-10.8 (not planar), so this could be a hood plus shrubs |
| `M_Chimney_W` | u 158.95..160.10, v 232.85..235.15 | ground..19.25 | exterior end chimney centred on the W gable (21 returns, z 18.94-19.33). It stands 0.75 m proud of the wall |
| `M_Chimney_S` | u 168.15..169.05, v 229.50..230.60 | ground..19.16 | tall stack at the W edge of the S cross gable (12 returns, z 18.83-19.16). Its face is 0.15 m proud of the S gable wall |

**OSM vs measured.** The OSM outline (u ~156.7..179.3, v ~230.9..239.2) is close. The real house runs 0.7 m further S
(S eaves at v 229.55-229.75) and the NW wing runs to v 241.3, 2 m past the OSM N edge. The OSM W edge at u ~156.7 is the
NW wing's gable, and the main W wall is at u 159.7.

## Elevations (Google Street View Sep 2023 / Sep 2026 and Google Maps 3D: reference only)

Materials:
- **Walls:** dark red-brown, slightly mottled brick (`MAT_BrickRed`, darker than the Devonshire houses: 0.36/0.17/0.13)
  on every face, chimneys included. No stone or half-timbering is visible on the W or S faces. The N gables are behind
  the hedge and unverified; Tudor gables often carry half-timbering, so check the Google 3D N oblique if possible.
- **Roof:** dark grey slate (`MAT_Slate`, 0.24/0.25/0.27) on every plane. The ridges are capped.
- **Trim:** dark-painted wood fascias and rake boards (`MAT_TrimDark`). The window frames are dark green / black with
  small panes (leaded or muntined casements).

Floors, estimated from Street View (+-0.3 m): ground floor about z 8.3 (one or two steps above grade), 2nd floor about
z 11.2, attic about z 14. The main-block wall top is the soffit at 13.02 and the E section's is 12.60.

- **W gable (Devonshire Rd).** A tall, steep brick gable. The big **exterior chimney** is centred on the ridge (v 234.0).
  It has stepped, sloped weatherings (shoulders) at about the 2nd-floor sill and again at about the eave, so it is
  wider near the ground (estimate about 2.6 m at the base vs 2.3 m for the stack) and narrows to the plain stack above
  the rake. The top has a cap/pots and reaches 19.25. Windows:
  - one multi-pane casement on the 2nd floor N of the chimney (about v 236.2, sill about 11.6);
  - a smaller window on the 2nd floor S of the chimney;
  - a small pent (shed) roof on the S side of the gable at ground-floor head height (about z 10.3; a bay or hood);
  - the ground-floor windows are behind a large shrub.

  The left (N) end steps down to the NW wing's lower W gable. A board fence with a lattice top runs N from the NW
  corner to the hedge.
- **S face (garden; the walk from Devonshire runs along it).**
  - Main block: one casement on the 2nd floor near the W end (about u 161), and a large multi-pane ground-floor window
    (green frame) at about u 164-165.5.
  - An **arched (round-headed) entry door** with a light stone/stucco surround and a lantern sits just W of the S
    chimney, at about u 166.5-167.5.
  - The S chimney rises from the ground up the W edge of the S cross gable, above the ridge.
  - The S cross gable (u 167.9-174.5) has 2nd-floor and attic windows.
  - The E section has 2nd-floor windows under its 12.8 eave.
  - A weeping tree and a swing stand in the S garden. A large tree S of the house (u 162-172, v 225-231, crowns to
    z 19) overhangs the S eave.
- **N face (Fifth Ave, behind the hedge).** From W to E:
  - the NW wing (W gable, eave 10.3);
  - the low porch roof over a N door (u 160-162.8);
  - the N wall gable (ridge 16.57, flush with the wall);
  - the projecting cross gable (ridge 16.84, gable wall v 238.85).

  The two gables meet in a valley at u ~168.9. A low flat thing at u 163.7-164.7, v 239.0-240.4, z 9.0-9.1 (about
  1.3 m above grade) may be a cellar bulkhead or AC unit. It is not modelled.
- **E end.** A hipped roof over the lower E section with the small shed dormer. A dense shrub mass N of the E section
  (u 172-178, v 238.5-242, returns at z 9-12 that are not planar, median |r| 0.67 m) is vegetation and is not
  modelled. Trees line the E property line.

## Lidar check (`hero.mjs verify`, `src/audit.py`)

- `iou_lidar_tolerant` **0.5667**. This fails the 0.95 gate, so the export needs `--accept-iou`.
  `cells_model_only_beyond_1m` **0**, `cells_lidar_only_beyond_1m` 182.
- `src/audit.py` classifies the lidar-only cells against the raw points: **104 multi-return tree crowns, 68
  shrub / low-canopy cells (2.5-6 m) and 10 crown tops**. None is a roof surface. By zone:
  - 59 cells: the trees and shrubs S of the house (the big S-lawn tree, crowns to z 19);
  - 59 cells: the E property-line tree row;
  - 51 cells: the arborvitae hedge and trees toward Fifth Ave (34), plus the non-planar shrub mass N of the E
    section (17);
  - 13 cells: shrubs and a small tree W of the W gable (Devonshire lawn).
- `roof_residual_median_abs` **0.185** passes the 0.3 gate but misses the 0.15 target; p95 is 0.301 and the bias is
  -0.185. Only **9** cells pass the "flat-ish" filter on these 49 deg roofs, and all of them are on the main ridge. There
  the 1 m max-surface DSM records the ridge (18.2-18.3), while the ray hits the slope 0.2-0.3 m lower. This is the same
  DSM smear seen on 1019 Devonshire.
- **Raw-point roof check** (`src/audit.py`): every return over the model compared with the model's top at its own xy.
  2,020 returns, median |r| **0.045 m**, p95 0.34 m, bias +0.001. Per object, the median residual is within 0.05 m on
  every roof and 0.04 / 0.11 m on the chimneys. The p95 outliers sit on the NW wing and N porch edges (where wall and
  shrub returns mix) and on the cross gable's N rake (its real ridge is 0.16 m lower there).
- Suggested waiver text for export: "182 lidar-only cells, none a roof (src/audit.py): 104 multi-return tree crowns,
  68 shrub/low-canopy and 10 crown-top cells: the S-lawn trees (59), the E property-line tree row (59), the Fifth Ave
  arborvitae hedge and the shrub mass N of the E wing (51), the W lawn shrubs (13); raw-point roof check over 2,020
  returns: median |r| 0.045 m".

## Uncertainties for the facade pass

- The N face is unseen (hedge). The window layout there and possible half-timbering in the N gables are unverified.
- `M_NPorch` may be partly shrub; keep it low and simple (a flat hood on brackets or a small porch).
- The S and W walls are placed by eave overhang, not by wall returns (shrubs), so they are good to about +-0.15 m.
- The W chimney's shoulders are not in the massing (the stack box runs to the ground). Widen the lower part in the
  facade pass if Street View supports it.
- The cross gable's ridge is modelled level at 16.84; the measured ridge falls from 16.92 (S) to 16.76 (N).

## Sources

- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024) via `ref.json`.
- Google Street View, Devonshire Rd, Sep 2023 (W gable from the NW, S face from the SW) and Fifth Ave, Sep 2026 (hedge
  and wall); Google Maps 3D obliques (8 headings) and top-down: reference only.
- Construction year, storeys and area from the lane brief (CMU property data).

## Facades (src/facades.py, facade pass 2026-12-10)

`src/facades.py` re-runs `massing.py` (no verify / save) and then rebuilds every other child collection of `FIFTH_4914`:
`_FACADE_W/S/E/N`, `_ENTRY`, `_ROOFS`, `_TRIM_DETAIL` (all `cm_collide = 0`) and `_SIGN_DETAIL`. It then adds box UVs
(1 unit = 1 m), runs the lidar check and saves. Massing is unchanged (backup of the pre-pass .blend:
`src/_pre_facades.blend.bak`).

Every wall gets a brick skin 0.10 m proud of its massing face. The exception is the S cross gable at 0.12 m: the main
roof's S fascia at v 229.55 runs E to u 170.6, and a 0.10 skin would be coplanar with it and z-fight. Gable skins follow
the rake undersides (plane - 0.20). Openings are recessed back to the glass plane at 0.03 m. The massing stays the
shadow / collider source.

**2,349 triangles** in all, massing included. **7 materials**, all shared hero names and values: `MAT_BrickRed`,
`MAT_Slate`, `MAT_TrimDark` (from the massing), plus `MAT_Glass` (0.09/0.11/0.13, dark residential),
`MAT_WindowFrameGreen` (0.10/0.22/0.17), `MAT_CastStone` (door surround) and `MAT_Concrete` (steps, chimney caps and
pots, plaque base). The Street View frames read grey-green, a little lighter than the shared value; I kept the shared one.

**Street View (Sep 2023, reference only; nothing saved):**
- **Pano 40.4472394,-79.9438363** (G u 145.16, v 246.35; Fifth / Devonshire corner), heading 118, pitch 12, 35y: the W
  gable almost head-on.
  - Calibration: the stack measures 2.27 m (lidar 2.30) after a 1.5 m ray shift. The S rake foot gives an eye height
    of ~7.5 (DEM 5.48 + 2.0).
- **Pano 40.447044,-79.9438304** (G u 145.30, v 224.64; Devonshire, SW of the house), heading 45 / 62, pitch 10-12,
  75y / 35y: the S half of the W gable, and the S face at a grazing angle.
  - Calibration: the SW corner downpipe needs a +5.3 deg heading offset. With it, the W stack's S edge lands at v 232.86
    (lidar 232.85).
  - S-face positions far from that corner are good to about +-0.5 m. The 1 m door position conflicts with the S chimney
    there, so I kept the massing notes' door position (just W of the chimney).
- The N face is hidden by the hedge, and the Google 3D mesh shows only tree crowns there. The E end and the E section's
  S wall can't be seen from any street. All of these are marked ASSUMED below.
- A "4914" plaque stands in the W lawn: red-brown terracotta with light figures, plus a smaller second line that is not
  legible at Street View resolution.

**W gable (u 159.70; seen):**
- Two green-grey 2-leaf casements on the 2nd floor, one each side of the chimney, 1.0 m wide, sill 11.55 / head 12.95:
  - N one at v 235.40-236.42;
  - S one at v 231.59-232.59.
- Ground windows behind the shrubs (ASSUMED), v 236.0-237.1 and 230.65-231.75, z 8.85-10.25.
- **Chimney breast shoulders** (both views): 0.50 m each side of the stack (v 232.35 / 235.65), as proud as the stack.
  Each has a dark metal weathering sloping from 9.90 at the outer edge to 11.30 at the stack. These are the "pent roof"
  of the massing notes.
- A small metal louvre on the stack's N side face (u 159.15-159.55, z 12.0-12.5).
- A white flood light high on the SW corner (v 230.5, z 11.5), and a dark downpipe on the SW corner.
- Stack top (NW zoom): corbelled brick band 18.70-18.85, concrete cap 19.25-19.31, two pots to 19.55. The S stack has
  the same band and cap and one pot.

**S face (garden / entry side):**
- Main wall (v 230.00):
  - large 4-light window with a transom, u 161.8-164.6, z 8.85-10.25 (SW view u 161.6-164.8);
  - 2-leaf casement on the 2nd floor, u 163.75-164.75, z 11.85-12.80, just under the 13.02 soffit;
  - narrow 1-leaf casement over the door, u 166.65-167.35.
- **Arched entry door** u 166.55-167.50:
  - dark oak leaf with a raised panel, threshold 8.45, spring 9.95, crown 10.43;
  - light stone surround (0.16 m jambs, arch ring, spandrels) proud of the brick, with a stone sill;
  - concrete step down to grade 8.05;
  - black coach lantern W of the door at 10.05.
- S cross gable (v 229.65), ASSUMED: ground 3-light window (the S-lawn tree hides it) with a 2nd-floor casement and an
  attic light on its axis u 171.3. The S chimney (u 168.15-169.05) cuts its skin.
- E section S wall (v 230.15), ASSUMED: two bays at u 175.9 / 178.1, ground + 2nd floor (11.45-12.40 under the 12.60
  soffit). Downpipe at the SE corner.

**E end (u 179.30), ASSUMED:** two ground windows (v 231.75 / 235.6) and one 2nd-floor window under the hip
(v 233.7). The cross wing's E returns are plain brick.

**N face (Fifth Ave, behind the hedge), all ASSUMED:**
- Cross N gable (v 238.85): ground, 2nd-floor and attic windows on its axis u 171.25.
- Main N wall, from W to E:
  - a dark plank N door under the porch at u 161.4, threshold 8.30;
  - a small hall light at u 164.2;
  - a ground window at u 166.0;
  - a 2nd-floor casement in the N wall gable at u 166.05.
- E section N wall: one window per floor at u 177.0.
- N porch: concrete floor to 8.27, four concrete steps down to the 7.4 grade toward Fifth Ave, one dark timber post at
  the NE corner, and beams under the slab. The W side bears on the NW wing.
- NW wing: W gable with a ground window and a small attic light (NW view: a dark spot in the gable); one ground window
  each on the N and S walls; a brick skin under the porch roof on the E side.
- No half-timbering is modelled. It is unverified on the N gables and absent on the W and S faces.

**Roofs:** dark gutters on the main S eave, the main N eave W of the N wall gable, the E section's S / N / hip eaves and
the NW wing's eaves. Downpipe at the cross wing's NE corner.

**Sign:** `SIGN_1`, text `4914`, the lawn plaque (Street View: the house number in light figures on a red-brown
plaque). It is a 0.72 x 0.42 m slab facing W (Devonshire Rd) at u 156.4, v 235.9, base at grade +0.05, on a concrete
footing. The illegible second line is left out.

**Comparison renders** (`renders/facades/`; WORKBENCH, eye 1.6 m above grade unless noted):
- `sv_nw.png` and `sv_sw.png` at the two pano spots;
- `sv_n.png` from Fifth Ave;
- `s_garden.png` from the S lawn (eye 1.2 m);
- `n_porch.png` from the NW corner;
- `obl_se.png`, a SE oblique.

The W gable and S face match Street View in window count, rhythm and level, chimney shoulders, door, lantern and
downpipe. Fixed on the way: the S cross-gable fascia z-fight, and a 0.9 m bare porch block that now has steps. The
Fifth Ave stone wall, the hedge and the board fence with its lattice top at the NW corner are landscape and are not
in the hero.

**Lidar check after the pass** (`hero.mjs verify`, `hero/verify.json`):
- `iou_lidar_tolerant` 0.5714 (massing 0.5667), `cells_lidar_only_beyond_1m` 180 (was 182), all vegetation as in the
  audit above. It still fails the 0.95 gate, so the export needs `--accept-iou` with the waiver text above.
- `roof_residual_median_abs` 0.185, p95 0.301, bias -0.185: unchanged; the ridge smear in the 1 m DSM.
- `cells_model_only_beyond_1m` 0.
- `model_max_z` 19.55 (the W chimney pots).
- `hero.mjs stats`: ok. 2,349 tris; `SHADOW_FIFTH_4914` 286; `COLLIDER_FIFTH_4914` 1,614.
