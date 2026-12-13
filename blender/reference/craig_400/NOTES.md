# 400 S. Craig St. (`craig_400`, OSM way/121054817): massing notes

**Not a CMU building: set `"cmu": false` in the manifest.** OSM names it "BAO (CMU)". That is the restaurant's branch
name ("BAO", Taiwanese / Asian, toasttab "bao-cmu"), not the owner. The CMU master building list (2019) has 205, 300,
311, 319, 407 and 417 S. Craig and no 400. CMU's Craig St purchases in the news are 317-319 S Craig. I found no
source saying CMU owns or uses 400 S. Craig. It is private retail.

The **NOTES placeholder was wrong about the location**. The building is not at the Forbes end. It is the first
building **south of Filmore St on the west side of S Craig St**, on the SW corner of Craig and Filmore, across Filmore
from CMU's 300 S. Craig (craig_300) and across Craig from 317-319 S. Craig.

- **South:** way/324870286 (two parts: a one-storey cream-faced cafe front with a pergola patio on S Craig (h ~3),
  and a two-storey white-painted building behind it (h ~10)). This is private and NOT modelled. Our south wall is a
  party wall on that neighbour's north wall.
- **North:** the Filmore St sidewalk, with street trees whose crowns overhang our north parapet (h 6-9.4).
- **West:** a fenced surface parking lot (blue fence), with service equipment against the west wall.

Sources: the lidar; Google Maps 3D (top-down, from the NE, SW and N); Street View Sep 2026 from the S Craig St
crosswalk (heading 300, the full Craig front) and from the NE corner of Craig / Filmore (heading 225, the corner
porch and the Filmore face); Street View Nov 2024 from Filmore St west (heading 140, the NW corner and the west side).
CMU master building list 2019 (https://www.cmu.edu/assets/pdfs/cmu-master-building-list-2019.pdf, for the
not-CMU finding). I found no architect, construction year or published floor count. It reads as a mid-century
one-storey brick commercial block.

## Frames

- Grid G: origin O = (-314.244, 8.835), the OSM corner where the west stub meets the south wall. It is rotated
  TH = 4.875 deg, along the OSM south wall. u = dx cos + dy sin (+u = east, toward S Craig St), v = -dx sin + dy cos
  (+v = north, toward Filmore St). **The S Craig St front is the EAST face at u = 29.50.** Heights: h = Z - 6.30
  (Z = NAVD88 - 272).
- The model follows the lidar. The OSM outline is about 0.6 m north of the real south wall (OSM v 0 vs lidar v -0.60).
  The other faces agree with OSM to within 0.25 m.
- World corners of the main block: SW (-316.53, 8.04), SE (-284.80, 10.74), NE (-285.87, 23.30), NW notch
  (-313.82, 20.91) / (-313.48, 16.98) / (-317.27, 16.66).
- Ground (DEM 1 m outside the walls):
  - S Craig sidewalk: 5.79 at the S end, rising to 6.15 at the Filmore corner.
  - Filmore St sidewalk: 6.25 (E), rising to 6.85 (W).
  - West lot: about 6.95.
  - Model base Z 5.43, which is the lowest ring cell 5.73 minus 0.3.
  - So the floor is probably at about Z 6.9 (the west and Filmore-west grade). On S Craig the storefront sits about
    0.8-1.1 m above the sidewalk on a brick base, and the corner entrance is reached by steps.

## Massing (src/massing.py, collection CRAIG_400_MASSING)

| Object | Extent (G) | Heights (Z) | Notes |
|---|---|---|---|
| `M_Main` | u -2.35..29.50, v -0.60..12.00, minus the NW notch (u < 1.45, v > 8.05) and the NE porch cut (u > 26.65, v > 9.25) | base 5.43, coping **11.30** (h 5.00), roof **10.87** (h 4.57) | brick walls straight up to the coping. The parapet is 0.35 m wide, 0.50 m on the S Craig front. The roof is flat (p50 4.56-4.58 everywhere) |
| `M_Porch` | u 26.65..29.50, v 9.25..12.00 | base 5.43, roof **9.90** (h 3.60) | NE corner entrance. **Placeholder closed solid: the facade pass must open it** (see below) |
| `M_PorchFascia` | u 29.15..29.75, v 9.25..12.50 | 9.20..10.75 (h 2.90..4.45) | the white sign band / sign box over the corner porch on the S Craig face (lidar tops 4.4-4.5) |
| `M_PorchCanopy` | u 26.65..29.15, v 12.00..12.50 | 9.60..9.95 | the porch roof runs 0.5 m past the north wall line over the Filmore side (lidar 3.4-3.7 at v 12.1-12.6) |
| `M_Annex_W` | u -5.25..-2.35 for v -0.45..1.90; u -4.35..-2.35 for v 1.90..3.70 | base 5.43, roof **9.68** (h 3.38) | low flat-roofed box against the west wall (white panelled walk-in / service box seen from the lot); about 2.7 m above the lot grade |
| `M_RTU_1..5` | u 12.65..15.10 v 0.15..1.85; 15.65..17.35 v 2.65..5.35; 5.65..7.35 v 6.15..8.85; 19.40..21.60 v 7.90..9.60; -0.35..1.10 v 2.40..3.85 | tops 11.95 / 11.90 / 11.89 / 11.94 / 11.86 | rooftop HVAC units, about 1.05 m tall |
| `M_Vent_1..4`, `M_Curb_5..6` | small boxes along the S parapet and near the SW corner | tops 11.72-12.10 | exhaust vents / curbs (kitchen exhaust likely) |

Triangles: 248 (shadow 248, collider 248).

Lidar check: `iou_lidar_tolerant` 0.6629 (waived), `roof_residual_median_abs` 0.03 m, `roof_residual_p95_abs` 0.51 m,
`cells_model_only_beyond_1m` 0. `src/audit.py` classifies all 241 lidar-only cells:
- 125 on the attached south neighbour way/324870286.
- 116 on open ground: Filmore St and S Craig St tree crowns, a vehicle at the S Craig curb (u 32.5-35.5, h 3.0-3.4),
  and lot clutter.
- 0 inside our own outline.

The masked IoU (cells within 1 m of the model) is 1.0. The p95 comes from DSM smear at the RTU edges.

## Elevations (for the facade pass)

- **East, the S Craig St front (u 29.50, v -0.60..9.25, then the porch to 12.0).** One storey of **red brick**
  (common running bond, darkish red) with a plain parapet and a light stone / precast coping. The face has a
  storefront band of large plate-glass windows (dark frames, posters and menus inside) set on a brick base that grows
  taller toward the south as the sidewalk falls. There are **three red fabric awnings** over the windows with white
  lettering on the valances. The lettering is not legible enough to transcribe, so the panels need a `(...)` note
  unless you can confirm it. "BoBa Tea" can be read on the middle one, and the north one may read
  "Taiwanese Dishes". The lidar shows the awnings at u 29.5-30.2, h 2.4-3.0 (Z 8.7-9.3), so each projects about 0.7 m.
  - Two black cast-iron street lamps with hanging flower baskets stand on the sidewalk in front. These are landscape
    items, not the hero.
- **NE corner porch (u 26.65..29.5, v 9.25..12.0).** The corner entrance is recessed under the lower porch roof.
  - Steps (about 4 risers) rise from the S Craig / Filmore corner to a raised landing with a brown wooden railing.
    The landing is about Z 6.85-6.9, level with the interior floor.
  - The glazed entry door is set back on the west / south side of the porch.
  - A white sign band crosses the S Craig face above the porch (`M_PorchFascia`), with a white box sign above it
    reading **"芋见 BAO"**. The Chinese characters are on the left and the Latin "BAO" is in black.
  - The porch is open on the north and east sides at ground level. Hollow `M_Porch` out to about 2.9 m clear
    height. Keep brick piers at the NE corner if photos show one. Give the steps / landing collider geometry so a
    player can walk up to the door.
- **North, Filmore St (v 12.00, u 1.45..26.65).** Red brick with a few small windows / a service door. Street trees
  partly hide it. The parapet coping is level at 11.30 while the sidewalk rises to the west, so the wall is about
  5.0 m tall at the corner and 4.4 m at the west end.
- **NW notch and west (u 1.45 face for v 8.05..12.0; u -2.35 face for v -0.6..8.05).** The brick here is **brown /
  buff** (darker than the red Craig face, maybe painted or a different brick). On the u 1.45 face (facing the lot)
  there is a black metal back door with a small window beside it. On the main west face there is a green service
  door. A black gooseneck lamp hangs over the doors. Above the doors are utility pipes and a conduit.
- **West annex (`M_Annex_W`).** A white panelled box (walk-in cooler / storage) with condenser equipment on and beside
  it, inside the blue chain-link lot fence. Use `MAT_PaintWhite`, or white metal panel.
- **South (v -0.60).** A party wall. Above the neighbour's roof (Z ~9.3) a strip of plain brick about 1.6 m tall
  shows up to the coping. No openings.
- **Roof.** Light grey / white membrane (Google 3D shows a whitish roof with dark patches) with the RTUs and the
  vents listed above. A low parapet runs all round.

## Uncertainties

- The corner porch interior layout (door position, landing size) and whether a brick pier holds the NE corner.
  Check Street View from Filmore / Craig before building it.
- The awning lettering and the exact window module. Count the bays on the Craig front from Street View (the
  heading-300 view from 40.44513,-79.94880 shows the whole front).
- The interior floor level (estimated Z 6.9 from the steps and the west grade).
- The procedural neighbour way/324870286 shares our south party wall. Its OSM north edge (v 0) sits 0.6 m inside our
  model. That is harmless, because its walls are hidden inside ours, but do not hide or modify it (not our building).

## Landscape hand-off

- The corner steps + landing at S Craig / Filmore (if not built in the hero).
- The S Craig sidewalk lamps with flower baskets.
- The Filmore St street trees (their crowns overhang the north parapet).
- The blue chain-link fence and the parking lot to the west.

## Facades (src/facades.py)

Re-runnable: `blender -b blender/craig_400.blend --python blender/reference/craig_400/src/facades.py`. It re-runs
massing.py, replaces the closed placeholder `M_Porch` with the slab `M_PorchRoof` (u 26.65..29.15, v 9.25..12.0,
Z 9.60..9.90). The slab stays in the massing, so the porch still casts its shadow while the space under it is open.
The script then rebuilds every facade collection, adds box UVs, runs the lidar check and saves. Every wall has a skin
0.12 m proud of its massing face with recessed openings. Glass sits 0.02 m out from the massing face.

Collections: `CRAIG_400_FACADE_E` (S Craig skin, awnings, porch landing + steps, porch walls),
`_FACADE_N`, `_FACADE_W` (notch + west), `_ROOFS` (coping ring, annex cap), `_TRIM_DETAIL` (frames, rowlock
sills, posters, lamp, conduit, unit louvres, annex seams), `_RAIL_DETAIL` (porch railing), `_SIGN_DETAIL`.
The south party wall keeps the plain massing brick.

Sources (reference only, nothing saved or traced):
- Street View Sep 2026 from 319 S Craig: frontal at heading 265-280 with fov 45 and 30. A camera fit to the two
  front corners (f 839 px at fov 45; the coping-to-sidewalk height gives the 10.4 m distance) places the awnings at
  v 0.33-2.49 / 3.18-5.64 / 6.12-8.83. The lidar awning returns, at u 29.6-30.3, agree.
- Street View Sep 2026 from the NE corner of Craig / Filmore, heading 235: the porch, the steps and the sign.
- Street View Nov 2024 from Filmore at u 28.7 (heading 200), at u 15.5 (heading 175, a frontal view of the N face
  at 74 px/m, and heading 222), and at u -4.6 (heading 150, the notch, the back doors and the annex).

### Elevations as built
- **East (S Craig).** Red brick.
  - Two plate-glass shop windows with dark bronze frames and brick rowlock sills: v 0.45-2.40 and v 3.30-5.25,
    glass Z 6.58-9.35.
  - A white menu board and posters behind the glass.
  - Three red awnings: top Z 9.52 at the wall, sloping 0.72 m out to Z 8.74, with a valance to 8.56. Lettering
    panels `SIGN_3` "Dim Sum", `SIGN_4` "BoBa Tea" and `SIGN_5` "Taiwanese Dishes", in white letters on the slope.
  - The third bay is blind brick with a flyer board.
  - A cast-stone band at Z 9.58-9.76 from v 0.20 to the porch, and a cast-stone coping.
- **NE corner porch.**
  - Landing at Z 6.88 (u 26.65..28.60, v 9.25..12.0).
  - Four steps from the S Craig sidewalk (Z 6.18): risers at u 29.50 / 29.20 / 28.90 / 28.60, 0.175 m each,
    spanning v 9.25..10.95.
  - A board-skirt block east of the stair (v 10.95..12.0, out to u 29.45).
  - A brown wooden railing with balusters at 0.13 m along the Filmore side and the east skirt. It has `cm_collide 0`.
  - No post under the canopy corner: the canopy is cantilevered (removed after review; Street View Sep 2026).
  - The back wall (u 26.65) is grey ledgestone veneer with a framed menu. The south wall (v 9.25) is brick with the
    glazed entry door and a sidelight. There is a downlight in the white soffit (Z 9.60).
  - Sign assembly on `M_PorchFascia`: `SIGN_1` "芋见 BAO" (Z 9.86-10.69) over `SIGN_2` "HANDMADE HEALTHY FOOD /
    ^4126877777" (Z 9.28-9.74), with a dark reveal between them. The phone number matches the OSM tag.
- **North (Filmore).** Red brick.
  - Seven windows 1.30 m wide on a 2.95 m module, centres at u 24.35, 21.40, 18.45, 15.50, 9.60, 6.65 and 3.70.
    Glass Z 7.25-9.60, with rowlock sills.
  - A side door at u 12.00-13.10: glass leaf to Z 8.98, transom to 9.60, sill 6.85, with one brick step from the
    sidewalk (6.63).
  - A cast-stone head band (Z 9.60-9.78) runs the full length. A mid band (Z 8.30-8.42) runs between the openings.
- **NW notch and west.** Tan-brown concrete block (`MAT_SplitFaceBlock`). There is a black conduit at Z 10.65 under
  the coping.
  - Notch W face: the black accessible back door, a small window at v 8.60-9.60 (Z 8.50-9.55) with a cast sill, and
    a gooseneck lamp.
  - Notch S face: a green steel service door with a white wall-pack light.
  - Main west face: plain, with two grey utility pipes north of the annex.
  - The massing notes put the green door on the main west face, but the Nov 2024 pano geometry puts it on the notch
    S face (v 8.05). It is modelled there.
- **West annex.** White panel walls with grey seams and a thin metal cap. Its doors face the fenced lot and were not
  seen, so none are modelled.
- **Roof.** A cast-stone coping ring over the parapets (out 0.16 m past the skins, in 0.03 m past the parapet
  faces), louvre faces and fan grilles on the 5 RTUs. (The roof hatch was removed after review: the DSM reads bare
  roof there.)

### Entrances
| Entrance | Where | Sill | Approach |
|---|---|---|---|
| Main (public) | NE porch, glazed door + sidelight in the porch S wall, door u 26.80-27.80 at v 9.25 (faces north into the porch) | Z 6.88 (landing) | 4 steps (0.175) up west from the S Craig sidewalk at u 29.5 (Z 6.18), then the landing |
| Side (Filmore) | N wall, u 12.00-13.10 | Z 6.85 | one brick step (0.22) from the Filmore sidewalk (6.63) |
| Back, accessible | notch W face (u 1.45), v 10.30-11.25, black steel door, faces the parking lot | Z 6.99 | at lot grade (6.95-7.00), level |
| Service | notch S face (v 8.05), u -0.88..0.15, green steel door | Z 7.00 | at lot grade |

Interior floor: about Z 6.88-6.99 (landing and back doors). The S Craig shop windows start at Z 6.58 (pano). That is
below the floor estimate, so either the front floor is lower or the sill reading is about 0.3 m low.

### Sign styles (hand-off for data/signs.json, a shared file this lane may not edit)
`SIGN_1` and `SIGN_2` are white panels with dark lettering. The default hero sign style draws white letters, so they
need a style entry, or they will read blank:
```json
"craig_400": {
  "SIGN_1": { "text": "芋见 BAO", "style": { "font": "sans-bold", "colour": "#5a2a3c", "background": "none", "align": "center" }, "source": "Street View Sep 2026, NE corner of S Craig / Filmore: dark plum letters on the white box sign" },
  "SIGN_2": { "text": "HANDMADE HEALTHY FOOD\n^4126877777", "style": { "font": "sans", "colour": "#4a3a40", "background": "none", "align": "center" }, "source": "Street View Sep 2026: the white band under the box sign; the phone matches the OSM tag" }
}
```
`SIGN_3..5` (the awnings) use the default white lettering. The awning face is a script font; sans stands in for it.
The CJK glyphs in `SIGN_1` depend on the browser's canvas font fallback.

### Uncertainties (facades)
- The porch entry door and sidelight positions within the S wall (±0.4 m): oblique views only.
- The S Craig window head heights: hidden under the awnings.
- The north window centres: from one frontal pano and two oblique ones, ±0.3 m. The u 3.70 window is hidden by a
  street tree in the frontal pano and placed on the module; the NW pano supports it.
- The back-door and notch-window positions (±0.4 m), from one oblique pano.

### Landscape hand-off (updated)
- The corner steps and landing are now built in the hero. Remove them from the landscape list.
- Still landscape: the S Craig sidewalk lamps with flower baskets, the Filmore street trees, the blue chain-link
  fence and the parking lot west of the building, the planter and trash can at the corner, and the bike racks on
  Filmore.

### Result
- 1708 visual triangles, 12 materials, 43 objects. Shadow proxy 248 triangles, collider 1301.
- Verify ok with the IoU waiver: `iou_lidar_tolerant` 0.6685 (up from 0.6629, because the awnings fill lidar cells),
  `roof_residual_median_abs` 0.03 m, `p95` 0.51 m, `cells_model_only_beyond_1m` 0, `iou_osm` 0.9193.
- Street-level renders `renders/fac_{front,ne,porch_n,north,nw,porch_close}.png` were compared with the matching panos.
