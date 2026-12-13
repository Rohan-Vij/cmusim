# 411 South Craig Street (`craig_411`, OSM way/172662340): massing notes

This is private retail, **NOT CMU** (`cmu:false`). It is a two-storey buff-brick commercial row building on the
**east side of S Craig St**, between Forbes Ave and the 300 block. OSM tags: `building:levels=2`, address 411 South
Craig Street, no name.

**Tenant.** Street View (Sep 2026) and Google's roof label both show **Grapow (Asian Street Food)** on the ground floor.
The sign reads "GRAPOW" with "Asian Street Food" under it. **Upper floor: Phantom of the Attic Comics** (corrected after review). A lit
"PHANTOM OF THE ATTIC" box sign hangs inside the entrance passage (pano ApjC4..., heading 62, fov 25), and the shop's
listings give 411 S Craig St, 2nd floor, with no ground-floor storefront. It is reached by a stair door at the back of the
passage. (Phantom of the Attic *Games* is a separate shop across the street in the `craig_410` block.)

**Neighbours:**
- **North:** 407 S Craig (way/44157443, hero `craig_407`, CMU, white-painted). Our north wall is 407's south wall line
  (v = -1.25 in the shared grid). 407's coping is 0.8 m higher than our roof.
- **South:** Union Grill (way/172662341). Along our whole south wall its roof is one storey (h 3.5, Z ~8.9), so our
  south wall shows from Z ~8.9 up to the roof along its full 37 m length.
- **East (rear):** an open service yard / car park off Zebina Way and Flossie Way.

Sources: USGS 3DEP 2024 lidar (ref.json); Google Street View Sep 2026 from the 404 / 410 S Craig sidewalk, headings 90
and 120; Google Maps top-down and a 3D oblique from the east (heading 280). I found no architect, date or published
drawings. The style (bracketed sheet-metal cornice with a pediment, corbelled brick) suggests c. 1900-1925.

## Frames

- Grid G is **the same grid as craig_407**: origin O = (-266.0, -8.75), rotated TH = 5.0 deg.
  u = dx cos + dy sin (+u = east, away from the street); v = -dx sin + dy cos (+v = north).
  **The front (S Craig St) is the WEST face, at u = 1.00.** Heights: h = Z - 5.44 (Z = NAVD88 - 272).
- The model follows the lidar: **u 1.00..38.25, v from south_v(u) = -8.62 + 0.011 u up to -1.25** (front 7.36 m wide,
  rear 6.96 m; 37.25 m deep). OSM (u 0.45..37.4, v -7.3..0) is 1.3 m too far north on the south side, 1.25 m into
  407 on the north side, and 0.9 m short at the rear.
- World corners: SW (-264.25, -17.24), SE (-227.18, -13.58), NE (-227.79, -6.66), NW (-264.89, -9.91). NW and NE lie on
  407's SW → SE wall line.
- Ground: the S Craig St sidewalk (DEM 1 m outside the W face) falls from **5.11 at the north end to 4.81 at the
  south**. The lowest ring cell is 4.79, so the model base is Z 4.49.

## Massing (src/massing.py, collection CRAIG_411_MASSING)

| Object | Extent (G) | Z | Notes |
|---|---|---|---|
| `M_Main` | u 1.00..38.25, v south_v..-1.25 | base 4.49, roof 12.89..13.08 | walls straight up to the roof plane h = 7.674 - 0.00179 u + 0.02522 v (median abs res 0.026 m over 1,769 returns). The roof drains south: Z ~12.89 at the S wall, 13.08 at the N wall. Materials: `MAT_BrickBuff` walls, `MAT_RoofMembraneDark` roof |
| `M_Parapet_W` | u 1.02..1.47, full width | top **13.14** (h 7.70) | brick parapet over the street cornice |
| `M_Pier_S`, `M_Pier_N` | u 1.02..1.62; v -8.61..-8.10 / -2.45..-1.25 | 13.34 / 13.39 | the end piers / cornice end blocks (lidar max 7.91 / 7.97) |
| `M_Pediment` | u 1.02..1.62, v -7.40..-2.80 | eaves 13.06, **peak 13.64** at v -5.10 | the central triangular pediment (`MAT_CorniceGrey`). Profile maxima: 7.57 → 7.81 → 8.11 (v -5.25) → 7.81 → 7.5 |
| `M_RTU_SE` | u 34.25..37.00, v -7.50..-5.25 | top 14.65 | rear HVAC unit (dh 1.76) |
| `M_RTU_NE` | u 34.50..36.50, v -4.75..-2.00 | 14.68 | rear HVAC unit (dh 1.71) |
| `M_RTU_Mid` | u 31.75..33.75, v -5.25..-3.50 | 14.90 | the long box in the top-down view (dh 1.95; p90 2.18) |
| `M_Duct` | u 16.00..16.70, v -5.30..-1.75 | 14.10 | N-S duct / exhaust run beside the first fan. Its returns are sparse (+1.02..1.25), so it may be a pipe on supports rather than a solid box |
| `M_Fan_1..5` | v -3.80..-2.70 (Fan_5 -3.95..-2.45); centres u 14.75, 17.75, 20.75, 23.5, 26.75 | 13.21..13.41 | the row of teal curb-mounted exhaust fans along the north half of the roof (top-down). Lidar shows +0.1..0.25, and +0.4 for Fan_5 |

Triangles: **172** (shadow 172, collider 172). `hero.mjs stats` is ok.

Not modelled in the massing: the street tree in front (v -4.5..-1.75, canopy h 6-7 over the sidewalk), the larger tree
at the SW corner (h 11-13.6 at u < 0, v -8.5), the low returns 3.5-4.7 m up at u -3..0, v -7.5..-5.5 (probably
the Grapow sign / awning / signal), and 407's coping (v > -1.5).

## Elevations (for the facade pass)

- **West, the S Craig St front (u 1.00, 7.36 m wide, v -8.61..-1.25).** Two storeys, from the Sep 2026 Street View:
  - **Cornice / parapet:** a grey-blue painted sheet-metal cornice with closely spaced **brackets / modillions**
    runs the full width just below the roof line (about Z 12.3..13.0). It projects about 0.4-0.6 m: the lidar front
    edge reads u 0.64..0.9 in the middle, and DSM cells at u ~0 stick out past the wall. A **triangular pediment** with
    a raking cornice and a plain tympanum sits on the centre line (v -7.4..-2.8, peak 13.64). Buff brick parapet with
    end piers above. Below the cornice is a **corbelled / dentilled brick band**.
  - **Second floor:** buff brick with tall 1-over-1 sash windows (about 1.3 m wide x 1.9 m tall) with stone sills and
    lintels. Two are clearly visible: one under the pediment (centre v ~-4.9) and one south of it (v ~-7.2). A tree
    hides the north third, which probably has a third window at v ~-2.6, giving a symmetric three-bay front.
    **Unconfirmed.** Upper floor level about Z 9.4 (sill ~10.2, head ~12.1).
  - **Ground floor:** a white-painted storefront surround and fascia (the sign band, about Z 8.4..9.3) carrying the
    "GRAPOW / Asian Street Food" sign panel (`SIGN_1`, text `GRAPOW\n^^Asian Street Food`; the logo has a little
    cartoon above the "A"). Below it, in the south ~4.5 m: a **three-light storefront window** over a painted
    **mural bulkhead** (noodles and eggs on orange-yellow, about 0.9 m tall). "411" is lettered at the left jamb. The
    north ~2.5 m is a **recessed, open entrance passage**, dark, with the door set back inside and a menu board. A
    buff brick pier separates it from 407's white front. Sidewalk at the door ~5.05.
- **South (party wall above Union Grill, v ~-8.6..-8.2).** It shows above Union Grill's one-storey roof (Z ~8.9) along
  the whole length up to Z ~12.9. In the 3D oblique it reads as plain grey / dull stucco or painted brick with no
  openings. Use plain painted masonry (no windows).
- **East (rear, u 38.25, 7 m wide).** Plain dark-grey painted masonry facing the service yard / car park. The oblique
  shows a utilitarian wall: probably a back door at grade and maybe a small window or two upstairs. Low confidence,
  so keep it plain with one service door.
- **North:** fully party wall against 407 (not visible).
- **Roof:** dark membrane (`MAT_RoofMembraneDark`), the fans / duct / three units above. In the top-down view the units
  are light grey sheet metal and the fans teal-grey.

## Verify (hero.mjs verify, blender/reference/craig_411/hero/verify.json)

- `roof_residual_median_abs` **0.063**, `roof_residual_p95_abs` **0.526**, `cells_model_only_beyond_1m` **0**, bias -0.057.
- `iou_lidar_tolerant` **0.4514**. This misses the gate for a structural reason. The check counts every structure
  within 6 m of the OSM outline, and this is a party-wall row building. `src/audit.py` (→ `src/_audit.json`) sorts all
  446 lidar-only cells as follows: 245 are 407 S Craig (way/44157443, N), 123 are Union Grill (way/172662341, S), and
  78 are open ground: the S Craig street trees / cornice-awning smear at u ≤ 0, the yard at u 39-40, and Union Grill's
  rear unit at u 34-35, v -13..-9. **0 lidar-only cells fall inside our extent, and 0 are model-only. The masked IoU is
  1.0.** The export pass needs `--accept-iou`, with a reason like "lidar-only cells are the attached neighbours 407 S
  Craig (N) and Union Grill (S) and the S Craig street trees; masked IoU 1.0, model-only cells 0 (src/_audit.json)".
  craig_407, craig_410, craig_414 and craig_418 have the same waiver.
- The worst residual cells (-249..-250, -9..-12; +0.5..0.9) are DSM smear around the duct at u 16-17 and the fan row.
  The fans are low and their returns are sparse.

## Scripts

- `src/prof.py [res]`: writes `src/_pts.npy` (u, v, h) and prints the max-h map.
- `src/massing.py`: builds CRAIG_411_MASSING, runs the verify inline and saves.
- `src/audit.py`: classifies the verify's lidar-only / model-only cells (read-only).

## Facades (src/facades.py)

Sources: Google Street View, Sep 2026, used for reference only (nothing saved or traced):
- the west-kerb pano opposite the building (ApjC4..., heading 85 at fov 75, and heading 78 at fov 45, pitch 4, near
  frontal);
- the pano at 416 S Craig (heading 45), which shows the south party wall, its mural, the SW chimney pier and the
  cornice return.

There is no rear pano (Zebina Way / the yard has no imagery), so the rear is an estimate.

Scale: the front fills 467 px in the wide view and 700 px in the narrow one, against the lidar's 7.36 m (63.5 and
95 px/m). Heights come from a linear fit between the sidewalk (4.95) and the cornice crown (12.85). The crown height
is the pediment peak (lidar 13.64) minus the pediment's 0.72 m height in the photo. With that fit the parapet lands
on the lidar's 13.14.

**Changes to the massing** (made by facades.py after it re-runs massing.py):
- M_Main is split into two parts so that the entrance passage is open and walkable:
  - `M_Base`: an L-shape from the base up to the passage soffit (Z 8.55);
  - `M_Main`: the full footprint from Z 8.55 up to the roof plane.
- `M_Pediment` is rebuilt to the photo width of 3.6 m (v -6.90..-3.30, was 4.6 m). Its eaves are at 13.00, its peak
  at 13.64, and it sits on the crown at 12.85 with its face 0.18 m proud of the wall. It still fits the lidar profile:
  7.79 / 7.72 at v -6.25 / -3.75, against 7.81 / 7.81 in the lidar.
- The roof, footprint and verify are unchanged: IoU tolerant 0.460 (was 0.451), median 0.068 (was 0.063), p95 0.526,
  model-only cells 0.

**Tenant correction.** Street View confirms Grapow (Asian Street Food) on the ground floor. The upper floor is Phantom of
the Attic Comics (see Tenant; corrected after review, the earlier "no comics shop" was wrong).

**WEST front.** Positions are s = distance from the N corner = -1.25 - v; heights are world Z.

*Upper storey:*
- Three bays. Single-pane windows (white frames, no meeting rail; modern replacements) with stone sills and flat brick
  heads (no stone lintels), 1.20 x 1.65 m (Z 9.85..11.50),
  centred at s 1.50, 3.85 and 6.20. The north window is behind the tree, but its frame shows through the leaves on
  the symmetric axis, so the bay count is now taken as three.
- A dark grey belt course at Z 9.55..9.72.
- A stepped brick corbel band (Z 11.90..12.20) with four pendant brick drops on the piers (s 0.60, 2.70, 5.00, 6.95,
  Z 11.50..11.90).

*Cornice, pediment and parapet:*
- A grey sheet-metal cornice: frieze board 12.33..12.55, 17 modillions, end consoles, and a crown from 12.62 to 12.85
  that projects 0.45 m past the wall. It returns 0.55 m along the south side over Union Grill.
- The pediment has raking cornices, a bed moulding and a semicircular fan ornament on the tympanum.
- Buff brick parapet to 13.14 with a stone coping. The end piers are clad in brick above it and capped in stone
  (lidar tops 13.34 / 13.39).

*Ground floor:*
- s 0..0.20: a brick pier.
- s 0.20..2.84: the open entrance passage (see Entrances).
- s 2.84..7.05: the Grapow shop front:
  - a white surround and fascia (Z 8.10..9.55);
  - `SIGN_1`, a white panel with a green border reading `GRAPOW\n^^ASIAN STREET FOOD`;
  - a three-light dark window (mullions at s 4.32 and 5.42, Z 6.55..8.10);
  - a dark sill (6.45..6.55) over the orange noodle-mural bulkhead (`MAT_MuralOrange`);
  - `SIGN_2`, the green "ASIAN STREET FOOD" tag at the bottom right of the mural;
  - `SIGN_3`, "411" lettered on the left jamb.
- s 7.05..7.36: a buff brick pier, full height.
- The white fascia also runs over the passage (8.55..9.55).

**SOUTH (party wall above Union Grill).** The massing face is buff brick. `SIGN_4` is a white mural panel (peace sign,
heart and red figures; it is an image, so the text is a `(...)` note that is not drawn) at s 0.75..4.30 behind the
front, Z 9.4..12.3. The roof edge has metal flashing.

**EAST (rear).** Dark grey painted masonry (`MAT_PaintedMasonry`) with one dark service door (s 2.60..3.60 from the S
corner, sill = max terrain across the jambs + 0.01 = Z 5.852), a lamp over it. The skin top follows the roof fall
(ZR + 0.10) and the metal cap sits on the membrane (ZR - 0.03..+0.12) like the S flashing. Low confidence: no imagery.

**NORTH.** All party wall against 407, not modelled further.

**ROOF.** Flashing on the S / E edges, mushroom hoods on the five curb fans, louvre panels and top grilles on the
three units, and supports under the duct. I saw no roof hatch, so none is modelled.

### Entrances
| Entrance | Where | Sill | Notes |
|---|---|---|---|
| Grapow (main, S Craig St sidewalk) | open passage s 0.20..2.84 (v -1.45..-4.09), u 1.00..4.00, world ~(-264.7..-261.9, -10.3..-12.9). The entrance is on the passage's **south side wall** (Street View pano 7nfrLS..., heading 130): a dark-framed storefront u 1.15..3.85 up to Z 7.7, the glazed door (transom over, head 7.25) at the east end u 2.88..3.78, fixed glass over a 0.75 m orange mural bulkhead to the west | passage floor = a plane fitted to the terrain and lifted to >= terrain + 0.01 everywhere (corners NW 5.114, NE 5.175, SE 5.076, SW 5.015; riser at the front edge <= 0.05 m). Door sill = floor at the higher jamb + 0.01, stone threshold under it | dark grey passage walls, light (`MAT_TrimWhite`) soffit at Z 8.55 with a soffit light. The street shop window has no door. The passage depth (3 m) is estimated |
| Phantom of the Attic Comics (2nd floor) | back wall of the passage (u 4.00), s 0.25..1.25 from its N end (v -1.50..-2.50) | floor + 0.01 at the higher jamb, stone threshold | plain dark stair door 1.0 x 2.2 m in a grey metal frame. `SIGN_5` ("PHANTOM / OF THE / ATTIC", lit box sign 0.8 x 1.1 m, Z 5.75..6.85, 0.10 m deep) on the passage north wall at u 3.05..3.85. **Estimate**: door position and finish are not visible in any pano |
| Rear service door (yard) | E wall, s 2.60..3.60 from the S corner (v ~-5.5..-4.6), world ~(-227.4, -12.0) | Z 5.852 (max terrain across the jambs + 0.01) | solid dark door with a stone threshold. Estimated (no imagery) |

### Landscape hand-off
- The S Craig St sidewalk in front of the building (DEM 5.06 at the N corner to 4.81 at the S corner), with the
  street tree at v -4.5..-1.75 and the larger tree at the SW corner. The lamp post, parking sign, newspaper box and
  A-frame boards in front of the shop are street furniture.
- The service yard / car park behind (u > 38.25).

### Sign styles (for the integrate step: data/signs.json is shared, so this lane did not edit it)
The runtime default draws light text (#f2f2f2) with no background, which would not show on the white panels. Proposed
entries under `heroes.craig_411`:
- `SIGN_1`: `{ "font": "sans-bold", "colour": "#2f7d3c", "background": "none", "align": "center" }`. Green
  letters on the white fascia panel (Street View Sep 2026).
- `SIGN_2`: `{ "font": "sans-bold", "colour": "#ffffff", "background": "none", "align": "center" }`. White
  letters on the green tag.
- `SIGN_3`: `{ "font": "sans", "colour": "#c0392b", "background": "none", "align": "center" }`. Red / orange
  "411" on the white jamb.
- `SIGN_4`: a note only, so it is not drawn.
- `SIGN_5`: `{ "font": "sans-bold", "colour": "#c0392b", "background": "#f3e7c4", "align": "center", "glow": true }`.
  Red letters on the cream lit box sign for Phantom of the Attic Comics in the passage.

### Facade result
- `hero.mjs stats`: ok. 1,364 triangles, 12 materials, 33 mesh objects. Shadow 200 tris, collider 879.
- `hero.mjs verify`: IoU tolerant 0.460 (gate missed, same waiver as the massing), roof median 0.068, p95 0.526,
  model-only cells 0.
- Renders: `renders/fac_front.png` (frontal, eye 1.6 m over the west kerb at the Street View spot), `fac_sw.png` (from
  416 S Craig), `fac_nw.png`, `fac_passage.png` and `fac_roof.png`. All are EEVEE, rendered inside the lock with
  absolute `--out` paths (a relative path silently writes nothing).
- Backup of the pre-facade .blend: `src/_pre_facades.blend.bak`.
