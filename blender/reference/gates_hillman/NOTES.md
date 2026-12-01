# Gates and Hillman Centers: massing hand-off notes (pass 1)

Massing collection: `GATES_HILLMAN > GATES_HILLMAN_MASSING` in `blender/gates_hillman.blend` (17 objects, about 1,360 tris).
Frame: X = east, Y = north, Z = NAVD88 − 272.0 m, 1 unit = 1 m. Built in place at 1:1.
Every full-height volume runs from 1 m below the lowest bare-earth DEM cell under it (+1.5 m buffer) up to its lidar roof.

The massing is fully scripted. Re-run in this order:

```
cd pipeline && uv run python ../blender/reference/gates_hillman/src/export_ref.py --pad 25   # merged ref.json (Gates+Hillman+connector)
cd pipeline && uv run python ../blender/reference/gates_hillman/src/extract.py                # lidar/OSM -> src/massing_spec.json
blender -b blender/gates_hillman.blend --python blender/reference/gates_hillman/src/massing.py  # builds + saves
blender -b blender/gates_hillman.blend --python blender/reference/gates_hillman/src/verify.py   # shared check + tree-filtered variant
```

`ref.json` was re-exported by `src/export_ref.py`. The stock exporter takes one OSM id, and the Gates relation alone misses Hillman.
The merged footprint is Gates `relation/21724637` + Hillman `way/1569847706` + the covered connector `way/1569847708`, all members
of `relation/21724638` "Gates and Hillman Centers". Those ids and `way/1569847709` (the Gates SW part) are dropped from `neighbors`.
**hideProcedural** must list: `relation/21724637`, `relation/21724638`, `relation/21724636` (the Gates outer member, layer=1),
`way/1569847706`, `way/1569847708`, `way/1569847709`.

## 1. Lidar check (shared `verify_against_lidar.py`)

| metric | value | target |
|---|---|---|
| roof_residual_median_abs | **0.02 m** | ≤ 0.15 |
| roof_residual_p95_abs | **0.15 m** | ≤ 1.0 |
| cells_model_only_beyond_1m | **0** | 0 |
| iou_osm | 0.945 | n/a |
| iou_lidar_tolerant | **0.821** | ≥ 0.97 (not met, see below) |

The shared check misses its IoU target because of **trees**, not the building. Its lidar mask is every DSM cell more than 2.5 m above the DEM
within 6 m of the outline. Gates sits in a wooded ravine: courtyard trees between Gates and Hillman, the woods west and south, the
street trees along Hillman's north side, and the tree crowns in the east notch. `src/verify.py` re-checks every lidar-only cell against the raw
returns. 907 of the 1016 cells are canopy (3×3 DSM std > 0.6 m, or a vertical return spread > 1.5 m inside the 1 m cell).
With those removed, **iou_lidar_tolerant_no_trees = 0.977**. The 109 smooth leftovers are:
- About 60 cells of a **flat deck at z ≈ 3.8–4.2** SW of Gates (x 38–57, y −188…−203). The DEM there reads −1…−4, so this is a paved
  plaza / garage-roof deck over lower ground. It is not building and belongs to terrain / landscape. **Flag for integration:** the bare-earth
  DEM under it is 5–8 m too low for a walker.
- The stub of the **Gates ↔ Newell-Simon covered bridge** (OSM `way/1569849805`, `bridge=covered`, deck/roof about 14.0, x 24–48,
  y −187…−181), which lands on the Gates west face at x ≈ 45–48, y ≈ −184…−187. It is not in this footprint and is not modelled here.
  `build_bridges.py` only builds `highway` bridges, so no pipeline builds this covered bridge yet. Its owner still needs to be decided.
- Smooth-topped tree crowns (single cells at z 11–19) in the Gates/Hillman courtyard.

## 2. Published facts (sources at the end)

- Architects: Mack Scogin Merrill Elam Architects (design), Gensler (associate), Arup (structure/MEP), landscape by Michael Van Valkenburgh.
  Completed 2009. AIA Honor Award 2012, LEED Gold. 208,000 sq ft plus a 150-car garage. Cost $81 M.
- "10-level concrete frame" (Gates); the lowest two levels are below grade and are parking (the **CMU Gates Parking Garage**, entered at the
  south tip). The five levels above link the lower and upper campus. The top two floors are mostly faculty offices. The floor plate is **larger on the
  upper floors**, so the building cantilevers out over the ravine.
- Two volumes: Gates (south, "seven stories at the top of the hill") and Hillman (north, "smaller, trapezoidal, four-story"). They are
  joined by a **multistory glass-enclosed lobby/bridge**.
- Cladding is a zinc rainscreen: **black diamond-shaped zinc shingles**. The **310 windows** each have a different **silver zinc surround**,
  which masks a consistent window size. More conventional curtain wall faces the courtyards between the two volumes.
- There are five green roofs and a winter garden. The Helix (a 650 ft spiral ramp) is inside. The **Randy Pausch Memorial Footbridge** lands at
  **level 5** on the SE side. It is not modelled here; the bridge pipeline owns `way/158105937`.

## 3. Levels (lidar roofs and the inferred floors)

| Z (local) | lidar | probable level |
|---|---|---|
| −4.5 … −1 | ground at the S tip / SW ravine | garage entry, L1 ≈ −1.3 |
| 3 … 5 | ground in the east court and the SW plaza deck | L2 ≈ 2.8 |
| 7 … 14 | ground at the N (Hillman / Newell-Simon side) | L3 ≈ 6.9, L4 ≈ 11.0 |
| ≈ 15 | Pausch bridge deck where it meets Gates (x ≈ 80, y ≈ −195) | **L5 ≈ 15.0** (published "fifth level" bridge) |
| **18.71** | east-notch terrace roof (green roof with trees) | L6 terrace (L6 ≈ 19.1) |
| 18.43 | low roof east of the connector | about L6 |
| **26.78 / 26.82 / 26.90** | Hillman roof / NW block / Gates SW wing | L8 ≈ 27.2 (roofs a few dm below the floor line) |
| 27.12 | glass connector roof | L8 |
| **35.38** | Gates main roof (membrane; parapet edge reads about 35.5–35.8) | roof above L9 (L9 ≈ 31.3) |
| 36.8–37.4 | raised roof bands / mech platforms | rooftop |
| 37.9–38.8 | long raised band on the NW (tops ≈ 38.0) | rooftop |
| **39.5–39.8** | penthouses (max return 39.98) | penthouse |
| 29.3–29.4 | Hillman skylight monitor ridge (monoslope, falls east to about 27) | Hillman rooftop |
| 31.20 | Hillman penthouse | Hillman rooftop |

Floor-to-floor is about **4.1 m** (L5 at 15.0 up to the roof at 35.4 is 5 storeys). These levels are inferred from the bridge deck and the roofs; no section
drawings were found. Hillman's roof (26.8) is about one storey under the Gates L8 line, which fits its "four storeys" over its ~9–14 m north grade.

## 4. Objects (`GATES_HILLMAN_MASSING`)

| object | top | bottom | source / notes |
|---|---|---|---|
| `M_Gates_Main` | 35.38 | −5.88 | OSM Gates outline minus the SW wing, **with the lightwell hole** (65.1–75.3, −185.1…−173.6) |
| `M_Gates_SWWing` | 26.90 | −6.40 | OSM `way/1569847709`: the lower south-west wing at the garage tip, green roof in imagery |
| `M_Gates_NWBlock` | 26.82 | 2.03 | lidar: small block outside OSM at the Gates NW corner (x 60.5–67.4, y −146.8…−141) |
| `M_Gates_EastTerraceBlock` | 18.71 | 0.97 | lidar: the low block filling the east notch (x 79–98, y −192.5…−175), green roof with trees; the Pausch bridge meets its south edge |
| `M_Hillman_Main` | 26.78 | 5.82 | OSM Hillman outline |
| `M_Connector` | 27.12 | 8.06 | lidar strip (about 3 m wide) from Gates (93,−149) to Hillman (97,−137). OSM `way/1569847708` sits about 1 m west of it. Glass |
| `M_Connector_EastLow` | 18.43 | 10.78 | lidar: low flat roof on the connector's east side (x 96.5–101.5, y −150.5…−139) |
| `M_Gates_Roof_L0_01..03` | 36.8–37.4 | 35.33 | raised roof bands / mech decks (rect pieces from lidar) |
| `M_Gates_Roof_L1_01` | 37.9–38.9 | 35.33 | the long NW raised band and the bases around the penthouses |
| `M_Gates_Roof_L2_01..03` | 39.5–39.8 | 35.33 | penthouses: west (66–85, −174…−156), east (86–104, −168…−156), north (79–91, −158…−150) |
| `M_Hillman_Roof_L0_01` | 29.3 (sloped) | 26.73 | skylight monitor along x 107–113, y −134…−115. Plane-fit top: high on the west, falls east |
| `M_Hillman_Roof_L0_02` | 28.0 | 26.73 | small rooftop unit (88.7, −121.4) |
| `M_Hillman_Roof_L1_01` | 31.20 | 26.73 | Hillman penthouse (x 91–101, y −130…−116) |

The roof elements are the maximal-rectangle cover of each lidar blob, built in the blob's own rotated frame and merged into one object per blob. The facade pass can
replace them with cleaner hand-shaped penthouses if it wants, but it should keep their tops. Their footprints follow the 0.5 m raw-return raster, so
edges are good to about ±0.5 m.

## 5. Elevations for the facade pass (from Google 3D, 8 headings + top-down)

**Common to Gates and Hillman:**
- Walls: near-black zinc shingle rainscreen (`MAT_ZincDark` 0.11/0.115/0.12).
- Windows: punched, roughly square to slightly tall, about 1.5–2.0 m wide. They are staggered from floor to floor, with no strict column grid. Each window is framed by a projecting
  **silver zinc surround** (`MAT_ZincSilver`) whose depth and angle vary, so the facade reads as a dark field with scattered light frames.
- Expect about 4.1 m floors and 1 window row per floor.
- Parapets are flush with no cornice; the roof edge reads as a thin light coping.

Elevation by elevation:
- **West (toward Newell-Simon / the ravine), Gates faces at 69–75°** ((45.1,−183.5) → (52.8,−163.3) → (57.8,−144.3)):
  about 9 storeys visible. The **upper floors overhang the lower ones** (a deep shadow under the upper block is visible from the west and SW).
  The facade pass should cut a recess or soffit under the cantilever on the lower 2–3 floors. The overhang depth is unknown from lidar (DSM
  only sees the roof); it looks like about 2–4 m. The Newell-Simon covered bridge lands at about z 14 (L4/L5) at (45–48, −184…−187).
- **SW face** ((48,−187) → (59.4,−198.1)): lidar sees a narrow ledge or canopy just outside the wall, about 1.5–2 m deep, rising from z ≈ 11.7 at
  (47,−188) to ≈ 18.4 at (58,−199) and continuing along the SW wing at 15–17. It might be a sloped canopy over a ramp or stair, or a projecting
  inclined surround. **It is not modelled. Confirm it in Street View** (`geo street 45 -200 60`).
- **South tip** (the garage, (55,−207) → (85.4,−213.6) → (91.2,−203.9)): the garage entrance is at grade (−4.5). The SW wing (26.9) has a green roof.
  The main block rises to 35.4 behind it.
- **SE / Pausch-bridge side** ((91.2,−203.9) → (77.4,−194.2)): the bridge comes in at about z 15 near (79–80, −195). The east-notch block
  (`M_Gates_EastTerraceBlock`) sits north of the bridge with a green-roof terrace and trees at 18.7. Its east face (x ≈ 96.5–98) drops to the
  red sport court at grade (≈ 4.8).
- **East face** ((98.4,−177.9) → (114.9,−155.2), 52° and 165°): about 8 storeys above the court, the same window treatment.
- **North face of Gates toward the courtyard** ((67.6,−142.1) → (93.9,−149.3), 165°): faces the Gates/Hillman courtyard. Per the published
  description, **this courtyard side has more curtain-wall glazing**, and imagery shows lit glass in the connector zone.
- **Lightwell** (the hole, 65–75 × −185…−173.6): open to the sky. Its inner walls should be glazed (curtain wall), with about 9 storeys visible down to the floor.
- **Connector** (`M_Connector`): a multi-storey glass lobby/bridge. From the NW it shows full-height gold-lit glazing between the two blocks.
- **Hillman** (`M_Hillman_Main`): 4 storeys above the north grade (Hillman's north side faces Newell-Simon / Forbes, ground ≈ 9–14). The windows
  are more regular than on Gates but use the same dark zinc and silver surrounds. Its south face (159°) looks onto the courtyard with trees.

**Roof:** white/light grey membrane with brown staining (`MAT_RoofMembrane`). Penthouses and raised bands are light metal panel.
The Gates penthouses carry mech units (lidar 39.5–40.0). The NW raised band (38.0) runs parallel to the west facade.

## 6. Uncertainties

- The cantilever / undercroft geometry on the Gates west and south (the lidar is roof-only).
- What the SW ledge (11.7 → 18.4) is.
- Whether `M_Gates_EastTerraceBlock` is fully enclosed down to grade, or has an open undercroft / loading area under the terrace. Lidar
  shows only the terrace roof and the surrounding ground.
- `M_Connector_EastLow` (18.43) could be a canopy rather than an enclosed volume.
- Floor levels are inferred (bridge at 15.0 and 4.1 m pitch), not taken from drawings.

## Sources

- Architect Magazine, "Carnegie Mellon University Gates and Hillman Centers": https://www.architectmagazine.com/?p=92703
- Architectural Record, "Gates and Hillman Centers": https://www.architecturalrecord.com/articles/5779-gates-and-hillman-centers
- Architect Magazine, AIA Honor Award jury notes: https://www.architectmagazine.com/?p=100528
- ArchDaily project page (credits, year): https://www.archdaily.com/128819/
- Google Maps 3D obliques at 0/45/90/135/180/225/270/315° plus a top-down view (looked at only, nothing saved)
- USGS 3DEP 2024 lidar via `ref.json` (raw returns + 1 m DSM/DEM); OSM ways and relations as listed above

# Facades (pass 2)

Script: `src/facades.py` (re-runnable, headless; `-- --verify` also runs the shared lidar check into `src/verify_facades.json`).

```
blender -b blender/gates_hillman.blend --python blender/reference/gates_hillman/src/facades.py -- --verify
blender -b blender/gates_hillman.blend --python blender/reference/gates_hillman/src/verify.py   # tree-filtered IoU
```

It rebuilds these child collections of `GATES_HILLMAN` on every run:

| collection | content |
|---|---|
| `GATES_HILLMAN_FACADE_GATES` / `_FACADE_HILLMAN` | punched windows `W_<tier>_<n>` (linked instances of 24 window-unit meshes `WIN_<w>x<h>_<k>`), `CANT_SoffitFascia` |
| `GATES_HILLMAN_FACADE_COURTYARD` | `CW_Glazing`: curtain-wall glass, spandrel bands, the Hillman concrete plinth |
| `GATES_HILLMAN_FACADE_ENTRANCES` | `ENT_PauschBridge_L5` (sill 15.0), `ENT_Garage` (−3.6), `ENT_Gates_Courtyard` (7.5), `ENT_Hillman_North` (9.4) |
| `GATES_HILLMAN_ROOFS` | `ROOF_Copings`, `ROOF_GreenRoofs` (SW wing, east terrace), `MECH_Fan_*` (linked mesh) |
| `GATES_HILLMAN_WINDOW_DETAIL` | `CW_Mullions` (mullions/transoms, `cm_collide = 0`) |
| `GATES_HILLMAN_RAIL_DETAIL` | `RAIL_Terrace` (east L6 terrace guard, `cm_collide = 0`) |

Window units are also `cm_collide = 0`; the massing wall behind them is the collider.

**Massing edits (idempotent):**
- `M_Gates_Main`: the west undercroft below the cantilever is cut out with an EXACT boolean. It is 3.0 m deep under a soffit
  at 10.6 (L2–L3 recessed) along (57.8,−144.3)→(52.8,−163.3)→(44.9,−184.0). The pristine mesh is kept as the fake-user
  `FAC_orig_M_Gates_Main` and restored on every run. The recess has its own glazed wall and mullions.
- `M_Connector` and `M_Connector_EastLow` walls use `MAT_GlassCurtain`.
- `M_Hillman_Roof_L0_01` (skylight monitor): the high west face is `MAT_GlassSkylight`.
- The `M_Gates_Roof_L2_*` penthouse walls are `MAT_Louvre`.

No roof top moves. Copings stop 6 cm above the lidar roof.

**Imagery used.** Street View panos (Jun 2019): one on the Pausch bridge at local (131,−222) looking NW at the Gates SE wings, and one on
the Hillman north walk at (93.6,−90.5) looking S. They were compared with `render_view.py` cameras at the same spots (eye +1.6). A third comparison was made from the west ravine
(30,−172), against the pass-1 Google 3D notes only. The Google 3D obliques would not load in this session.

What the panos changed:
- **Window density.** The panos show about one window per 3 m of wall per floor, with tall, near-storey-high windows
  (about 1.5–2.4 × 2.2–2.5 m) and thin silver surrounds of varying depth and tilt. The model now has **398 windows** (nominal spacing 2.9 m,
  jitter ±12 %, minimum 0.7 m between windows, sill at floor + 0.7). That is more than the published "310 windows", and the imagery wins. The 310 may count
  surround types or a single campaign.
- **East notch.** A full-height glazed slot rises between the two SE wings above the terrace (curtain wall on (78.2,−189.1)→(79.0,−184.3)→(85.6,−174.9)).
  The terrace block has a **continuous glass storey from L5 (15.0) up to its green roof**, at the Pausch-bridge level, with zinc and punched
  windows below. There is a guard rail around the planted terrace.
- **Hillman north.** It has 3–4 storeys of staggered tall windows over a **light concrete plinth** (about 0.9 m above grade). The glazed doors are at grade
  west of the facade centre, at about x 79.

**Curtain walls** (published: "more conventional curtain wall faces the courtyards"): the Gates north face toward the courtyard runs from grade to
27.2 (the L8 line), with zinc and punched windows above. The Hillman south face and the face at the connector are glazed full height. The lightwell is glazed
on all four sides. The connector and the east-low block are glazed too. The bays are 1.5 m, with spandrel bands (`MAT_SpandrelGlass`, 0.9 m) at
every floor edge and mullions 0.07 × 0.16 m.

**Levels used:** L1 −1.3 (garage, no windows), L2 2.8, L3 6.9, L4 11.0, L5 15.0, L6 19.1, L7 23.2, L8 27.2, L9 31.3, roof 35.38.
A window needs its sill 0.5 m above the sampled DEM grade and above any adjacent lower volume. Windows are kept out of the Newell-Simon
covered-bridge stub (46.5,−185.5, z 11.5–18) and the Pausch landing (79.8,−195.4, z 13.5–19.5).

**Materials:** `MAT_ZincDark`, `MAT_ZincSilver` (surrounds, frames, canopies), `MAT_Glass` (dark punched windows, Tepper's shared values),
`MAT_GlassCurtain` (lighter curtain wall), `MAT_GlassSkylight`, `MAT_SpandrelGlass`, `MAT_MullionSilver`, `MAT_MetalPanel` (copings),
`MAT_Louvre`, `MAT_Void` (garage mouth), `MAT_GreenRoof`, `MAT_RoofMembrane`, `MAT_Concrete` (Hillman plinth). Every generated mesh has box UVs (1 unit = 1 m).

**Signs:** none modelled. No exterior lettering could be confirmed in the panos or the published photos, so no wording was invented. If the garage
or the Pausch-bridge door has a sign, add `SIGN_<n>` once the wording is confirmed.

**Checks after pass 2:** `hero.mjs stats`: ok, **19,967 triangles** (≤ 60k), 429 objects, glass naming ok, shadow proxy 1,350 tris,
collider 2,648 tris. Lidar: median 0.02 m, p95 0.15 m, cells_model_only_beyond_1m 0, iou_lidar_tolerant **0.852** (pass 1 was 0.821; the
window surrounds add edge coverage), and **0.979** with trees removed. Nothing regressed.

**Still open / for review:**
- The cantilever depth (3.0 m) and soffit height (10.6) are inferred. The lidar is roof-only and no west Street View exists. The Modern Steel
  "60 ft cantilever" result from a web search is about another building, so it was not used.
- The SW-face sloped ledge (z 11.7→18.4) is still not modelled. Concrete piers under the south block are visible from the Pausch bridge and are not modelled either.
- The garage-mouth position (south tip, 76.5,−209) comes from the pass-1 note only.
- The window layout is pseudo-random (seeded) at the imagery density. It does not copy the real per-window layout.
- The Pausch-bridge doors sit at 15.0 behind the bridge pipeline's deck. Check that they line up after integration.
