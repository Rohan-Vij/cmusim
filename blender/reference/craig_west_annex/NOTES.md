# 214 S Craig St (former KBox): massing notes for the facade pass

OSM way/543159677 (`building=yes`, no name or address in OSM). Slug `craig_west_annex`, collection `CRAIG_WEST_ANNEX`.
The workflow called it the "building on the west side of S Craig St between Craig Hall and 300 S Craig". **It is a
separate building**, not part of Craig Hall (way/154387896, 3.5-6.5 m to the north across a service gap), 300 S Craig
(way/34262288, south of Winthrop St) or the Mellon Institute.

**What it is:** a 2.5-storey wood-frame house at the **NW corner of S Craig St and Winthrop St**, 214 S Craig St. It is
clad in dark weathered cedar shakes over a rusticated grey stone foundation, with white trim. From Sep 2012 to July 2024
it housed **KBox**, Pittsburgh's first Asian-style karaoke venue. The faded red "KBOX" letters are still on the front. The
owner's redevelopment plan (2024 zoning hearing: replace the wood building with a two-storey restaurant and turn the
house behind it, way/543159675, into apartments) had not started by the **Sep 2026** Street View, where the house still
stands, closed, with ivy on the front. Model it as it stands. **Not CMU: the manifest needs `cmu:false`.**
Suggested display name: `214 S. Craig St. (former KBox)`.

Sources (go in the manifest):
- https://pennsylvasia.com/2024/07/oaklands-kbox-areas-first-asian-karaoke.html (closure, opening Sep 16 2012, building long in disrepair)
- https://pennsylvasia.com/2024/06/newest-big-plans-for-kbox-site.html (redevelopment plans for the site and the house behind it)
- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024, QL1)

The visual reference was Google Street View on S Craig St (Sep 2026), a user photosphere at Winthrop St / S Craig St
(Mar-Apr 2024) and Google top-down imagery. Nothing was saved or traced.

Scripts (all re-runnable):
- `src/massing.py` rebuilds `CRAIG_WEST_ANNEX_MASSING`, runs the lidar check and saves the file.
- `src/_q.py [TH]` builds the rotated point grid, writes `src/_pts.npy` = (u, v, z) and prints a max-z map.
- `src/_planes.py [u0 u1 v0 v1 z0 z1]` fits RANSAC roof planes.
- `src/roofcheck.py` (Blender) gives point-based roof residuals per part.
- `src/lidar_only.py` replicates verify's lidar-only cells offline and classifies each one; it writes `src/_lidar_only.json`.

## Frame

Grid G is rotated **5.3 deg** CCW (the OSM long edges) about O = (-302, 101), so `u = dx cos + dy sin` and
`v = -dx sin + dy cos`. `G(u, v)` in massing.py converts to world xy.
- +u = east = **S Craig St front** (raised wooden deck, front door).
- -v = south = **Winthrop St** side. The S wall stands right at the back of the Winthrop sidewalk.
- -u = west = a gravel side yard (a car parks there) about 10 m wide, then the shingled 2.5-storey house way/543159675.
- +v = north = a gap of about 6.5 m to Craig Hall (grey brick terrace wall and railing), with shrubs and a large tree.

The OSM outline (u -7.65..6.18, v -4.67..5.19) sits about **1 m north** of the lidar house. Its S edge is 1.2 m inside
the lidar S eave (v -5.95), and its N edge is 0.7 m beyond the N eave (v 4.52). The lidar wins.

## Ground (DEM, z = NAVD88 - 272)

| where | z |
|---|---|
| S Craig St sidewalk at the front door (u 8, v 0) | **5.98** |
| SE corner sidewalk (u 7, v -7) | 5.88 |
| Winthrop St sidewalk: mid (u 0) / SW (u -8) | 6.00 / 6.28 |
| N gap: east / west end | 6.14 / 6.72 |
| W side yard (u -10, v 0) | 6.62 |

Massing base is z 5.41, 0.5 m below the lowest DEM cell near the house.

## Plan lines and levels (lidar)

| part | u west..east | v south..north | levels |
|---|---|---|---|
| main walls `M_Main_Walls` | -4.25 .. 5.85 | -5.65 .. 4.22 | to 12.84 (under the soffit) |
| main hip eaves `M_Main_Roof` | -4.55 .. 6.24 | -5.95 .. 4.52 | eaves **13.0** (fascia 12.82-13.0); four slopes of 40-43 deg; flat **top deck 16.0** over u -1.01..2.82, v -2.61..1.27 |
| front (E) cross gable `M_FrontGable` | face at u **6.0**, runs W to 2.5 (buried) | eaves v -1.64 / 4.44 | ridge E-W at v **1.40**, z **15.80**, 42.7 deg |
| S cross gable `M_SouthGable` | eaves u -2.70 / 2.80 | face at v **-5.70**, runs N to -2.2 (buried) | ridge N-S at u **0.05**, z **15.75**, 45 deg |
| rear (W) wing walls `M_RearWing_Walls` | -8.15 .. -4.10 | -5.65 .. 3.75 | to 10.54 |
| rear wing roof `M_RearWing_Roof` | gable end W at u -8.35 | eaves v -5.88 / 3.98 | ridge E-W at v **-0.95**, z **13.45**, eaves **10.70**, 29 deg |
| chimney `M_Chimney_N` | 3.45 .. 4.15 | 3.30 .. 4.20 | top **16.35** (red brick) |
| front deck `M_FrontDeck` | 5.80 .. 7.65 | -3.10 .. 2.40 | deck top **7.50**, about 1.5 m above the Craig St sidewalk |

Plane fits (`_planes.py`): N slope `z = 17.171 - 0.9223 v` (208 inliers), S `z = 18.409 + 0.9235 v` (82), W
`z = 16.864 + 0.8494 u` (126), E `z = 18.475 - 0.8778 u` (123), top deck `z = 16.006` (106). The rear wing rises from
10.74 (v -5.8) to 13.44 (v -0.8) and falls again to 12.79 (v +0.2).

Storeys (EST): the main floor is at about **7.5**, level with the deck. The second floor is at about 10.4. The eaves
(13.0) sit just above the second-floor window heads. The attic sits in the hip and the two cross gables. The stone
foundation shows about 1.2-1.5 m above grade on S Craig St and Winthrop St.

## Elevations (Street View; for the facade pass)

- **E front (S Craig St), `FACADE_E`:** the front gable takes up the N two-thirds of the front (v -1.6..4.4), with
  shingle up to the peak. The ground floor has the **front door** (white-framed glazed door, about v 0.3-1.3) over the
  deck, with a window N of it. Faded red **"KBOX"** letters (`SIGN_1`, text `KBOX`, the lettering is still legible) run
  across the front at about z 9.3-9.9, above the door. The second floor has two windows: a tall narrow white panel to the S
  and a wider double window with white curtains to the N. A small attic window sits in the gable. The S third of the front
  (v -5.65..-1.6) sits under the hip eave and has one window per floor. Ivy covers the N part of the ground floor and the
  NE corner. The **wooden deck** spans the front with a white-painted / weathered railing. **Steps down at its S end**
  reach the S Craig St sidewalk near the Winthrop corner. A menu board and flyers hang on the railing. White trim
  frames every opening.
- **S (Winthrop St), `FACADE_S`:** the S cross gable (u -2.7..2.8) has a pair of second-floor windows and an attic
  window in the gable. The hip parts either side have one window per floor. The **rusticated grey stone foundation** shows
  along the sidewalk, and the wall stands right at the back of the sidewalk. The rear wing's S wall (u -8.15..-4.1) is
  shingle over the stone base and has a **boarded window**. Its eave is low (10.7).
- **W (side yard), `FACADE_W`:** the rear wing's gable end (shingle) faces the gravel yard. Above it, the main house's W hip
  slope has one small window in the wall below the eave (photosphere). Detail is not clear.
- **N (gap to Craig Hall), `FACADE_N`:** not seen; ivy and a tree cover it. Use the same shingle with a few windows.
  The chimney rises from the N slope just behind the front gable.
- **Roofs:** dark grey asphalt shingle (`MAT_RoofShingleDark`) on every slope, with white fascia and boxed soffits. The
  flat top deck is assumed to be a dark membrane, since it is not visible from the street.

Materials set by the massing: `MAT_WoodShingleBrown` (cedar shakes, new name), `MAT_RoofShingleDark` (= craig_404),
`MAT_RoofMembraneDark`, `MAT_TrimWhite`, `MAT_BrickRed` (chimney), `MAT_WoodDeck` (= craig_211 porches). The facade pass
should add `MAT_Stone` (the rusticated foundation, about 1.2-1.5 m) and glass with `Glass` in its name.

## Lidar check

`node scripts/hero.mjs verify craig_west_annex --accept-iou "<reason>"` gives `ok: false`, because the
**roof-residual gate misses on tree canopy**:
- `cells_compared` is **3**. Most of the OSM ring lies within 1.5 m of its edge or on 40-deg hip slopes, which verify's
  flat-3x3 filter drops. Two of the 3 cells are tree canopy over the W side of the house. At (-307, 104) the model is 11.0
  and the DSM 27.29, with no point below 15.6. At (-305, 104) the model is 14.16 and the DSM 26.62, but the lowest return
  is 14.03, which matches the model. The third cell is the top deck: (-299, 99), model 16.0, DSM 15.85. So
  `roof_residual_median_abs` comes out at 12.461 and `p95` at 16.294, which says nothing about the roof.
- **Point-based roof check** (`src/roofcheck.py`, every return within 1.5 m of the model surface, 1106 returns):
  median |r| **0.101**, p95 |r| 0.540, bias -0.016. By part (median |r| / p90): hips 0.112 / 0.513, top deck
  0.090 / 0.210, front gable 0.059 / 0.135, S gable 0.131 / 0.339, rear wing 0.121 / 0.185. The hip p90 comes from
  eave and wall-face returns and from branches just above the slopes.
- `iou_lidar_tolerant` is **0.6751**, waived with `--accept-iou`. `cells_model_only_beyond_1m` is **0**, and `iou_osm` is
  0.778 because OSM is offset 1 m north. `src/lidar_only.py` reproduces all 90 lidar-only cells:
  - 75 are trees: the large crown over the NW of the house and the W yard (z up to 28), plus street trees.
  - 5 are inside Craig Hall.
  - 8 are DSM smear cells with no returns of their own (the W yard, the N gap).
  - 2 are "other": a branch at (-315, 108) z 16.8, and (-297, 110) z 14-15 in the N gap next to Craig Hall's terrace.
- **The export pass cannot pass `hero.py verify` as the kit stands.** `--accept-iou` waives only the IoU gate, and the
  roof gate fails on canopy cells. The orchestrator has to decide whether to add a roof-residual waiver (the same kind of
  evidence as above) or to use another route. Raising the model into the canopy would be wrong.

Triangles (`hero.mjs stats`): **116** visual. SHADOW and COLLIDER are 116 each. Budgets ok.

## Uncertainties

- **Rear wing, north half.** A dense tree crown covers u -9..-4, v 0.5..4.5, with no returns below 13.8. The wing is
  modelled as deep as the main house, with a symmetric E-W gable (N eave v 3.98, the mirror of the measured S slope).
  The OSM footprint, which comes from the city footprint import, also covers this area. Whether it is one wing or a
  shorter wing plus a porch or yard is not confirmed.
- The flat top of the hip roof (16.0) is measured but not seen from the street. Its covering is assumed.
- The front-gable face is placed at u 6.0, 0.15 m proud of the wall below (5.85), from the lidar rake edge (6.0-6.1).
  The real gable may be flush.
- Floor levels and window positions are estimated from Street View, not measured.
- Not modelled, and not part of this building:
  - the 0.7 m wide strip of returns at **z 11.6** that runs E-W at v 6.5-7.2 (x -314..-298) in the gap toward Craig Hall,
    with returns at 8-9.7 between it and the house's N wall. Craig Hall's NOTES called it "the neighbour's lean-to"; it is
    probably the Craig Hall terrace rail or a utility line. Check from the N gap before modelling any of it.
  - the car in the W side yard (z 8.3 at u -12..-10.5).
  - the trees.

## Facades

`src/facades.py` re-runs `massing.py`, rebuilds `CRAIG_WEST_ANNEX_FACADE_E/S/W/N`, `_ENTRY`, `_ROOFS`, `_TRIM_DETAIL` and
`_SIGN_DETAIL`, adds box UVs, runs the lidar check and saves. Every wall gets a skin proud of the massing face (cedar
shakes over a grey fieldstone foundation to z 7.25), with openings recessed back to the glass. The massing stays the
shadow source and the lidar fit does not change.

Views used (reference only; nothing was saved or traced; positions were scaled off lidar-measured edges, +-0.15 m):
- A: Street View Sep 2026, pano 40.4459835,-79.9488494 (S Craig St), headings 258-265. The whole front.
- B: Street View Sep 2026, pano 40.4458427,-79.9488307 (Craig / Winthrop corner), heading 250. The SE corner.
- C: Street View May 2008, pano 40.4458334,-79.9489299, heading 300. The deck stair.
- D: user photosphere Mar-Apr 2024 at 40.4458025,-79.9490992 (Winthrop St), headings 355 / 40. The S face and rear wing.
- E: Street View Sep 2026, pano 40.446074,-79.9488602 (N of the house), heading 225. The ivy and the N face.

### Massing changes made in this pass (`src/massing.py`, backup `src/massing_prefacades.py.bak`)
- The main hip eave no longer runs across the two cross gables or the two wall dormers. It is notched back to the gable
  face (front u 6.0, S v -5.70) and to the dormer faces (front u 5.86, S v -5.70). The main roof is now built from
  convex, explicitly oriented pieces with a flat soffit. A notched ngon had triangulated into a sliver across the front
  gable. With the old eave the 2nd-floor window heads (13.4-13.5) were cut by the fascia.
- `MAT_RoofMembraneDark` is dropped (8-material budget). The unseen top deck now uses `MAT_RoofShingleDark`.

### What is modelled
- **E front, S part** (v -5.65..-1.64): the tall white-framed stack (ground window 8.25-10.0, white panel, 2nd-floor
  window 11.5-13.5, glass v -3.85..-2.85). It rises into a **shed wall dormer** (roof 13.80 at the fascia rising into
  the hip; lidar +0.45 m over the slope at u 5.6-6.2, top 13.97). Tan corner boards are at the SE corner and at the bay.
- **E front, gable bay** (v -1.64..4.22): the skin is at u 6.10, matching the lidar rake (6.0-6.12). Here are:
  - the door: a narrow red leaf and a white glazed leaf in a white frame, v -1.50..-0.12, sill 7.50;
  - `SIGN_1` "KBOX" (dark box, v -1.58..0.30, z 10.35-11.25);
  - `SIGN_2` "214", the house number by the door, under a small red plate;
  - the big ground window (v 0.40..1.98, 8.10-10.10), the white-painted panel, and the curtained 2-light window
    (11.55-13.45);
  - ivy over the N third that wraps the NE corner (`MAT_Ivy`, no collision).
- **S face (Winthrop St):**
  - a small window W of the S gable (u -3.75..-3.15) and an attic window in the gable, left of the ridge;
  - a stack E of the ridge (u 0.30..1.10);
  - a **gable wall dormer** at u 3.35-4.40 (apex 14.60, eaves 14.02; lidar 14.1-14.6) over a narrow stack
    (u 3.56..4.19);
  - a dark basement opening in the stone base (u 0.35..1.0);
  - on the rear wing, a boarded window (u -6.05..-5.15, 8.45-10.15) over a low base.
- **W:** the rear-wing gable end. Its openings are ASSUMED (tree). The main W wall shows above the rear-wing roof.
- **N:** ivy on the E 2.7 m. A 2nd-floor and a ground-floor window W of the chimney with a white hood (E). The windows
  further W and on the rear wing are ASSUMED.
- **Roofs:**
  - white rake boards with a shingle overhang on all three gables;
  - the chimney cap courses;
  - both dormers (shingle roof, shake cheeks, white fascia / rakes).
- Materials (8): `MAT_WoodShingleBrown`, `MAT_RoofShingleDark`, `MAT_TrimWhite`, `MAT_BrickRed` (chimney, red door
  leaf, plate), `MAT_WoodDeck` (deck, stair, rails, tan corner boards, drip board, board-up), `MAT_Glass`,
  `MAT_Fieldstone` (= boss_house), `MAT_Ivy` (= winthrop_aux).

### Entrances
| entrance | where | sill | approach |
|---|---|---|---|
| main door (former KBox) | E front on the deck, v -1.50..-0.12, face u 6.10 (world about (-296.0, 100.8)) | 7.50 (deck) | the deck stair at the deck's S end, u 5.97..7.30, from v -3.10 down to v -5.26: 9 risers of 0.176 m, run 0.27, down to the S Craig St walk at 5.92 (world about (-294.9, 96.4)). Railing on the deck's E / N / S edges and the stair's E side (`cm_collide = 0`) |
| basement opening | S face at the Winthrop walk, u 0.35..1.0 (world about (-300.8, 95.3)) | grade (about 6.0) | straight off the Winthrop St sidewalk; dark / closed |
No other public entrance was seen. The W side yard has no door visible, because a tree blocks the view.

### Landscape hand-off
- The clipped hedge along the front of the deck, about u 7.7-8.6, v -3.1..2.4 (A).
- The ivy ground cover and shrubs at the NE corner and in front of the bay's N end, u 6.1-8.5, v 2.4-5 (A, E).
- The planter with flowers on the Craig St walk N of the house, about u 9-10, v 4-6 (A, E). It is the city's / Craig Hall's.
- The gravel side yard W of the rear wing (car parking), u -18..-8.4.
- The Winthrop St sidewalk at the S wall, and the stair landing on the S Craig St walk.
- The white utility cabinet under the menu board is modelled (ENTRY, u 7.65-7.95, v 0.25-1.0).

### Sign style (for the integrator; `data/signs.json` is shared, so this lane did not edit it)
`craig_west_annex` / `SIGN_1` "KBOX": faded red block letters (about #b8323a, font `block` or `sans-bold`, background
none; the panel itself is the dark box). `SIGN_2` "214": white numerals on a small dark plate (A: the plate above it is
red).

### Lidar after the facade pass
`hero.mjs verify` gives the same result as the massing pass: the roof-residual gate fails on canopy (3 cells, median
12.461). `iou_lidar_tolerant` is 0.6763 (was 0.6751), `cells_model_only_beyond_1m` is 0 and `iou_osm` is 0.768. The
point check (`src/roofcheck.py`, 1114 returns) gives median |r| **0.099** m (was 0.101), p95 **0.461** (was 0.540) and
bias -0.020. The dormers took out part of the hip p95. By part: hips 0.107, deck 0.090, front gable 0.059, rear 0.122,
S gable 0.131.

Triangles (`hero.mjs stats`): **2952** visual, SHADOW 177, COLLIDER 2453, 8 materials. Budgets ok.

Check renders (WORKBENCH, eye 1.6 m above the walk): `renders/facades/A_craig_front.png`, `B_se_corner.png`,
`D_winthrop_s.png` and `E_north.png`.

### Facade uncertainties
- On the S face, where exactly the stacks sit (D is a wide-angle photosphere taken 6 m from the wall). The SE stack
  and the gable dormer follow the lidar bump. The stack E of the ridge and the attic window follow D.
- The small N-side structure. In A / E there is a white-trimmed window with a trim "roof" just beyond the NE corner.
  It is modelled as a ground-floor window with a hood on the N wall, not as a lean-to: the lidar shows no roof at
  about 9-10 there, only 7.7-8.5 returns at u 1-4, v 4.0-4.5.
- The 2nd-floor windows have white curtains and black window guards (A). They are not modelled.
- The deck skirt is the solid massing box. The real underside is mostly hidden by the hedge.
