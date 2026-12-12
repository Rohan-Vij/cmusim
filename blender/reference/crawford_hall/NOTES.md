# Crawford Hall (University of Pittsburgh) — massing notes

OSM way/154400671, slug `crawford_hall`, collection `CRAWFORD_HALL`. **Not CMU: cmu:false.**
Pitt, Department of Neuroscience (formerly Biological Sciences / Biophysics & Microbiology). The north wing of the
Clapp/Langley/Crawford complex: joins the north side of Langley Hall at its NE end. Built 1966-69 (dedicated 1969,
$3.8 M), architects Kuhn, Newcomer & Valentour, International Style; named for Stanton C. Crawford (13th chancellor).
OSM: building=university, building:levels=4, building:material=limestone, building:colour=beige, roof:shape=flat.
Address in Street View: 4303 Bigelow Blvd side (NW) / 146 Tennyson Ave (SW end).

Sources: Wikipedia "Clapp/Langley/Crawford Complex" (year, architect, cost, use). Google Maps 3D obliques
(headings 0/45/90/135/180/225/270/315 + top-down) and Street View (Bigelow Blvd Nov 2024; Tennyson Ave Sep 2022)
were used as reference only. Lidar: USGS 3DEP 2024 (ref.json).

## Frame

`src/massing.py` works in grid **G**: origin O = world (-738, 216), rotated +43.45° CCW from world east.
`x = -738 + u·cos − v·sin`, `y = 216 + u·sin + v·cos` (cos/sin of 43.45°).
- **u** runs along the bar SW → NE (parallel to Bigelow Blvd). **v** runs across it, SE (courtyard / Langley side,
  negative v) → NW (Bigelow Blvd, positive v).
- At 43.45° every lidar edge is straight to < 0.2° over 50 m (`src/fit_edges.py`).
- Probes: `TH=43.45 OX=-738 OY=216 uv run python ../blender/reference/crawford_hall/src/lidar_probe.py raster|grid|box|hist|prof …`
  from `pipeline/`. `src/iou_cells.py` classifies the IoU's lidar-only cells.

## Massing (all objects in `CRAWFORD_HALL_MASSING`)

| object | plan (G: u0..u1, v0..v1) | z base → top | notes |
|---|---|---|---|
| `M_Bar` | -31.50..30.15, -9.08..10.05 | ground−1 → 31.39 | 4-storey ribbed limestone bar; top face = terrace deck (rust-red membrane) |
| `M_BarParapet_NW/SE/SW/NE` | 0.40 m ring on the bar's edge (SE stops at u 14.6, the link) | 31.39 → 31.72 | coping, limestone |
| `M_TopStorey` | -26.75..29.45, -5.10..6.20 | 31.09 → 34.40 | set-back top (mechanical) storey, light concrete walls, dark membrane roof |
| `M_Link` | 14.60..29.30, -15.95..-9.06 | ground−1 → 31.60 | NE link / service tail to Langley (glazed curtain-wall bay on its SW face, see below) |
| `M_Penthouse` | 14.60..28.85, -15.95..-8.50 | 31.09 → 35.42 | white mechanical penthouse over the link |
| `M_PenthouseHi` | 15.50..20.00, -15.00..-8.50 | 35.42 → 36.10 | raised plant housing on its SW end |
| `M_PenthouseHiArm` | 16.10..19.00, -8.50..-6.40 | 31.39 → 36.10 | arm of that housing reaching over the terrace (duct riser) |
| `M_Stack_A/B` | octagons r 0.5 at (16.65,-11.85), (16.60,-14.20) | 36.10 → 39.30 | exhaust stacks (imagery: rust-brown) |
| `M_Duct_A/B/C` | u 19.8..23.2 / 23.2..25.9 / 25.9..27.9, v -7.6(-8.5)..-5.10 | 31.39 → 34.00 / 33.45 / 34.03 | duct run on the SE terrace from the top storey to the penthouse |
| `M_RoofHatch` | 6.65..10.00, -2.95..3.40 | 34.40 → 34.88 | red roof hatch / skylight curb (imagery: brick-red) |
| `M_RoofVent_1..4` | hexagons r 0.4 at (-2.86,0.55), (3.65,-0.72), (-20.60,2.68), (-14.22,1.56) | 34.40 → 35.1-35.3 | mushroom vents |

Heights (Z = NAVD88 − 272): ground 14.75-15.02 along Bigelow (NW) and the NE end; the SE courtyard / plaza drops
from 14.85 (NE) to 13.5 at the SW corner, and the SW end (Tennyson Ave) from 14.5 (N corner) to 13.55 (S corner).
Bar parapet 31.72 → ~16.8 m above Bigelow, top-storey roof 34.40 → ~19.5 m, penthouse 35.42, stacks 39.3.
Floor-to-floor ≈ 4.0-4.2 m for the 4 storeys of the bar (OSM levels 4; not published), plus the set-back storey
(~3.0 m clear above the deck). Unknown whether a basement is exposed on the low SE/SW side; Street View shows the
SE plaza raised on a plinth above Tennyson Ave (see entrances).

Metrics after the massing pass (`node scripts/hero.mjs verify crawford_hall`): roof residual median 0.02 m,
p95 0.16 m, model-only cells 0, IoU tolerant 0.801 (gate missed; see IoU below). 304 triangles.

## IoU: why 0.80, and the waiver reason for the export pass

All 361 lidar-only cells are outside Crawford's structure (`src/iou_cells.py`, raw returns per cell):
- 232 tree crowns (multi-return / > 7 m): the big trees off the SW end along Tennyson Ave and in the SE courtyard;
- 67 inside / within 1 m of Langley Hall's OSM outline (Langley's roof plant SE of the link);
- 31 round 4-8 m crowns 2-6 m off the NW wall = the young street trees along Bigelow Blvd (Street View Nov 2024);
- 21 DSM-only cells (no class-1 returns, crown edges);
- 10 the SE plaza's planter / terrace wall (1-2.5 m) and shrubs on it (landscape, not the building).
Masking those gives tolerant IoU 1.000 with 0 model-only cells. Suggested `--accept-iou` text:
"361 lidar-only cells, none Crawford structure (src/iou_cells.py): 232 tree crowns (Tennyson Ave and SE courtyard
trees), 67 Langley Hall (way/154400674) roof plant inside its outline, 31 Bigelow Blvd street-tree crowns, 21 DSM-only
crown edges, 10 SE plaza planter wall/shrubs; masked tolerant IoU 1.000, 0 model-only cells, roof median 0.02 m."

## Elevations (facade pass)

**General:** a 1960s International-Style box clad in light grey-beige limestone / precast panels. The four
storeys read as one: full-height vertical **ribs (fins)** with narrow, deep, full-height **slot windows** between
them (dark glass), under a plain continuous top band/coping. Floors are not expressed on the outside.

- **NW (Bigelow Blvd, v = 10.05, 61.6 m long):** ribs + slots over the full length. The lidar wall returns
  (z 17-30.5) show the slots as 0.3-0.45 m recesses (rib face v 10.05, slot back ~9.6-9.7) at about
  u -26.5, -20.75, -17.25, -14.5, -11.25, -8.5, -5.25, -2.25, 0.5, 3.75, 6.75, 9.5, 12.75, 16.0, 19.0, 21.75, 24.75
  → **slot module ≈ 3.2 m** (probably 10'-6"), slot ≈ 0.6-0.8 m wide, ribs ≈ 2.4-2.6 m wide panels with chamfered
  edges (imagery: each panel reads as a shallow vertical V/pilaster). Street View Nov 2024 shows ~17-18 slots.
  No entrances on Bigelow (blue construction fence along the sidewalk in Nov 2024). If the slots are cut into the
  massing, set `CORE_INSET` in massing.py (≈ 0.4) and let the facade skin's ribs stand on the measured line.
- **SE (courtyard, v = -9.08, u -31.5..14.6):** the same rib/slot rhythm (≈ 13-14 slots between the SW end and the
  link), over a raised **plaza/plinth** with planters and a low planter wall at v ≈ -10.5..-11.6 (lidar, 1-2.5 m
  above the sunken courtyard ground). Wide flight of steps with railings up from the Tennyson Ave sidewalk to that
  plaza at the SW end of the SE face (Street View Sep 2022). The main entrance is most likely off this plaza on
  the SE face near the SW end — **unconfirmed**; check Street View / Pitt photos before placing doors.
- **SW end (Tennyson Ave, u = -31.50, 19.1 m):** mostly blank limestone panels, ribs at the corners
  (Street View Sep 2022). Large trees in front.
- **NE end (u = 30.15):** rib/slot treatment as on the long faces (oblique 270°); grass slope to Ruskin Ave.
- **NE link (u 14.6..29.3, v -15.95..-9.06):** a grey **glazed curtain-wall bay** (vertical mullions, spandrel
  bands per floor) on its SW face toward the courtyard, set between Crawford's ribbed SE face and Langley Hall
  (obliques 0° and 315°). Its NE face (u 29.3, 0.9 m behind the bar's NE wall) is plain/serviced. Langley's
  OSM outline starts at v ≈ -14.5; the penthouse lidar runs to -15.95, so the link overlaps Langley's procedural
  volume by ~1.4 m (hidden inside).

## Roof (imagery + lidar)

- **Terrace deck** (z 31.39) round the set-back storey: rust-red / terracotta-coloured membrane (`MAT_RoofMembraneRed`),
  3.9-5.2 m wide on the long sides (SE 4.0 m, NW 3.85 m), 4.75 m at the SW end, ~0.7 m at the NE end. A small light
  square item sits on the deck near the SW end (no lidar height, < 0.5 m).
- **Set-back storey** walls: light grey concrete / panels, a plain band; roof dark grey membrane with the red hatch
  and ~4-6 small mushroom vents.
- **Penthouse** (NE, over the link): white/light metal panel box with louvres; raised plant housing at its SW end
  carrying two rust-brown exhaust stacks; a duct run along the SE terrace joins it to the top storey.

## Uncertainties

- Entrance positions and the exact SE plaza level (not lidar-visible under trees); confirm before the facade pass.
- Whether the SW end has any slots; whether the top storey has windows (imagery: blank light band).
- Slot positions on the SE face: no wall returns there (trees); assume the NW rhythm mirrored.
- The 36.1 m housing's arm over the terrace (u 16.1..19.0, v -8.5..-6.4) is from flat raw returns; the imagery
  shows ductwork there — refine shape in the facade pass if it reads wrong.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/crawford_hall.blend --python blender/reference/crawford_hall/src/facades.py`. It re-execs
`massing.py` (now `CORE_INSET = 0.40`, the slot recess; `M_Link` meets the inset core; backup
`src/massing_prefacades.py.bak`), dresses every face, runs the lidar check and saves.

Imagery (reference only): Street View Sep 2022 at the Tennyson Ave courtyard walk (SW end, SE terrace, stair, planters),
Nov 2024 on Bigelow Blvd (NW face, construction fence), Aug 2021 on Ruskin Ave (NE end, link curtain wall, service door);
Google 3D obliques (headings 136, 150, 316, 325, 330) and top-down. Pitt photo (Pitt events calendar, Crawford Hall): stair
with rails up to the SE terrace, dark door openings at the foot of the 2nd/3rd slots from the SW end.
**Renovation:** R3A Architecture designed a full renovation (design completed 2024: new first-floor entrance with an
ADA ramp, new windows, a 5' MEP riser addition, new penthouse, "new southern facade";
https://www.r3a.com/work/pitt-crawford-hall/). The model is the pre-renovation building the 2024 lidar and the
2021-2024 imagery show. Re-check once construction ends.

**Bar faces** (all four): V-faced limestone piers standing on the measured lines (apex on the line, edges 0.12 back,
the crease the obliques show), slots 0.70 m wide recessed to the core (0.40), glass 0.37 back, a light metal spandrel at
each floor line and two bars per storey, slots from a stone sill at 16.30 up to 29.90, plain top band to the deck, a
coping band on the parapet, smooth concrete base course from below grade to the ground floor 16.00 (2.5 m tall at the
S corner on Tennyson Ave, as in Street View; "1968" stone at the S corner). Floors (not published) 16.00 / 19.85 / 23.70
/ 27.55, deck 31.39.
- NW (Bigelow Blvd): 17 slots on a 3.20 m module, u = -26.30 + 3.20 k (k 0..16), wide flat end piers (~5 m).
- SE (courtyard): the same module, k 0..12 up to the link (u 14.6); a plain 0.85 m return beyond the link.
- NE (Ruskin Ave): 3 slots at v -4.75 / -1.55 / 1.65 (the Ruskin Ave view puts them left of centre).
- SW (Tennyson Ave): blank, no glass (export pass, after review: Google 3D oblique from the SW and the 179 Tennyson Ave
  Street View, Sep 2022). 5 V-faced limestone panels (3.67 m, apex on u -31.50, creases 0.12 back) between 0.40 m
  corner strips, base course, top band, coping; the "1968" datestone at the S corner is `SIGN_1` (text "1968").
- Ends of the slots are not lidar-resolvable (0.25 m point spacing); the NW lidar recesses scatter ±0.6 m about the
  module, so the module is from the counts (17 NW, 13 SE) in the obliques.

**NE link:** grey curtain-wall bays on both open faces (Ruskin Ave NE face, courtyard SW face): glass v -9.08..-13.40,
4 columns, a metal spandrel band per floor, two horizontal mullions per storey, limestone plinth to 16.0, metal fascia
30.6-31.6, a 1 m limestone pier between the glazing and Langley Hall (v -13.4..-14.4).
**Roofs:** top-storey fascia cap (0.18 m out, 33.95-34.40) and membrane upstand; penthouse cap overhang (0.25 m) and two
louvre panels each on its NE and SW faces; rust exhaust stacks (`MAT_RoofMembraneRed` sleeve, light top band, top 39.30
unchanged); the light square box on the SW end of the deck (0.35 m, no lidar height).

## Entrances

| entrance | where (world x, y) | sill | approach |
|---|---|---|---|
| SE main A (glass pair + transom, 1.9 m wide, head 19.0) | foot of SE slot k=1, (-748.8, 193.8) | 16.00 | SE terrace landing |
| SE main B (same) | foot of SE slot k=2, (-746.5, 196.0) | 16.00 | SE terrace landing |
| NE service door (painted steel pair, 1.8 m, head 18.7, wall lights) | NE end, middle slot, (-715.3, 235.3) | 16.00 | 6-riser stoop (0.18) from the Ruskin Ave walk (14.91), rail on its NW cheek |

The two SE doors (dark openings at the foot of the 2nd and 3rd slots in the obliques and the Pitt photo) are the only
public doors found; which one is the main entrance is not certain. No door on Bigelow Blvd (fence in Nov 2024) or on
the SW end. No loading dock on Crawford (service is via Langley / the link).

**SE approach (modelled, in `CRAWFORD_HALL_FACADE_SE`):** landing flat at 16.00 (lidar) u -24.85..-18.6 from the core to
v -12.0; courtyard stair u -24.6..-19.5 (5.1 m), 14 risers of 0.162 from the walk (13.73) down to v -16.2, cheek walls,
three handrails (sides + middle); the 1:20 ramp along the SE face from the landing (16.00 at u -18.6) to grade (14.85 at
u 4.4; lidar 15.93 at u -18, 15.75 at u -14), handrail on the building side; planter wall v -11.3..-12.5 (tops 16.60)
from u -19.5 to 2.5 and a planter on the landing's Tennyson-side wall (u -26..-24.85); between the S corner and that
planter a low concrete-walled well (Street View: ~0.9 m parapet at the walk, shadowed recess behind; depth unknown,
modelled 0.3 m deep). Collider risers are all <= 0.18 m.

## Landscape hand-off

- Courtyard walk from Tennyson Ave (~(-752, 175)) to the stair foot (-743.1, 189.3) and on to Langley, benches, lamp posts
  (Street View: 3 post lamps along the walk), lawn and shrub beds below the planter wall.
- Crawford Hall monument sign: a Pitt post sign near the stair foot (Pitt photo); wording not legible in Street View.
- The walk past the ramp's low end (-727.9, 211.8) to the link and Langley's NW door.
- Ruskin Ave: the walk from the curb to the NE stoop foot (-713.0, 237.5) and the lawn either side; Bigelow Blvd street
  trees and sidewalk (construction fence in Nov 2024 left out).
- Tennyson Ave SW end: lawn strip and the large trees.

## Facade-pass metrics

`node scripts/hero.mjs verify crawford_hall` (exit 2: IoU gate, waiver text above): roof median 0.02 m, p95 0.17 m,
iou_lidar_tolerant 0.8061 (massing 0.8009), iou_lidar 0.7075, iou_osm 0.8935, model_max_z 39.3,
**cells_model_only_beyond_1m 10** (target 0): all ten are the planter wall along the ramp (world (-742..-738, 196..199)
and (-733, 205)), which raw lidar points do show (tops 16.55-16.66, v -11.3..-12.6), but whose top is 2.0-2.5 m over the
DEM, between verify's model threshold (2.0 m) and its lidar-structure threshold (2.5 m).
`node scripts/hero.mjs stats crawford_hall`: 5,876 triangles, 8 materials (`MAT_Limestone`, `MAT_Concrete`,
`MAT_WhitePanel`, `MAT_RoofMembraneRed`, `MAT_RoofMembraneDark`, `MAT_MetalPanel`, `MAT_Glass`, `MAT_MullionSilver`),
shadow 304, collider 3,750; no signs.
Renders (render-lock held): `renders/facades/` tennyson_walk, tennyson_corner, ruskin_ne, bigelow_nw (eye 1.6 m over
the DEM at the Street View pano positions) and se_oblique.

## Facade-pass uncertainties

- The SE doors' exact widths, leaf count and recess depth (only the 0.40 slot recess is modelled; dark openings in
  the imagery could be deeper vestibules). No canopy modelled.
- The well between the S corner and the landing: depth and what it serves (basement light well?) unknown.
- The slot sill height on the long faces (16.30 assumed). NE-end slot spacing (review: the NE oblique may spread
  them to v ~ -4.3 / 0.5 / 5.3; not re-checked).
- Ramp handrails: only the building-side rail is modelled; the planter wall stands as the guard on the other side.

## Export pass (after review)

- SW end: blank V-panel end (see Elevations). Langley join: `M_Link` and `M_Penthouse` (and the link curtain walls,
  penthouse caps and louvres) stop on Langley's outline line, `massing.py v_lang(u)` = the Langley hero's v 646.3
  (Crawford v -14.42 at u 12.59 to -14.57 at u 28.14). The 36.10 plant housing keeps v -15.0 (lidar) with its base
  dipped 0.12 into the roof below, so the stacks stay where the lidar puts them. No overhang at the Langley end.
- `M_PlantBox` u 18.6..20.0, v -11.7..-9.9, top 36.62 (raw returns 36.56-36.67); roof vents r 0.65 (were 0.40).
- Stack massing tops 39.25; the facade caps make the 39.30 top (no coplanar tops). Well floor inset inside its walls.
- Verify (with the waiver): roof median 0.02, p95 0.16, iou_lidar_tolerant 0.7936 (369 lidar-only cells: the Langley
  strip the link no longer covers adds 8), model-only 10 (SE planter wall), max z 39.30.
  `src/iou_cells.py`: 232 tree crowns, 91 Langley, 31 Bigelow street trees, 21 DSM-only, 10 SE plaza planter.
