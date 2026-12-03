# Fifth and Clyde Residence Hall (`fifth_clyde`, OSM way/1007453778): massing notes

4735 Fifth Avenue, at the corner of Clyde Street. Opened August 2021. Six storeys, about 264 beds.
Design architect LTL Architects (Lewis.Tsurumaki.Lewis, NY), associate architect / architect of record Perfido
Weiskopf Wagstaff + Goettel (Pittsburgh), builder Rycon. Designed for LEED Gold. Enclosure: brick, metal panel
and cement panel (CMU construction update). LTL describes corbelled brick window surrounds whose geometry is
tuned for solar shading or privacy. The adjoining Fifth Avenue Neighborhood Commons opened in September 2021.
2023 AIA Pittsburgh building excellence award (with Ansys Hall).

Sources for the manifest `sources`:
- https://www.cmu.edu/cdfd/buildings/fifth-clyde/index.html (CMU CDFD project page: architects)
- https://www.cmu.edu/housing/our-communities/residences/fifth-clyde.html (CMU Housing)
- https://ltlarchitects.com/carnegie-mellon-university (LTL project page: corbelled brick surrounds)
- https://aiapgh.org/design-pittsburgh-entries/fifth-clyde-residence-hall-and-neighborhood-commons/
- https://www.cmu.edu/news/stories/archives/2023/march/ansys-hall-and-fifth-clyde-residence-hall-earn-building-excellence-awards

Lidar: USGS 3DEP 2024 (ref.json, 34,648 points). Google Maps 3D obliques (from S, SW, W, NW and N, plus top-down)
were used as reference only.

## Frame

Grid G is rotated +5.55 deg from world: `u = x cos + y sin`, `v = -x sin + y cos` (`x = u cos - v sin`,
`y = u sin + v cos`). u runs east along Fifth Ave, v runs north. Every OSM edge is axis-aligned in G.
`src/massing.py` has the `G(u, v)` helper. All the coordinates below are grid G unless they are marked world.

- **S face (v 261.80)**: Fifth Avenue. The S bar has the green roof.
- **E face (u 21.40)**: Clyde Street, with a row of columnar street trees 1-4 m off the wall.
- **N face (v 314.70)**: toward Clyde House / Shady Oak Court and the parking lot.
- **W side**: the C opens west onto a paved courtyard plaza with planting islands and small trees. A separate
  4-storey CMU building stands west of the plaza (not part of this hero).

## Massing (collection FIFTH_CLYDE_MASSING, 316 tris)

| Object | Shape (grid G) | z | Notes |
|---|---|---|---|
| `M_SouthBar` | u -19.23..21.40, v 261.80..276.30 | base 1.31, roof 24.62 | Membrane strips at the W end (u < -14.5) and E end (u > 17) |
| `M_GreenRoof` | u -14.5..17.0, v 262.4..275.6 | 24.57..24.86 | Sedum tray, measured 24.86 (sedum in the imagery) |
| `M_EastWing` | L: u 3.35..21.40, v 276.30..300.22, minus the notch u 3.35..6.97 for v > 290.20 | roof 24.71 | Recessed courtyard corner: no lidar returns at u 3.5-6.5, v 290.2-300 |
| `M_NorthBar` | u (-14.22 / -16.32 / -17.80 stepped)..21.40, v 300.22..314.70 | roof 24.75 | W end steps: u -14.22 for v 300.22-305.90, -16.32 for 305.90-307.60, -17.80 for 307.60-314.70 |
| `M_Parapet` | ring around the whole C outline, 0.45 m wide | 24.52..25.10 | Lidar parapet p50 25.06-25.12 on all sides |
| `M_LowWing` | (-19.23,276.0) (3.65,276.0) (3.65,278.3) (-0.85,278.3) (-3.60,283.0) (-14.60,283.0) (-19.23,278.3) | base 2.85, roof 8.35 | One-storey wing in the courtyard against the S bar. Chamfered NW corner, slanted NE edge (OSM agrees) |
| `M_Penthouse` | u 9.08..17.70, v 278.74..303.77 | 24.61..28.37 | Mechanical penthouse on the E wing along Clyde St. Flat top, edge 28.45-28.5 |
| `M_ScreenS/W/N/E` | S v 303.28..303.77 (u -1.48..9.13); W u -1.48..-0.95; N v 310.91..311.46; E u 16.80..17.33 | top 28.28 | Open-top rooftop equipment screen on the N bar (louvred/metal panel). The interior shows the roof |
| `M_AHU` | u 4.50..15.26, v 307.18..309.60 | top 27.90 | Large air handler inside the screen (dark louvred top in the imagery) |
| `M_RoofUnitE` | u 17.80..18.90, v 284.66..287.48 | top 26.20 | Unit on the E wing, E of the penthouse |
| `M_StackS` | u 1.88..2.93, v 270.34..271.90 | top 27.30 | Stack/vent on the green roof (z max 27.36) |
| `M_VentS` | u 6.93..7.85, v 269.52..270.91 | top 26.60 | Vent on the green roof |

Base z is the DEM minimum under the outline minus 1 m. Grade is 2.45 at the NE (Clyde St, lowest), 3.1-3.8 along
Fifth Ave, about 3.5 at the NW, and 3.76 in the courtyard. Grade falls about 1.3 m from SW to NE.

## Lidar check (`hero.mjs verify`, hero/verify.json)

- roof_residual_median_abs **0.03**, p95 **0.14**, bias -0.02, cells_model_only_beyond_1m **0**.
- iou_lidar_tolerant **0.898**. This misses the 0.95 gate and the 0.97 target. All 209 lidar-only cells are
  vegetation. `src/iou_cells.py` dumps the cells and `src/treecheck.py` classifies them from the raw points:
  - E side (124 cells): the Clyde St columnar trees, 3.7-7.9 m above grade. 96 of them have a z spread ≥ 0.3 m
    and 22 are sparse.
  - Courtyard / W (71 cells): plaza trees and planting, 2.7-4.8 m.
  - S / Fifth Ave (9 cells) and N (5 cells): trees.
  - The 20 "flat" cells are isolated crown-top samples with 3-10 points each, 2.6-6.7 m above grade. None of
    them sits at a roof level and none lines up into an edge.

  Without those tree cells the tolerant IoU is 1.0. The export pass should pass
  `--accept-iou "Clyde St columnar street trees and courtyard plaza trees within 6 m of the walls (209 cells, all rough crowns 2.7-8 m above grade; no structural miss)"`.
- Worst roof cells are DSM smear at the screen walls and AHU edges (world (-14,308), (-22,309)) and the small
  green-roof stack.

## For the facade pass

Wall material and articulation, from the imagery (verify against Street View):
- **N face**: pale grey / off-white brick with punched windows. About 10-11 window columns over 39 m and 6 rows.
  A larger glazed group near the E end at about floor 3 (lounge). The W end has a narrow vertical glazed strip at
  the steps. Wall-face returns on the N face peak at v 314.2-314.4 for z 4.5-22, 0.3-0.4 m inside the roof edge
  (314.70). This is the corbelled surround / recess depth: windows sit in the brick plane, and the brick
  corbels project to about the roof edge.
- **S face (Fifth Ave)**: same pale brick. Rust / orange-red vertical panels (coloured jambs or corbelled
  surrounds, possibly metal) run in vertical stacks at the E end near Clyde St.
- **E face (Clyde St)**: pale brick with punched windows. The penthouse above is set back 3.7 m from the E wall
  (u 17.70 vs 21.40).
- **Courtyard faces**: grey, darker in the imagery (metal or cement panel?), with punched windows in a regular
  grid. Uncertain.
- **Floors**: roof 24.6-24.86 over grade 2.5-3.8 gives about 21-22 m for 6 storeys. Expect a taller ground
  floor (about 4.5 m) and 5 upper floors at about 3.2 m. Check the sill lines in Street View.
- **Entrances**: not confirmed. The main entry likely faces the courtyard / Fifth Ave corner. The one-storey
  `M_LowWing` (roof 8.35, about 4.6 m over the courtyard) is probably a lounge or entry pavilion. Check Street
  View from Fifth Ave and from the plaza.
- **Roof**: white membrane everywhere except the S-bar sedum tray. Parapet coping is metal. The screen walls are
  open-top louvred metal panel, 3.5 m high. The penthouse has metal panel walls.
- **Signage**: unknown. Check for "Fifth and Clyde" lettering at the entrance.

## Uncertainties

- The OSM outline's south-facing edges (S face, N-bar S face, the W-end steps) sit 1.6 m north of the lidar
  roof edges. N- and E-facing edges agree to within 0.2 m. The massing follows the lidar.
- The low wing's NW chamfer is noisy in the points (W edge -17.4..-15.6 between v 279-282). It is modelled as
  one straight chamfer.
- Small rooftop items under 1.2 m (a unit at u 15.8-16.1 v 270.6-271.0, the bits inside the screen at u 15.5-17
  v 306-307.7 and u -1..1 v 309.5-310) are not modelled.

## Integration (orchestrator, not this lane)

After integration, run `uv run --project pipeline python pipeline/tree_hero_clash.py --hero fifth_clyde --fix`,
then `uv run python build_landscape.py` in pipeline/. Re-check, and commit the tree fix. Expect clashes with the
Clyde St columnar trees along the E face and the courtyard plaza trees (see the lidar check above).

## Scripts (blender/reference/fifth_clyde/src)

- `massing.py`: rebuilds FIFTH_CLYDE_MASSING, runs the lidar check and saves the .blend.
- `zgrid.py`: world 1 m max-z grid, and writes `_pts.npy`.
- `fit.py`: rotated grids (`grid`, `low`, `fine`) and roof-edge fits (`edge`).
- `walls.py`: wall-face return histograms.
- `section.py`: vertical sections.
- `iou_cells.py`: coverage map, and writes `_lidar_only.json`.
- `treecheck.py`: classifies the lidar-only cells.

## Facades (facade pass, `src/facades.py`)

`src/facades.py` re-execs `massing.py` (no verify / save), rebuilds every child collection of FIFTH_CLYDE except the
massing, adds box UVs, runs the lidar check and saves. 16,366 triangles, 86 objects, 7 materials:
`MAT_BrickLightGrey`, `MAT_MetalPanel`, `MAT_Glass`, `MAT_MullionSilver`, `MAT_FinRust` (new: the rust-red fins and
reveals), `MAT_RoofMembrane`, `MAT_GreenRoof`. Collections: `FIFTH_CLYDE_FACADE_S/E/N/W/COURT`, `FIFTH_CLYDE_TRIM_DETAIL`
(frames, mullions, surrounds, panel joints; `cm_collide = 0`), `FIFTH_CLYDE_ROOFS` (screen louvres, AHU grille,
penthouse louvres; `cm_collide = 0`), `FIFTH_CLYDE_SIGNS` (`SIGN_1`).

### Evidence (viewed only, nothing saved)

- **Street View** (one render-lock Chrome session): Fifth Ave, Sep 2026: pano 40.4471705,-79.9458051 (grid u -2.45,
  v 242.4, 19.4 m off the S face), heading 354.45 = square-on to the S face, plus 325 / 340 / 15 along it; pano
  40.447147,-79.9461444 (W of the building), headings 40 / 60 / 84 (SW corner, W face, lobby fascia). Clyde St, Sep 2022:
  Fifth & Clyde corner (heading 320), 799 Clyde (v 268; headings 240 / 300), 717 Clyde (v 290; headings 264 / 300),
  663 Clyde (N end; heading 174). No coverage inside the courtyard or of the N face square-on (parking lot).
- **Google 3D tilted URLs** landed hundreds of metres off target again (and Ctrl-drag panned instead of tilting);
  the top-down view only confirmed the roof.
- **Measuring:** the viewer's fov is vertical (f = 347.5 px on the 695 px tall view). On the square-on S pano the cap
  ends (lidar u -19.23 / 21.40) give 16.7 px/m at the cap plane and put the camera at u -2.15 (the pano says -2.45);
  rows came from a pinhole solve with the parapet top at 25.10 (eye ~5.6). Expect 0.3-0.5 m on window columns and
  1-1.5 m on the set-back wall lines (two views disagree by that much at the W end).

### Massing revision (the roof cap)

Street View shows the lidar roof outline is a light metal-panel **roof cap** (fascia ~1.5 m, 23.60 -> 25.10 with the
parapet) that **overhangs set-back walls**. `massing.py` now builds `M_Base` (ground storey, z_ground -> 8.40),
`M_Upper` (8.40 -> 23.60) and the cap prisms `M_CapSouth/East/North` (23.60 -> roof, soffit underneath) over the
unchanged lidar outline; `M_LowWing`, `M_SouthBar`, `M_EastWing`, `M_NorthBar` are gone. Walls are SKIN (0.20) inside
the brick planes below:

| Wall (brick plane) | Grid G | Cap overhang | Evidence |
|---|---|---|---|
| S face | v 262.20 | 0.4 | fascia proud of the brick in the S views |
| E face (E wing) | u 21.00, v 276.3-314.3 | 0.4 | lidar wall returns u 21.0-21.4 |
| N face | v 314.30 | 0.4 | lidar wall returns v 314.2-314.4 |
| S bar E end | u 18.60, v 262.2-276.3 | 2.8 | Clyde views: deep soffit over the SE corner, joint slot at v ~276; lidar z 8.4-8.7 at u 20-20.5 under the cap |
| S bar W face | u -16.40 | 2.8 | SW obliques (u -17.0) vs square-on (-15.2): compromise |
| S bar courtyard face | v 273.00 | 3.3 | lidar sees the one-storey roof (z 8.3-8.7) under the cap from v 273.0 to 276.3 |
| N bar courtyard face, E wing courtyard faces, N bar W steps | cap - 0.4 | 0.4 | not seen (no courtyard coverage) |
| Ground storey: SW lobby glazing | v 263.20 (u -18.9..-6.0), W face u -18.90 | 1.0 under the brick, 0.3 under the cap | lidar z 8.5-9.1 at u -19 under the W cap; SW views |

The lidar check is unchanged (iou_lidar_tolerant 0.8982, median 0.03, p95 0.13, model-only 0).

### What was built

- **Levels:** floors 2-6 at 8.00 / 11.12 / 14.24 / 17.36 / 20.48 (3.12 m), roof slab under the cap at 23.60; punched
  windows 1.40 x 1.60, sill floor + 0.90 (S-pano rows at z 9.6 / 12.7 / 15.8 / 18.9 / 22.1 window centres). Ground
  storey windows sill max(grade + 0.9, 4.3), head 7.00.
- **Street faces (S, E, N):** grey blend brick skin; punched windows with a light aluminium frame and low transom, a
  light corbelled surround (0.10 proud, 0.12 wide), and one rust-red jamb reveal on 35-60 % of them (deterministic).
  - **S (Fifth Ave):** columns u -12.0 / -8.4 / -4.8 / -1.3 / 2.6 / 6.6 on floors 2-6; E bay u 10.0-17.6: two-floor
    lounge (floors 5-6) and floor-2 lounge with rust-red fins and a light metal frame, two windows (u 11.8 / 15.8) on
    floors 3-4, ground-floor lounge glazing; ground windows at u -1.3 / 2.6 / 6.6. **SW lobby:** storefront recessed
    1.0 m under a metal fascia band (7.60-8.40) lettered **`SIGN_1` = "Carnegie Mellon University"** (u -16.0..-9.4),
    glazed door pair at u -11.0; the lobby runs W under the cap to u -18.9.
  - **S bar E end (under the SE soffit):** floors 3-4 lounge (v 263.6-274.8, three fins), windows v 266.0 / 271.0
    on floors 2, 5, 6 and the ground.
  - **E (Clyde St):** columns v 279.6-301.2 every 3.6 on all floors; NE lounge v 304.2-313.0 on floors 5-6; windows
    v 306.0 / 310.4 on floors 2-4; tall ground windows.
  - **N:** columns u 17.1 - 3.5k (10); floor-3 lounge u 11.8-19.4; three grey service doors (u 10.6 / 13.8 / 17.0,
    2.8 x 3.6) by Clyde St (663 Clyde view), ground windows to the W.
- **W end and courtyard faces:** light metal panel with floor-line panel joints and plain punched windows (no
  surrounds). S bar W face: five stacked glazed bays projecting 0.6 m (v 263.5-265.9; SW obliques), a window column at
  v 269.6, a 0.8 m brick return at the SW corner. N bar W end: a narrow vertical glazed strip (v 311.2) over a glazed
  entry. Courtyard: columns as listed in `facades.py`; ground-floor lounges with 2.0-2.2 m windows. One-storey
  courtyard wing and lobby W face: storefront glazing (mullions ~1.55, transom at +3.0, fascia above 7.40), door pair
  on the wing's N face.
- **Roof:** cap fascia, soffit and parapet coping in `MAT_MetalPanel`; louvre slats on the screen walls, a grille on the
  AHU, louvre bands on the penthouse's Clyde St face.

### Uncertainties / for review

- The set-back wall lines at the W end (u -16.4) and SE (u 18.6) are good to about 1 m; the cap soffits are flat
  (the Street View soffits taper toward the cap tips).
- Courtyard faces were not seen at street level: metal panel, window columns and ground-floor glazing are a
  reasoned guess (CMU: brick / metal panel / cement panel; the W face is metal panel).
- Window columns on E and N are evenly spaced counts from oblique views, not measured one by one; the real surrounds
  are angled (corbelled) and the red reveals follow LTL's shading / privacy pattern, which is not reproduced exactly.
- Brick is one flat grey (the real brick is a mottled light / dark grey blend).
