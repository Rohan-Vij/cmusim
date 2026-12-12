# Schenley Plaza Pavilion (OSM way/839133827), massing notes

## Identity: this is the Tent, not The Porch
OSM tags the way `amenity=shelter, shelter_type=picnic_shelter, name="Schenley Plaza Pavillion"` (sic). At this spot
(east end of Schenley Plaza, between the PNC Carousel / K-Station BBQ kiosk to the W and the Schenley Dr curve to the E)
the lidar, the Google 3D obliques and Street View (inside the structure, Dec 2018) all show **the open-sided tensile
fabric tent** with café tables, not a restaurant building. The Porch at Schenley is the neighbour **way/240900036**
(unnamed in OSM, x -656..-629, y -269..-234, top ~12 m) at the NW corner of the plaza. The lane brief called this
"the restaurant pavilion (The Porch)": the model follows what stands on way/839133827. If The Porch is wanted as a
hero, it is way/240900036. Display name for the manifest: "Schenley Plaza Tent" is what people call it; OSM name
"Schenley Plaza Pavilion" is kept for the slug. Not CMU (cmu:false).

## What it is
- Single-peak tension tent on one central aluminium mast, crown ring/cap at the peak (~13.65 m), concave tan/khaki
  PVC membrane falling to a polygonal eave at ~3.75 m all round. Perimeter aluminium poles (about 16; count from
  Street View, not verifiable in lidar) carry the eave; a ~0.7 m deep straight valance band hangs at the eave
  (khaki outside, the underside of the membrane reads warm tan / orange-beige in daylight).
- Open sides. At every perimeter pole a grey/blue-grey curtain panel is gathered and tied back (ties at ~1.2 m), so
  each pole reads as a ~0.5 m wide draped column from ground to valance.
- Inside: brick-paver floor at grade, green metal café tables and chairs (bistro sets), a few string/flood light
  heads clamped to the mast and poles. One or two raked inner struts/poles are visible near the mast in Street View.
- Around it: a concrete ring walk (~2 m wide) hugging the eave, with straight concrete paths radiating N and E to the
  plaza walks; lawn beyond. Tree crowns from the S/SW/SE overhang the eave (to z ~18).

## Frame and ground
World X east, Y north, Z = NAVD88 - 272 m. DEM under the tent 0.03-0.19, median 0.14 (flat). Model floor reference
Z_GROUND 0.14. The mast and pole bottoms go to -0.16 (buried 0.3 m).

## Massing (src/massing.py, collection SCHENLEY_PLAZA_PAVILION_MASSING)
| object | what | numbers |
|---|---|---|
| `M_Membrane` | one closed lofted solid: top surface 13 rings (s 0.06..1.0) x 48 bearings, valance outer face down to the hem, 0.10 m hem, underside 0.25 m below the top | eave top 3.72, valance hem 3.05, crown ring at 13.05 |
| `M_Crown` | crown cap cylinder r 0.75 at the apex | 12.80 -> 13.65 |
| `M_Mast` | central mast r 0.14 (8 sides) | -0.16 -> 12.85 |
| `M_Pole_00..15` | perimeter poles r 0.06, every 3rd outline vertex (bearings 0, 22.5, 45 ... from the apex), 0.18 m inside the valance | -0.16 -> 3.45 |

- **Apex A = (-591.60, -279.70)**: centre of the crown returns (13.35-13.66 within r 1.2). The apex is NOT at the
  middle of the eave outline: it sits ~1.8 m E and ~1.1 m S of it (Google top-down shows the same offset). So the
  membrane is a loft from A to the eave: ring point = A + s * (E(bearing) - A), z = PROFILE(s).
- **Eave outline**: radius from A per 7.5 deg bearing (`R_EAVE`), from 11.9 (N) / 8.9 (E) / 9.45 (S) / 10.85 (SW) /
  11.85 (W) / 13.7 (NW). An irregular oval ~23.6 m NW-SE x ~20 m NE-SW, area 376 m2 (OSM ring 354 m2; the OSM ring is
  ~0.7 m too small on the E side and ~0.8 m too big on the NW). Bearings 125-255 (under tree crowns) come from a
  ray-march on the min-z raster, so the S/SW edge is the least certain part (+-0.4 m).
- **Profile** (median of tree-free returns per s bin): s 0.075 12.78, 0.125 11.59, 0.175 10.64, 0.225 9.93,
  0.275 9.26, 0.325 8.62, 0.425 7.58, 0.525 6.69, 0.625 5.92, 0.725 5.24, 0.825 4.56, 0.925 3.98, 0.975 3.77.
  Eave returns p50 3.76-3.94 on every side.
- The real tent is a polygon with straight eave edges between poles and a scalloped hem; the massing uses the
  smooth 48-gon (pole every 3rd vertex), which is within the lidar noise. The facade pass may snap the eave to a
  16-gon with sag between poles.

## Fit (lidar)
- Raw-return residual (src/pointcheck.py, hero/pointcheck.json): tree-free bearings n 4727, **median |r| 0.109 m,
  p95 0.304 m, bias +0.009**; all bearings n 6554, median 0.124, p95 0.433. 706 returns > 1.5 m above the model are
  tree crowns over the S/SW/SE eave.
- Kit verify (hero/verify.json): iou_lidar_tolerant 0.6815, cells_model_only_beyond_1m **0**, lidar-only 207. The
  207 are 197 tree cells (returns > 4.6 m or multi-return: the tent is < 3.8 m outside its eave), 5 K-Station BBQ
  kiosk cells, 5 low / DSM-only cells (src/iou_cells.py, hero/iou_cells.json). Tree+neighbour-masked tolerant IoU
  **0.989**. Run with `--accept-iou` (reason recorded).
- **Roof residual: `cells_compared` 0, so verify's gate reports `roof_residual_median_abs None` and fails.** The
  kit only compares DSM cells whose 3x3 range is < 1 m and that lie > 1.5 m inside the OSM ring; a tent membrane
  slopes 0.5-3 m per metre everywhere, so no cell qualifies. This is a metric limitation, not a misfit: the
  raw-return check above is the real roof fit. The DSM residual over all tree-free cells inside the eave (sloped
  included) is median |r| 0.366 with bias -0.366, which is the expected max-surface bias of a 1 m DSM on a slope.
  The kit threshold/gate (blender/scripts/kit/common.py, verify_against_lidar.py) is a shared file this lane may not
  edit; the export lane / integrator needs to decide (e.g. a plane-fit residual for sloped cells in the kit, or
  record the pointcheck numbers in the manifest).

## For the facade pass
- Materials: `MAT_TentFabric` (tan/khaki, rough, single-sided look; the underside could be a separate warmer
  `MAT_TentFabricUnder` if a two-sided look is wanted, keep backface culling in mind: the membrane must be visible
  from below), `MAT_MetalAluminium` (mast, poles), curtains `MAT_TentCurtain` (grey-blue fabric), no glass.
- Replace the massing membrane's look, not its fit: keep PROFILE / R_EAVE / A. Valance: straight band 0.7 m,
  slight scallop at the hem between poles.
- Pole bearings in the massing are a guess for phase (0 deg = N of the apex). Street View inside (Dec 2018) is the
  only source for the count; check it again before detailing curtains.
- Floor: brick pavers at grade under the whole canopy and the concrete ring walk belong to the Schenley Plaza
  landscape spec (a landscape agent is working the plaza now); do not add a floor slab in the model unless that
  spec leaves the pad out, and then only a 2-3 cm pad to avoid z-fighting.
- Furniture (bistro tables), lights and the curtains are optional detail; they must not collide (cm_collide = 0)
  except the curtain bundles at the poles, which are where the player should stop.
- No signage seen on the tent.
- Collider: the hem is at 3.05 m, so the player walks under the eave freely; only the mast and poles should
  block. The stats run shows the poles land in the collider's "relief" parts (dropped); the mast stays.

## Sources
- USGS 3DEP 2024 lidar (ref.json), OSM way/839133827.
- Google Maps 3D obliques (headings 0/90/180/270 + top-down) and Street View (Schenley Plaza, inside the tent,
  Dec 2018), reference only.
- Pittsburgh Parks Conservancy runs Schenley Plaza (the tent is its event/seating tent); no published drawings found.

## Uncertainties
- Pole count (16) and phase; valance depth (0.7 m) and hem height (3.05 m): lidar has no returns under the eave.
- S/SW eave edge under tree crowns (+-0.4 m).
- The tent may be seasonal in parts (curtains rolled down in winter); modelled open with tied-back curtains.

## Facades (src/facades.py, pass 2)
Re-runnable: re-execs massing.py (no verify, no save), edits the massing without touching its fit, adds the detail
collections, box UVs, saves. Imagery: Street View Nov 2024 from Schenley Dr (4125 Schenley Dr pano, looking W), the
Mar 2017 photosphere inside the tent (six 60-deg views), Google Maps 3D; reference only.

What the imagery shows (and the model does):
- **15 side poles, not 16.** The 2017 photosphere shows 15 distinct poles in six overlapping views; every overlap
  matched within 2-5 deg and there is no hidden one behind the banner or the mast. `src/poles_fit.py` fits the camera
  position, compass offset and pole phase with equal arc spacing along the eave (rms ~3 deg; with N=16 one predicted
  pole has no observation). Result in `src/_poles.json`: poles at bearings from A 8.5, 32.6, 59.5, 89.4, 119.0, 143.1,
  170.0, 195.0, 220.2, 245.0, 268.5, 288.8, 308.4, 327.9, 347.5 deg, 4.6 m apart. The lidar cannot see them (no
  15/16-periodic signal in the membrane returns, amplitude < 2 cm), so the phase is +-5 deg.
- **Eave in straight bays.** The membrane is rebuilt as a 15-bay pole tent: the eave runs in straight chords between
  the poles, the inner rings blend linearly in s from the smooth lidar outline (crown) to the polygon (eave), 2
  vertices per bay (pole line + mid-bay). The eave vertices sit 1.5 % outside the measured outline (`VERT_K`): the
  outline was median-filtered over more than one bay, so it averages vertex and chord. Fit after the change: tolerant
  IoU 0.6841 (was 0.6815), lidar-only cells 205 (was 207), model-only 0, raw-return residual tree-free median 0.111 m,
  p95 0.29 m, bias +0.001 (was 0.109 / 0.304 / +0.009).
- **Colours.** Light cream membrane top (`MAT_TentFabric` 0.80/0.76/0.62, after review: Google 3D reads light cream;
  facades.py now applies its materials after the massing re-exec, which used to reset it to tan), grey side-wall curtains
  (`MAT_TentCurtain`). The underside reads warm translucent tan from inside (2017): `MAT_TentFabricUnder` on the
  underside, valance lining and hem. Underside seams `MAT_TentSeam` (radial on every pole line and mid-bay, 8 cross
  seams), detail only.
- **Valance:** straight, 0.67 m (3.72 -> 3.05), no scallops (Nov 2024).
- **Crown:** the massing cap (r 0.75, to 13.65) matches the narrow pinched top in Nov 2024. Under it an aluminium
  crown ring (r 0.66) with two crossed spokes (the oculus seen from inside in 2017).
- **Mast** r 0.085 (was 0.14: the 2017 sphere shows a ~0.17 m aluminium pole about 1.3 m from the camera, ~4-5 deg
  wide), 0.4 m base plate; a cluster of four floodlight heads clamped at 3.65-4.4 m (2017; may be gone).
- **Side poles** r 0.035, 0.20 m inside the eave, to 3.53 (into the membrane), small cap at the top.
- **Curtains:** each pole carries a gathered, tied-back bundle (grey; 0.84 m wide where it hangs at the eave, pinched
  at the tie ~1.2 m, flaring onto the pavers; 7 folds). Configuration: Nov 2024 shows the side walls let down in most
  bays (enclosed, a few bays open); Mar 2017 and Dec 2018 show them tied back. Modelled tied back (open), which is
  how the tent is used as café seating in season. The curtains collide (FACADE_PERIMETER), so the player stops at
  each pole and walks in through any of the 15 open bays.
- **Floor:** paver pad (`MAT_BrickPaver` 0.40/0.34/0.28 weathered grey-tan, DEM + 0.03, 6 cm skirt) under the whole
  canopy to 0.05 m inside the eave, in FLOOR_DETAIL (`cm_collide = 0`). It still collides: `kit/proxies.py` drops only
  stick-like detail and keeps panels, so the pad (and the mast base plate) are in the collider as a 0.01-0.05 m ledge;
  harmless, the feet land on the visible pavers. A light-grey foot disc (r 0.25, 3.5 cm) sits under each curtain
  bundle (`D_CurtainFeet`, METAL_DETAIL). The landscape spec only has the asphalt `tent_ring` round the old OSM outline
  (its hole is 0.3-2.9 m inside the eave everywhere), so the pad covers the hole and the inner part of the ring.
- Not modelled: the café furniture (landscape `cafe_set` objects, see hand-off), the Pittsburgh Parks Conservancy
  banners hung between poles in 2017 (temporary vinyl), the curtain track. No permanent signage on the tent.

Collections: `_MASSING` (membrane, crown, mast, 15 poles), `_FACADE_PERIMETER` (curtains, collide),
`_SEAM_DETAIL`, `_METAL_DETAIL` (crown ring, pole caps, mast lights, base plate), `_FLOOR_DETAIL` (pavers), the last
three `cm_collide = 0`. 6 materials. Triangles 8,732 (budget 60k); shadow proxy 1,772 (<= 3k); collider 7,649 (after the export-pass fixes).

Renders (EEVEE, eye 1.6 m over REF_terrain): `renders/f_schenleydr.png` (the Nov 2024 Schenley Dr pano spot,
-555.0/-288.6), `f_north.png` and `f_entry_n.png` (plaza walk N of the tent), `f_inside_w.png`, `f_inside_e.png`,
`f_inside_up.png` (the 2017 photosphere spot). Silhouette, peak, valance depth and pole rhythm match the imagery.

## Entrances
Open-sided: every one of the 15 bays between poles is a way in (about 4.3 m clear between curtain bundles at
walking height, under the 3.05 m valance hem). Sill = the paver pad at DEM + 0.03 (0.12-0.22), flush with the ring
walk; no steps or ramps. Main approaches (Street View): the plaza walk from the N (bay between poles at bearings
347.5 and 8.5, around (-592, -267.6)), the concrete paths from the E / Schenley Dr (bays at 59.5-89.4 and 89.4-119.0,
around (-583.0, -277.3) and (-582.8, -281.9)), the K-Station / carousel side on the W (bay 245.0-268.5, (-602.4, -282.3)).

## Landscape hand-off (Schenley Plaza spec)
- `tent_ring` (asphalt): its hole is a circle about the OSM centroid and lies 0.3-2.9 m inside the real eave all
  round (most on the S/SE). The model's paver pad covers everything inside the eave polygon (15 pole points in
  `src/_poles.json` pushed out 0.20 m), so the ring's hole should be that polygon and the ring itself the ~2 m
  concrete walk outside the eave (Street View 2017/2024: light concrete, not asphalt).
- Café furniture under the canopy: green/black folding bistro tables and chairs (2017), about 8-10 sets spread over
  the pad, clear of the mast (-591.6, -279.7) and the curtain bundles; landscape `cafe_set` objects.
- A post-top lamp stands just outside the E eave by the path to Schenley Dr (Nov 2024), and trash/recycling bins at
  the N and W bays; landscape objects.
- No floor geometry is expected from the spec under the canopy (the pad is in the model).
