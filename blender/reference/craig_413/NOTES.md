# 413 South Craig Street, Union Grill (`craig_413`, OSM way/172662341): massing notes

Private restaurant, **NOT CMU** (`cmu:false`). OSM tags: `amenity=restaurant`, `cuisine=american`, name Union Grill,
address 413 South Craig Street. It is a **one-storey** storefront building on the **east side of S Craig St**, between
411 S Craig (Grapow, two storeys, `craig_411`) to the north and the three-storey white-painted corner block at
Forbes / S Craig (way/172661493, Sushi Fuku on the ground floor; Starbucks, way/1306720931, fills the Forbes corner beyond it) to the south.

I found no architect, date or published drawings. Sources: USGS 3DEP 2024 lidar (ref.json); Google Street View Sep 2026
from the west kerb opposite 411 (pano ApjC4..., headings 90 and 105, fov 80 / 55); Google Maps 3D obliques from the
west (heading 90, at 90 m and 50 m altitude), SW (45) and east (270), plus a top-down view. All of it was used for reference
only. Nothing was saved or traced.

## Neighbours

- **North: 411 S Craig** (way/172662340, hero `craig_411`). Our north wall is 411's south wall line
  v = -8.62 + 0.011 u, moved 0.02 m south so the two models never share a plane. 411 rises 4 m above our roof
  (its roof is Z ~12.9). Its exposed south wall above us carries a blue / teal graffiti mural near the front (Street View).
  Its facade pass models that.
- **South: the corner block** (way/172661493, not a hero yet). It is 3 storeys, white / cream painted brick, roof h 12.2-13.3
  (Z ~17.7-18.7) over u 0..21 and h 10.6 (Z ~16) over u 21..32. Its north wall is our south party wall, v = -16.80.
  Its OSM outline (y up to -22.9) overlaps our lidar extent by ~1.5 m, and OSM puts our own outline ~1.3-1.8 m too far
  north (the same shift craig_411 found).
- **East (rear):** the open service yard / car park between Zebina Way and Flossie Way. Ground there is Z 5.5-5.8,
  about 1 m higher than the S Craig sidewalk.

## Frame

- Grid G is **the craig_411 / craig_407 grid**: origin O = (-266.0, -8.75), rotated 5.0 deg.
  u = dx cos + dy sin (+u = east, away from the street); v = -dx sin + dy cos (+v = north). h = Z - 5.44.
- Extent: **u 1.00 (front, S Craig) .. 33.60 (rear wall), v -16.80 (S) .. north_v(u) = -8.64 + 0.011 u (N)**.
  The front is 8.17 m wide, the rear 8.53 m, and the building is 32.6 m deep.
- World corners: front SW (-263.54, -25.40), front NW (-264.25, -17.26), rear SE (-231.06, -22.56),
  rear NE (-231.81, -14.06). Front centre (-263.90, -21.31). A sidewalk viewpoint 5 m out is (-268.88, -21.75).
- Ground: the S Craig sidewalk (DEM 1 m outside the front) falls from **4.81 at the north end to 4.61 at the south**.
  Rear yard 5.49-5.79. Lowest ring cell 4.59, so the model base is **Z 4.29** (the rear walls run ~1.3 m into the ground).

## Massing (src/massing.py, collection CRAIG_413_MASSING)

| Object | Extent (G) | Z | Notes |
|---|---|---|---|
| `M_Main` | u 1.00..33.60, v -16.80..north_v | base 4.29, roof 8.88..9.00 | one storey. Roof plane h = 3.4132 + 0.0032 u - 0.0021 v (lstsq over 2,763 returns, median abs res 0.017 m): Z 8.89 at the front, 9.00 at the rear. `MAT_PaintedMasonry` walls, `MAT_RoofMembraneLight` roof |
| `M_SignBand` | u 1.01..1.95, full width | roof-0.1 .. **9.77** (h 4.33) | the navy sign-band parapet across the front (`MAT_PaintNavy`). Lidar returns u 1.09..1.93, h p50 4.30, p90 4.35. It carries the "UNION GRILL" letters |
| `M_Parapet_E` | u 33.00..33.59, full width | top 9.29 (h 3.85) | low rear parapet (returns h 3.74-3.90) |
| `M_Curb_S` | u 22.0..33.0, v -16.79..-16.05 | top 9.32 (h 3.88) | a raised curb / cricket against the corner block's wall, rear half only. It rises from h 3.66 at u 21 to 3.85-4.0 at u 24-30 |
| `M_RTU_1` | u 3.90..6.95, v -16.10..-13.55 | 10.06 | front unit (lidar n 64, p90 4.65). In the top-down view it reads as two grey boxes side by side |
| `M_RTU_2` | u 12.95..16.85, v -14.20..-11.95 | 10.12 | n 97, p90 4.69 |
| `M_RTU_3` | u 25.05..27.70, v -14.75..-12.50 | 10.32 | n 97, p90 4.90 |
| `M_RTU_4` | u 25.60..28.80, v -11.70..-9.30 | 10.14 | n 124, p90 4.72 |
| `M_RTU_5` | u 30.55..31.60, v -14.10..-12.85 | 10.36 | n 34, p90 4.94 |
| `M_RTU_6` | u 30.70..31.70, v -11.40..-10.45 | 10.24 | n 17, p90 4.82 |
| `M_RTU_7` | u 23.40..24.30, v -14.60..-14.25 | 10.16 | small curb fan / vent (n 7) |
| `M_Shed` | u 33.58..36.10, v -14.45..-10.85 | eaves 7.84 (h 2.40), **ridge 8.56** (h 3.12) at v -12.65 | gabled rear shed (probably a walk-in cooler or store) against the rear wall. Ridge runs along u. Lstsq h = 3.125 - 0.422 abs(v + 12.65) over 149 returns. Grey metal roof, painted walls |
| `M_Canopy_E` | u 33.58..34.35, v -10.85..-9.70 | 7.36..7.52 (h 1.92..2.08) | flat door canopy off the rear wall, north of the shed (returns h 1.98-2.16). The back door is presumably under it |

Triangles: **160** (shadow 160, collider 160). `hero.mjs stats` is ok.

Not modelled: the S Craig street tree in front (h 13.5, u -3..0, v -9..-10), the awning, the gooseneck lamps and the
sidewalk-cafe railing west of u 1 (facade pass), and the flashing up 411's wall (h 3.6-3.8 at v -9.2..-8.6).

## Elevations (for the facade pass)

- **West, the S Craig St front (u 1.00, 8.17 m wide, v -16.80..-8.63).** One storey, all painted **dark navy**
  (`MAT_PaintNavy`). From Street View, Sep 2026:
  - **Sign band** (`M_SignBand`, about Z 8.35..9.77, ~1.4 m tall): navy fascia with gold serif capitals
    **"UNION ★ GRILL"**, with small gold stars at both ends and between the words. Use a `SIGN_1` panel on the front face
    with text `UNION GRILL` (a `data/signs.json` style: serif / `roman`, gold on navy). There is a thin gold / light line
    along the band's top edge. **Five black gooseneck lamps** are mounted above the letters, along the top of the band.
  - **Awning:** a black retractable fabric awning across the full width, from just under the sign band (lidar lip
    h 3.24 → Z ~8.68 at u 0.75-1.0) sloping out ~1.5-2 m over the sidewalk, valance at about Z 7.0. A white piping line
    runs along its front edge.
  - **Storefront (sidewalk ~4.7 → ~Z 7.6):** dark navy frame. The north ~2/3 is a wide glazed / open front with a
    view into the dark bar (pendant lamps inside). The **entrance door** is in the south third (v ~-15.5..-14.3), a dark
    glazed door with menu / happy-hour posters beside it. Low navy bulkhead.
  - **Sidewalk cafe:** a black metal railing enclosure with flower planter boxes along the kerb side, about 2-2.5 m out
    from the front, with tables and dark umbrellas. It is street furniture: leave it to landscaping, or add a low railing
    as `_DETAIL` with `cm_collide = 0` if wanted.
- **North:** party wall against 411 (hidden, apart from the strip above our roof, which is 411's wall).
- **South:** party wall against the corner block (hidden). Its wall rises 3-9 m above our roof.
- **East (rear, u 33.6, faces the Zebina Way yard):** plain grey painted masonry. The gabled shed covers v -14.45..-10.85,
  and the door canopy v -10.85..-9.70 sits over the presumed back door. No rear Street View exists (low confidence). Keep it
  plain: one service door under the canopy, maybe a vent grille.
- **Roof:** light tan / weathered membrane with rust stains (top-down), light grey sheet-metal rooftop units, and a
  black cable / pipe across the middle. The sign-band parapet's back face (rear of the navy band) is plain painted
  masonry, seen from 411's and the corner block's windows only.

## Verify (hero.mjs verify → blender/reference/craig_413/hero/verify.json)

- `roof_residual_median_abs` **0.026**, `roof_residual_p95_abs` **0.161**, `cells_model_only_beyond_1m` **0**, bias -0.023.
- `iou_lidar_tolerant` **0.4758**. It misses the gate for the same structural reason as craig_411 / craig_407 / craig_410:
  the check counts every structure within 6 m of the OSM outline, and this is a narrow one-storey party-wall building
  between two taller ones. `src/audit.py` (→ `src/_audit.json`) sorts all 401 lidar-only cells:
  232 are 411 S Craig (way/172662340, N, incl. 16 within 1 m), 56 are the corner block (way/172661493, S), 51 are
  the Joseph Stern Building (way/172661098), 10 are Pepper Space (way/172658860), and 52 are open ground. Of those, 49 are the S Craig
  street trees / wires at u < 0 and 3 (u 35-37, v -9.4..-8.5) are vertical returns on 411's exposed south wall
  behind our rear wall (raw points at v -8.3..-8.5, h 2-7). **0 lidar-only cells fall inside our extent, and 0 are
  model-only. The masked IoU is 1.0.**
- The export pass needs `--accept-iou`, e.g. "lidar-only cells are the attached neighbours 411 S Craig (N) and the
  Forbes/Craig corner block (S), the Joseph Stern Building and Pepper Space behind it, and the S Craig street trees;
  masked IoU 1.0, model-only cells 0 (src/_audit.json)".
- The worst residual cells are within +0.5 m: DSM smear around the rooftop units and the corner block's wall edge.

## Uncertainties

- Height of the sign band's bottom edge and the awning geometry are photo estimates (only the band top is lidar).
- The rear shed's walls and the canopy's supports are not in the lidar (returns > 1.5 m only); there is no rear imagery.
- `M_RTU_1` may be two units; the top-down view is blurry.

## Scripts

- `src/prof.py [res] [U0 U1 V0 V1]`: writes `src/_pts.npy` (u, v, h) and prints the max-h map.
- `src/scan.py u|v lo hi a0 a1 step`: strip scans.
- `src/rtu.py`: rooftop-object clusters.
- `src/massing.py`: builds CRAIG_413_MASSING, runs the verify inline and saves.
- `src/audit.py`: classifies the verify's lidar-only / model-only cells (read-only, never saves).

## Facades (src/facades.py)

Re-runnable. It re-runs massing.py (no verify, no save), rebuilds every child collection of CRAIG_413 except the
massing, writes box UVs, runs the lidar check and saves. Backup of the pre-facade .blend: `src/_pre_facades.blend.bak`.

Sources: Google Street View, Sep 2026, used for reference only (nothing saved or traced). I used three views, all
inside one render-lock session:
- pano ApjC4... on S Craig St opposite 411: heading 95 at vertical fov 70 (the whole front), and heading 110 at vfov 30
  (the storefront close up);
- pano 7nfrLS... (heading 140, from the north).

There is no rear imagery.

**Scale.** In the heading-95 view the band runs from px 655 to px 1095 (f 496 px). That puts the camera 8.2 m out from
the front; the pano's own position gives 7.8 m. Each edge then sits at s = 8.2 (tan a + 0.049), where s is the distance
from the N corner along the front. The close-up agrees within about 0.1 m once its heading is fitted to the band's south
end. Heights: the band top is from the lidar (Z 9.77). The band foot and the awning head use the lidar ledge at h 3.25
(Z 8.69), which matches the photo: the band is 1.07 m tall, with the letters from 0.38 to 0.88 of its height measured
from the top.

**Corrections to the massing notes.** The entrance door is in the middle of the front (s 3.78..4.56, v -12.41..-13.19),
not in the south third. The wide bar front is the north 3.2 m.

**Change to the massing.** `M_Canopy_E` is replaced by `M_Cabinet_E`, a free-standing grey metal box with the same plan
and top (Z 7.52) that runs down to the base. Its flat returns (h 1.98-2.16) sit only about 1.9 m above the yard (terrain
5.56-5.68 there), which is too low for a canopy over a door. The roof, the footprint and the verify numbers are unchanged.

**WEST, the S Craig St front.** Everything is painted dark navy (`MAT_PaintNavy`). The skin is 0.12 m proud of the
massing wall, from the base to the band top, and returns at both ends. North to south:
- s 0..0.45: navy pier.
- s 0.45..3.62: the wide bar front. Its folding windows are open in the pano; they are modelled closed, as four dark
  lights (`MAT_GlassDark`, black frames) over a low navy bulkhead (sill Z 5.28 = sidewalk + 0.45).
- s 3.62..3.74: a slim light grey post (`MAT_TrimWhite`).
- s 3.78..4.56: the entrance (see Entrances).
- s 4.62..5.40: a display window (sill Z 5.30) with two panels on the glass:
  - `SIGN_3`, the "UNION / GRILL" logo etched high on the glass;
  - `SIGN_2`, the "LATE NIGHT / HAPPY HOUR / HALF PRICE" poster.
- s 5.62..7.85: a dark window. **Low confidence**: the cafe umbrella hides it in every view.
- s 7.85..8.17: navy pier.
- The storefront head is at Z 7.75, under the awning.

*Awning* (TRIM_DETAIL, `cm_collide = 0`). A black retractable fabric awning (`MAT_AwningBlack`, new, two-sided) across
the full width. Its head is at Z 8.68 with a roller box; it slopes 1.55 m out to Z 7.72, with a valance down to 7.42
(2.6 m over the sidewalk) and white piping along the front edge. Three folding arms run from wall brackets just above
the storefront head.

*Sign band* (Z 8.70..9.77, the massing `M_SignBand` plus the skin):
- a white line at its foot and a gold line (`MAT_SignGold`, new) near its top;
- `SIGN_1` (navy panel, s 0.30..7.87, Z 8.82..9.40), text `★ UNION ★ GRILL ★`;
- five black gooseneck lamps at s 1.40, 2.85, 4.25, 5.70 and 7.15 (from the pano), each a wall plate, arm, neck and an
  8-sided shade over the letters (Z 9.50..9.70);
- a navy coping cap over the band.

**EAST (rear, Zebina Way yard).** Plain grey painted masonry (`MAT_PaintedMasonry`) up to the rear parapet (Z 9.29),
with a metal coping. It has one grey metal service door with a dark frame, a handle and a lamp over it, set north of
the cabinet. The gabled shed and the cabinet are massing. **Low confidence**: there is no imagery of the rear.

**NORTH / SOUTH.** Both are party walls against 411 and the corner block, so they are hidden and not modelled further.

**ROOFS.**
- `ROOFS`: metal base flashing turned 0.30 m up both party walls (north: band to rear parapet; south: band to the curb),
  and the rear-parapet coping.
- `ROOF_DETAIL` (`cm_collide = 0`):
  - louvre panels on the W faces of the units and top fan grilles;
  - `M_RTU_1` shown as two units side by side (two fans and a seam), as the top-down view suggests;
  - one black cable lying on the membrane from M_RTU_2 south-east to the south party wall (changed in the export pass; see REVIEW.md "Fixes after review").
- I saw no roof hatch, so none is modelled.

### Entrances
| Entrance | Where | Sill | Notes |
|---|---|---|---|
| Union Grill (main, S Craig St sidewalk) | front, s 3.78..4.56 (v -12.41..-13.19), world ~(-263.9, -20.8) | Z 4.755 = max REF_terrain across the door 0.3 m out + 0.02 (sidewalk 4.83 at the N corner, 4.60 at the S corner) | navy panelled door, 0.78 x 2.25 m, with a raised bottom panel, an octagonal glass lite at sill + 1.55 and a gold pull handle. Dark glass transom to Z 7.75. Metal threshold 0.26 m deep on the sidewalk, flush with it (riser <= 0.03 m). The door is nearly flush with the front (0.08 m reveal). Closed, so the player stops at the leaf |
| Rear service door (yard) | E wall, v -9.60..-8.70, world ~(-232.3, -13.9) | Z 5.66 (max terrain across the jambs + 0.01) | grey metal door 0.90 x 2.15 m, metal threshold, lamp over it. **Estimate**: there is no rear imagery |

The folding bar windows (s 0.45..3.62) open onto the sidewalk cafe in summer but are not an entrance.

### Landscape hand-off
- The S Craig St sidewalk in front (DEM 4.83 at the N corner to 4.60 at the S corner), with the street tree at u -3..0,
  v -9..-10 and the lamp post / utility pole at the N end.
- The sidewalk cafe: a black metal railing with flower planter boxes along the kerb, about 2-2.5 m out from the front,
  with tables and dark umbrellas. The parklet beyond it in the parking lane (wooden planter boxes, a railing, a
  yellow-black kerb barrier, orange tables) is street furniture too. Nothing here is modelled.
- The Zebina Way service yard behind (u > 34.4), at terrain 5.5-5.8.

### Sign styles (for the integrate step: data/signs.json is shared, so this lane did not edit it)
The runtime default draws light text with no background. Proposed entries under `heroes.craig_413`:
- `SIGN_1`: `{ "font": "roman", "colour": "#c9a24a", "background": "none", "align": "center", "effect": "raised",
  "tracking": 0.15 }`. Gold serif capitals with stars on the navy band. If the font lacks a ★ glyph, the canvas
  font falls back to a system font for it.
- `SIGN_2`: `{ "font": "sans-bold", "colour": "#f2f2f2", "background": "#1b2440", "align": "center" }`. The
  happy-hour poster.
- `SIGN_3`: `{ "font": "serif", "colour": "#d8d2c0", "background": "none", "align": "center" }`. The etched logo
  on the glass.

### Facade result
- `hero.mjs stats`: ok. 1,094 triangles, 9 materials (`MAT_GlassDark`, `MAT_MullionDark`, `MAT_TrimWhite`,
  `MAT_SignGold` and `MAT_AwningBlack` added to the massing's four), 25 mesh objects, signs SIGN_1..3. Shadow 160 tris,
  collider about 800.
- `hero.mjs verify` (hero/verify.json), unchanged or better than the massing:
  - IoU tolerant 0.4897 (was 0.4758);
  - roof median 0.026, p95 0.161;
  - model-only cells 0.
  The IoU gate still fails for the structural reason above, so the export pass needs `--accept-iou`.
- Renders (EEVEE, inside the lock, absolute `--out`, eye 1.6 m over the DEM), all in `renders/`:
  - `fac_front.png`: the heading-95 Street View spot;
  - `fac_north.png`: the 7nfrLS pano spot, heading 140;
  - `fac_door.png`: the entrance from the sidewalk;
  - `fac_aerial.png`: SW oblique;
  - `fac_rear.png`: from the yard.
  The front's proportions match the pano: band, awning, bar front, post, door, display window, lamps.
