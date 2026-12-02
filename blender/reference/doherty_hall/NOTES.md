# Doherty Hall (`doherty_hall`, OSM way/27574545): massing notes (pass 1)

Scripts are in `src/`. They are plain Python unless marked Blender:

- `massing.py` (Blender, re-runnable, saves the file) rebuilds `DOHERTY_HALL > DOHERTY_HALL_MASSING`.
- `planefit.py` does robust roof-plane fits on the raw lidar.
- `lidar_probe.py` covers `box`/`multi`/`prof`/`hist`/`img`.
- `dsm_map.py` draws the DSM picture.
- `classify_cells.py` (Blender, read-only) triages the lidar-only cells of the verify check.

## 1. Building facts

- **Engineering Hall**, designed by Henry Hornbostel (Palmer & Hornbostel). Completed 1908 to early 1909 for the science
  students. Renamed **Doherty Hall** in 1964. A **front wing** in the original style was added in **1950**. An
  **eight-storey science-lab addition** started in 2001. Phase I/II renovations converted it into chemical engineering
  labs (2000s), and classrooms 1112 and 1212 were renovated later.
- The site falls about 20 m from the Mall (south, grade ~20.0–20.5) to the back (north, grade ~ −1…0 toward Newell-Simon/Gates).
  The Mall side therefore shows ~4 storeys under the eaves. The north side shows the full height, with ~2 more levels below Mall grade.
- Wean Hall (way/27551364, a separate building) abuts the **west** face (u ≈ 106.3). Baker Hall is across the Mall to the south.

Sources:
- hmdb marker "Doherty Hall 1908 (formerly School of Applied Sciences, Engineering Hall), Palmer & Hornbostel"
  (https://www.hmdb.org/m.asp?m=239176)
- Historic Pittsburgh (https://historicpittsburgh.org/islandora/object/pitt:MSP285.B004.F02.I04)
- CMU News, 10 May 2001, "New Science Labs for Doherty Hall" (https://www.cmu.edu/cmnews/051001/051001_doherty.html)
- CMU Environment 2009 (https://www.cmu.edu/homepage/environment/2009/spring/doherty-hall.shtml)

**No Google 3D / Street View survey was possible in this pass.** The Chrome tab never rendered: every screenshot timed
out while other lanes were using the browser. Elevation materials, window modules and entrances (§4) are therefore
NOT confirmed from imagery. The facade pass must do the 8-heading oblique + Street View survey first.

## 2. Frame

G frame: u is TH = −15.04° CCW from east (the long axis, ESE along the Mall) and v is 90° further (NNE).
`x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`. The Mall front is at v ≈ −283 and the back at v ≈ −217.6.
To convert a world point: `u = x cos TH + y sin TH`, `v = −x sin TH + y cos TH`.

## 3. Massing (all lidar; z = NAVD88 − 272)

Every pitched roof plane fits a slope of **0.39–0.44 (21–24°)**, with raw-point median |res| 0.015–0.04 m. Each block is
a convex solid: plan rectangle ∩ below the minimum of its planes ∩ above local ground − 1 m. Blocks overlap where
roofs interpenetrate. Pitched planes are lifted `ROOF_LIFT = 0.05` (see §5).

| Object | u | v | Top | Notes |
|---|---|---|---|---|
| `M_WestTower` | 106.8–124.4 | −245.0…−217.6 | flat 40.9 (fit 40.67–41.14) | 2001 eight-storey addition. Rooftop units at 42.05 (u 109.5–116.5, v −220.5…−223.5) and 45 (u 118–119.5, v −225…−233) are **not** massing |
| `M_WestTower_Penthouse` | 113.6–122.6 | −246.4…−238.6 | 44.68 | mechanical penthouse; straddles the bar's north eave |
| `M_WestTower_NorthStair` | 117.6–121.9 | −217.6…−211.8 | 38.35 | projection off the north face (sparse wall returns 21–35 below it); outside the OSM outline |
| `M_NWWing` | 124.4–139.75 | −244.95…−217.6 | gable, ridge along v at u 130.5 (36.15 + 0.05; ridge cap reads 36.9) | eaves 33.5 (W) and 32.25 (E); gable ends N and S |
| `M_BarWest` | 107.3–141.0 | −266.25…−245.25 | hip, ridge along u at v ≈ −255, 39.97 | main 1908 bar, west half; eaves ~35.3 S, ~36.1 N |
| `M_BarWest_CrossGable` | 126–135.2 | −253.2…−245.25 | ridge along v at u 130.5, 39.3 | over the N slope, in line with the NW wing |
| `M_BarWest_Chimney` | 137.5–139.2 | −246.6…−244.3 | 41.2 | brick stack (only 8 good returns) |
| `M_Slot_SouthDeck` / `M_Slot_NorthDeck` | 140.8–146.6 | −266.25…−258.2 / −251.7…−245.5 | 19.95 / 21.27 | open light slot between the bar halves, floored at Mall level |
| `M_Slot_Bridge` | 140.8–146.6 | −258.2…−251.7 | gable, ridge along u at v −255, 30.55 | enclosed bridge across the slot (bottom unknown, modelled solid) |
| `M_BarEast` | 146.4–180.3 | −266.25…−243.8 | hip, ridge 41.45 (u 157–169.5) | main bar, east half; E hip plane meets the east-middle block |
| `M_BarEast_CrossGable` | 164–174.5 | −251.8…−243.8 | ridge along v at u 169.3, 40.97 | over the N slope, in line with the NE wing |
| `M_NEWing` | 159.7–174.5 | −244.3…−217.6 | gable, ridge along v at u 169.3 (37.6; ridge cap reads 38.4) | eaves 33.8 (W) and 35.75 (E) |
| `M_NEStrip` | 174.5–177.6 | −244.3…−217.6 | flat 35.75 | gutter/terrace strip; items at 37.5–37.9 near v −235…−239 not modelled |
| `M_NEStrip_NorthEnd` | 174.5–177.6 | −220.6…−217.6 | 38.45 | NE flat roof continues over the strip at the north end |
| `M_NEFlat` | 177.6–183.4 | −250.3…−217.55 | flat 38.35–38.5 | flat-roofed NE block |
| `M_NEPenthouse` | 176.8–186.8 | −244.2…−235.7 | 41.33 | stair/lift penthouse; runs past the NE block to grade on its east side (outside OSM) |
| `M_EastMiddle` | 176.0–191.6 | −264.75…−250.3 | S plane to ridge 38.8 at v −255, then falls 0.107/m to 38.26 | lower roof east of the bar |
| `M_EastMiddle_NorthStrip` | 183.4–191.6 | −250.3…−245.6 | slopes 34.97 → 36.0 southward | low roof north of it |
| `M_EastMiddle_Monitor` | 190.7–194.3 | −261.3…−250.0 | 39.6 | raised strip/monitor (40–41 at its north end) |
| `M_EastBlock` | 189.8–208.7 | −270.7…−240.4 | hip, ridge along v at u ≈ 199.2, 38.8 | eaves ~34.7 all round |
| `M_EastBlock_CrossGable` | 199.0–208.7 | −260.6…−250.4 | ridge along u at v −255.5, 38.1 | gable end on the east face |
| `M_EastBlock_EastLip` | 206.9–208.7 | −268…−242.5 | 35.45 | eave lip / parapet along the east face |
| `M_SWWing` | 108.8–126.8 | −283.1…−265.95 | low hip: steep margins (0.39–0.40) then 0.09–0.10 tops, crest 33.75 at u 118 | 1950 front wing (Mall), west |
| `M_SMidWing` | 148.2–165.6 | −283.7…−265.95 | same form, crest 35.45 at u 157 | 1950 front wing (Mall), middle |
| `M_Forecourt` | 126.8–148.2 | −281.2…−266.25 | flat 19.98 | Mall-level forecourt between the 1950 wings (see §6) |
| `M_SETerrace` | 169.8–189.5 | −269.2…−264.75 | 22.1 | raised terrace ~2 m above the Mall at the SE re-entrant corner |
| `M_Infill_S` / `M_Infill_M` | 139.75–159.7 | −245…−237.7 / −237.7…−229.2 | sawtooth: each rises north 0.30–0.33/m to 10.95, then a vertical step down | north-light lab sawtooth on the courtyard infill |
| `M_Infill_N` (+ `_NW_Raised` 143.5–150, `_NE_Raised` 152.8–154.7, `_NorthParapet` v −219…−217.6) | 139.75–159.7 | −229.2…−217.6 | 8.3 base, 9.2–10.1 raised, 10.3 north band | the courtyard is filled to ~9–11 m above the north grade |

Triangles: **492** in 33 objects. SHADOW = COLLIDER = 492, well within 3k / 8k.

## 4. For the facade pass (to confirm from imagery)

- **Storeys.** Mall-side eaves sit 13.3 m (SW wing) to 15.3 m (bar) above Mall grade 20.0, which suggests ~4 storeys of
  ~3.7–4 m above the Mall. The north face goes from grade ~−1 to eaves ~33.5–35.8, i.e. ~6 levels plus the attic. The 2001 tower
  is 40.9 at the roof and ~42 m above north grade: eight lab storeys of ~5 m.
- **Materials (expected, unconfirmed).** The 1908 and 1950 parts should have Hornbostel campus buff/yellow brick with terra-cotta or
  limestone trim and a heavy cornice under the eaves. The hip/gable roofs read as one continuous tile pitch (21–24°, rolled-tile
  texture is consistent with the 0.05 m crown lift); the colour is unverified (red clay tile vs. other). The 2001 tower should be brick
  matched to the old work, with a flat membrane roof and a metal penthouse. Materials in the massing are placeholders:
  `MAT_Brick`, `MAT_RoofTile`, `MAT_RoofMembrane`, `MAT_Concrete`.
- **Entrances (expected).** Mall entrances in the forecourt between the 1950 wings (u 126.8–148.2) and at the SE terrace
  (u 170–189.5, 22.1). The north (back) side has service/lower-level doors at grade ~0. Check in Street View.
- **Rounded crown in front of the SW wing** (u 111–117.5, v −283.5…−288, top 23.8): the profile is dome-shaped with returns
  spread 20.5–23.9, so it is a tree, not a portico. A narrow 1.7 × 5.5 m object at 22.4–24.9 sits at u 166–168,
  v −282…−287.5 (hedge, sign or wall?), not modelled.
- **North side.** A low (~2–3 m above DEM) strip runs along the north face at u 107–130, v −213…−216. It may be an areaway rail,
  canopy or retaining wall; it is not modelled, and the landscape or facade pass should decide.

## 5. Lidar check (`node scripts/hero.mjs verify doherty_hall`)

| Metric | Value | Target |
|---|---|---|
| `roof_residual_median_abs` | **0.122 m** | ≤ 0.15 ✔ |
| `roof_residual_p95_abs` | **0.478 m** | ≤ 1.0 ✔ |
| `cells_model_only_beyond_1m` | **0** | 0 ✔ |
| `iou_lidar_tolerant` | **0.8834** | ≥ 0.97 ✘ (gate 0.95 ✘, **needs `--accept-iou`**) |
| model_max_z / DSM max in footprint | 44.68 / 47.84 (rooftop units) | |

**Roof bias.** The raw-point fits are exact. The 1 m max-surface DSM stores the uphill edge of each cell, though, and on 0.43
slopes rotated 15° to the grid that is 0.5 × 0.43 × (cos 15° + sin 15°) ≈ +0.26 above the plane. Before the lift, pitched blocks
read −0.17…−0.21 and flat ones −0.02. The pitched planes are lifted `ROOF_LIFT = 0.05` to the tile crowns, as on Smith Hall
(the median was 0.161 without the lift). Set `ROOF_LIFT = 0` to model the raw fit.

**IoU.** `src/classify_cells.py` sorts the 746 lidar-only cells:

- **99** are Wean Hall (abutting, way/27551364).
- **521** are tree canopy: Mall trees to the south, east and north.
- **126** are "solid" by the weak test:
  - 36 are Wean's low service structures and light court at u 99–106.5 (Wean's side of the party line).
  - 27 are the 2–3 m strip along the north face (§4).
  - 13 are sparse north-side crowns at 6–12 m.
  - 12 are the two Mall-front objects in §4 (a tree, plus the narrow 1.7 m object).
  - 38 are shrub or low canopy (irregular 22.5–25 mixed with tree returns to 31, no plane) along the south faces of the SE terrace and the east block (u 167–205, v −270…−281), plus east-side trees (u 188–213).

Only 11 lidar-only cells fall inside the OSM outline, all at its north edge (v −216, smear of the trees north of the wall).
With neighbours and trees masked, the tolerant IoU is **0.978**. Suggested waiver:
`--accept-iou "Wean Hall abuts the west face (99 cells) + Mall/north/east tree canopy (521) + Wean-side low structures and sparse north crowns fill the 6 m buffer; neighbour+tree-masked tolerant IoU 0.978; 0 building cells missed (src/classify_cells.py)"`

## 6. Uncertainties

- **Forecourt and slot decks (19.95–21.27).** The bare-earth DEM is interpolated there (13–19), so lidar classed the paving as
  non-ground. The deck is modelled so the sim's ground matches the real Mall level, which avoids a 2–6 m pit. It may be paving at
  grade or a deck over lower floors; either way the walking surface is at 20.0.
- **Slot bridge underside.** It is modelled solid down to grade. The real one may be a bridge open below.
- **The NE penthouse's east projection** past the NE block (u 183.4–186.8, v −244.2…−235.7) is outside the OSM outline (OSM is ~3 m
  short here). The lidar flat at 41.4 is unambiguous.
- **Courtyard infill** roof heights vary by ±1 m (skylights and sawtooth); the north section is simplified to flat bands.
- **The north stair projection** (u 117.6–121.9, to v −211.8) is outside OSM; the lidar roof at 38.35 is clean.

## 7. Facades (pass 2)

`src/facades.py` (Blender, re-runnable, saves) rebuilds `DOHERTY_HALL_FACADE_{SOUTH,NORTH,EAST,WEST}`, `DOHERTY_HALL_ROOFS`
and `DOHERTY_HALL_DETAIL` (cm_collide = 0) and re-applies the massing edits below. It reads `BLOCKS` straight out of
`massing.py`, so run them in this order: `blender -b blender/doherty_hall.blend --python src/massing.py --python src/facades.py`.

### Survey (done this pass; Google imagery viewed only, never saved)

- **Google Maps 3D**: top-down and obliques at headings 345 (Mall front), 180 (north side), 280 (east end).
- **Street View**: Nov 2017 from the Mall at the forecourt axis, Jun 2013 from the Mall south-east, Sep 2023 from the north drive.

| Finding | Source | Modelled as |
|---|---|---|
| Pitched roofs are **pale grey standing-seam metal**, not clay tile | 3D top-down/obliques | `MAT_SeamRoofGrey` + 1032 seam ribs (0.55 m pitch, `ROOF_SeamRibs`) |
| Deep eaves, **green-painted fascia**, dark soffit | SV 2017/2013 | exposed eave walls inset `OVH = 0.75` under a cap that keeps the full lidar roof; `MAT_CorniceGreen`, `MAT_Soffit` |
| Buff brick, stone base/plinth, Mall-level belt course, light frieze under the eaves | SV 2017/2013 | `MAT_BuffBrick`; `MAT_CastStone` plinth + 19.95–20.35 belt; `MAT_TerraCottaBand` frieze (CMU Magazine mentions coloured terra-cotta bands on Doherty) |
| Green multi-light sashes in **paired bays** (1908), single lights (1950 wings), punched windows (2001 tower, NE block) | SV, 3D | shared window modules (brick surround 0.15 proud = reveal, glass at 0.02, green mullion + transom, stone sill), arrayed runs |
| **Archway through the light slot** under the bridge (open, not solid) | SV 2017 | `M_Slot_Bridge` = upper bridge (from 24.45) + two arch spandrels (spring 22.25, crown 24.45, slot 141.0–146.4); `M_Slot_Passage` ramps 19.95 → 21.27 between the decks; cast-stone arch ring; parapet at the north end of the north deck (≈12 m drop to the infill roofs) |
| Forecourt between the 1950 wings is a **planted (sedum) roof** | 3D | top face of `M_Forecourt` = `MAT_GreenRoof`; Mall edge wall at v −284.6…−281.2, top 20.45 (DSM 20.3–20.5 over a Mall walk at 19.1) |
| Mall door in the SW 1950 wing's south face, right of centre, stone surround | SV 2017 | `FAC_SWWing_S_MallDoor`, sill 20.05, world (45.71, −304.65) |
| **East entrance**: round-arched doorway centred in the east gable | 3D h280 | `FAC_East_Entrance` (voussoir ring, keystone, green doors, fanlight), grade 21.5, world (135.25, −300.9) |
| NE lift/stair tower east face is a **dark glazed grid** | 3D h280 | `FAC_NELiftTower_E_Curtain` (`MAT_GlassDark`, mullion grid) on `M_NEPenthouse` E |
| 2001 tower north stair: full-height glazing | 3D h180 | `FAC_TowerStair_N_Glass` |
| North courtyard infill: **pale precast panels** on a concrete base, tall green windows, a door up steps near the east end, louvre band | SV 2023 | `FAC_Infill_N_*` (panel joints 1.25 m), door at world (90.54, −249.65), grade −0.36 |
| Sawtooth steps face north: **north-light glazing** | 3D h180 | `FAC_Infill_{S,M}_N_Sawtooth` (`MAT_GlassLight`) |
| Rooftop units on the flat roofs (tower, NE block, penthouses) | 3D + DSM | `ROOF_MechUnits`: 125 boxes from 191 DSM cells ≥ 0.6 m above a flat roof (≥ 1.2 m in from its edges) |
| West penthouse light metal; east-middle monitor dark | 3D | `MAT_MetalPanel` / `MAT_MetalPanelDark` walls + louvre bands |

### Massing edits (all rebuilt from the massing.py constants on every run)

- **Inset eave sides** (where some roof plane falls toward the side and ≥ 50 % of it is exposed 1.2 m below the eave):
  BarWest S/E/W, BarEast S/N/W, NWWing E, NEWing W, EastBlock S/E/N, EastMiddle S, SWWing S/E/W, SMidWing S/E/W.
  The body goes up to a soffit plane fitted through (eave − 0.35) of the inset sides. Pockets where another block touches
  an inset side are filled up to that block's top (forecourt deck, slot decks, infill, the wings), so no slot opens.
- **`M_EastBlock_EastLip`** (the 1.8 m flat at 35.45) is the east block's box gutter: it is now only a cap above the soffit,
  broken around the projecting east gable.
- Materials renamed: `MAT_Brick` → `MAT_BuffBrick`, `MAT_RoofTile` → `MAT_SeamRoofGrey`.

### Storeys (assumed, not measured)

The 1908/1950 grid is floors at 0.2 + 4.0 k (Mall level 20.2 is a floor), sill +0.95, lights 2.45 (1908) / 2.30 (1950), with a 1.3 m attic light
where a full light does not fit under the frieze. The 2001 tower uses 0.4 + 4.6 k. A bay is placed only where the wall is exposed over its whole
width and height (cover = other blocks, Wean's outline, the DEM). Window counts per face are in the script's REPORT line (≈ 500 bays in all).

### Lidar check after the facades (`node scripts/hero.mjs verify doherty_hall`)

| Metric | Massing | Facades |
|---|---|---|
| `roof_residual_median_abs` | 0.122 | **0.116** |
| `roof_residual_p95_abs` | 0.478 | **0.348** (rooftop units) |
| `cells_model_only_beyond_1m` | 0 | **0** |
| `iou_lidar_tolerant` | 0.8834 | **0.8844** (still needs the `--accept-iou` waiver from §5) |
| `iou_osm` | 0.8773 | 0.8796 |
| triangles | 492 | 32,832 (SHADOW 1060 / 3000, COLLIDER 7776 / 8000 with the new walk-zone collider kit, commit 9375642; it was 1078 with the previous kit) |

### Open questions for review

- The SE terrace (`M_SETerrace`, 22.1) renders as a plain concrete block. The 2013 pano shows shrubs, a tree and a sculpture there, so it is probably a raised planted bed.
- `SIGN_1` "Doherty Hall" beside the east arch: the wording is the building name, but no plaque was seen, so its **position is assumed**.
- The storey heights below the Mall on the north side are not confirmed. The north obliques suggest 6–7 rows on the wings, and the grid gives 8.
- `OVH = 0.75` is estimated from Street View. The lidar does not resolve the walls under the eaves.
- The collider is 7776 / 8000 under the walk-zone kit (9375642): there is little headroom if the review adds detail
  outside the `_DETAIL` collection.
- Street-level comparison renders (render_view.py, eye 1.6 m above the DEM at the Street View pano positions:
  Mall forecourt axis, Mall south-east, north drive, east entrance) match the panos for massing rhythm, the arch, the
  wings' window rows, the green eaves and the east gable. They are not kept (scratchpad only).
