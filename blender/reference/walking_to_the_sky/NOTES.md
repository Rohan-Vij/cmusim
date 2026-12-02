# Walking to the Sky (Jonathan Borofsky, 2006)

A polished stainless-steel tube on the Cut, east of Warner Hall, with seven painted resin figures walking up it and
three on the lawn looking up. CMU installed it in May 2006 and replaced the tube in October 2009 because it looked
structurally unstable. It is a standalone hero: `data/heroes/walking_to_the_sky.json` (`osm: node/1704446281`,
`standalone {x, y}`), so `pipeline/build_buildings.py` emits a model-only entry and the hero manager loads the glb.

Frame: tmerc centred on 40.4450 N, 79.9455 W (pipeline/config.py `LOCAL_CRS`). Blender X = east, Y = north,
Z = NAVD88 - 272 m. Bearings are compass degrees.

## Rebuild

```
"<blender.exe>" -b --factory-startup --python blender/reference/walking_to_the_sky/src/build.py   # -> .blend + hero/figures.json
cd pipeline && uv run python ../blender/reference/walking_to_the_sky/src/extract_lidar.py <site.npz>   # once, ~12 min
cd pipeline && uv run python ../blender/reference/walking_to_the_sky/src/measure_lidar.py <site.npz>   # -> hero/verify.json
node scripts/hero.mjs stats|export|pack|manifest walking_to_the_sky
```

`extract_lidar.py` writes every return (all classes, all returns) within 30 m of the base. The npz is not
committed (default path `blender/reference/walking_to_the_sky/lidar_site.npz`). `measure_lidar.py` is this
sculpture's lidar verify. The kit's `hero.py verify` (footprint IoU, roof residual) does not apply to a leaning tube.

## Measured values and their sources

Lidar: USGS 3DEP PA_17County_D24 (2024), flown on two days, four passes. The polished tube is specular, so it
returns only a few points: 23 on its upper surface, 4 on the end cap, plus 7 dense bands from the figures.

| Value | Model | Source | Confidence |
|---|---|---|---|
| Tube axis at the lawn | (221.714, -95.338), z 16.28 | lidar: straight-line fit to the tube's upper-surface returns with the radius profile removed, extended down to the lawn | +-0.15 m. The OSM node (221.59, -95.46) and Google's 3D mesh agree within 1 m. |
| Lawn at the base | z 16.28 (NAVD88 288.28 m) | lidar class-2 median within 6 m (16.23-16.30) | +-0.05 m |
| Top of the tube | (225.391, -102.172), z 45.652, 29.37 m above the lawn | mean of the 4 end-cap returns (z); x and y on the fitted axis | z +-0.1 m |
| Elevation | 75.20 deg | lidar line fit. Published: 75 deg (Wikipedia, CMU Today 2006). | +-0.5 deg |
| Lean bearing | 151.7 deg (SSE) | lidar line fit. Google 3D top-down view: the tube's streak runs SSE from the plaque pin. Wikipedia's "points to the east" is loose. | +-1 deg |
| Length | 30.38 m | (top z - lawn z) / sin(elevation). Published: 100 ft (30.5 m). | +-0.15 m |
| Line residual | 0.177 m rms over 23 surface returns | `hero/verify.json` `lidarAxis.surfaceResidualRms` | the lidar noise level |
| Radius | 0.32 m at the lawn, 0.13 m at the top, linear taper | photos, not lidar: in the 2015+ Flickr view (CMU Drama banner) the tube's pixel width at each walker is 0.172-0.335 of that walker's length. A walker's length is its lidar reach from the axis, foreshortened ~0.88 for the camera bearing. This gives diameters of 0.57 / 0.51 / 0.42 / 0.33 / 0.27 m at s = 5.9 / 10.2 / 17.7 / 24.0 / 27.7 m, so about 0.64 m at the lawn and 0.25 m at the top. A 2007 wide shot gives ~0.27 m at the top. The lidar cannot separate the radius from the axis height. | +-15 %. The 2006-09 tube looked thinner (~0.36 m at the lawn in a 2008 photo). The previous pass used 0.42 / 0.26 m, too thick for the photos. |
| Tube end | rounded cap, 32 sides, sunk 0.6 m into the lawn | photos | |
| Base | no plinth, no paving: the tube enters the lawn directly | 2008, 2014 night, 2015+ and 2023 photos; Google 3D | high |
| Plaque | flush ground plaque 0.50 x 0.34 m (bronze frame, dark face) at (220.45, -95.15), 1.3 m west of the tube, long side N-S | HMdb marker 236018 (photos Nov 2023: in the lawn between the tube and the teen). Text: "WALKING TO THE SKY / 2006 / Artist / Jonathan Borofsky (A 1964) / Donated by / Jill (A 1974) & Peter Kraus". HMdb coordinates 40.44415 N, 79.94287 W = local (223.4, -94.4), within their 0.001' rounding. | position +-0.5 m, size estimated from the photo |
| Uplights | 9 flush round wells (0.22 m) on an arc of radius 1.9 m around the north side, from bearing 260 to 44 deg | 2014 night photo: a curved row of ground lights at the base's depth, on both sides of it. The 2015+ day photo and the 2023 HMdb photo show white discs in the grass. | count and radius estimated |

## Figures

Each walker stands perpendicular to the tube. The tube is its floor, with the head out on the upper (NNW) side and
the face toward the top. The lidar shows this directly: every figure is a band ~0.5 m along the tube and 1.4-1.7 m
out from its surface. An upright figure would hug the tube for ~1.6 m of its length. Every photo shows the same.
s is the arc length of the feet from the lawn (lidar band centre). Heights are the band's reach above the tube
surface plus ~0.06 m for the crown the scan misses. Clothes and poses come from the 2015+ Flickr view (left sides),
the 2014 night photo, the 2008 photos (right sides) and the 2006 photo from behind the father. Arm swings follow
the 2015+ view. A walker's arm swings forward on the side opposite its leading leg.

| # | Name | s (m) | Height | Clothes (solid paint) | Pose |
|---|---|---|---|---|---|
| 1 | WhiteTee | 5.93 | 1.68 | white tee, blue jeans, black hair, black shoes | left foot leading, right arm reaching forward and up (150 deg), looking up |
| 2 | Businessman | 10.19 | 1.74 | slate-grey suit (grey since the 2015 restoration, dark in 2006-08), black briefcase in the right hand | right foot leading, left arm raised forward and bent |
| 3 | Girl | 14.29 | 1.43 (about 11 years old) | pink top, red skirt, light-blue shoes, auburn pigtails | left foot leading, left arm high forward |
| 4 | KhakiMan | 17.73 | 1.72 | cream shirt, khaki trousers, brown hair and shoes | right foot leading, left forearm raised, right arm back |
| 5 | TealTee | 21.06 | 1.73 | teal tee, blue jeans, white shoes, black hair | left foot leading, right arm forward (58 deg), left arm far back (-62 deg) |
| 6 | YellowSkirt | 24.04 | 1.60 | white top with rose long sleeves, yellow knee-length skirt, red shoes, auburn bob | right foot leading, right arm back, left forward and a little out |
| 7 | DarkGreen | 27.72 | 1.50 | dark green top and darker green trousers, black hair | left foot leading, short arm swing |

Onlookers on the lawn face the point 14 m up the tube and look up 38-42 deg:

| Name | Position | Height | Facing | Source | Clothes and pose |
|---|---|---|---|---|---|
| Teen | (219.13, -94.89) | 1.58 | 130 deg | lidar: 3 returns, 1.32 m above the lawn, on both flight days | teal-green tee, turquoise jeans, white sneakers, grey cap (HMdb 2023), left hand at the chest, right arm down (2015+, 2023) |
| Father | (222.25, -91.85) | 1.74 | 170 deg | lidar: 4 returns, top 1.49 m | pale-yellow long-sleeved collared shirt, charcoal trousers, dark skin, short black hair. His right hand holds the child's left (2006 photo from behind, 2014 night). |
| Child | (221.66, -92.07) | 1.06 | 165 deg | 0.62 m to the father's right, a little ahead. The 2008 photo gives the height ratio (~0.65 of the father). | red long-sleeved shirt, light-blue jeans. The left arm reaches up to the father's hand (IK). |

## Model and budgets

`build.py` writes collection `WALKING_TO_THE_SKY`. Its children:
- `_MASSING`: the tube (32 sides, ~450 triangles; the shadow caster and the collider), coarse 4-6-sided stand-ins inside the walkers (shadow only, `cm_collide = 0`), and stand-ins inside the onlookers (shadow and collider).
- `_FIGURES_DETAIL`: the walkers. They are out of reach, so they never collide.
- `_GROUND_FIGURES`: the onlookers' render meshes (`cm_collide = 0`; their stand-ins collide).
- `_BASE_DETAIL`: `SIGN_1` (the plaque), the plaque frame and the uplights.

Walkers use 10-sided limbs; onlookers use 12. The total stays under 16k triangles so the LOD1 far shell
(`src/heroes/proxies.ts` SHELL_BUDGET) keeps the figures.

From `hero/stats.json` and `hero/pack.json`: 15,444 visual triangles, 28 materials (8 meshes after the pack),
shadow proxy 1,928 triangles, collider 752, glb 158 kB. Collision walk in the app (`scripts/probe.mjs`): from the
east into the tube, the player is deflected around it. From the north the child and father stop the walk. From the
west the teen stops it at x 218.8. Walking east under the leaning tube at y -98.5 passes freely.

## Changes from the first (overnight) version

- Walkers now stand perpendicular to the tube (they were gravity-upright with a lean), on the lidar band positions.
- The axis is refit to every lidar return within 30 m (`extract_lidar.py`) instead of `points_above.npz`. Base (221.6, -95.5) -> (221.71, -95.34), 75.0 -> 75.2 deg, bearing 150.1 -> 151.7.
- The radius is re-derived from photo ratios: 0.30 / 0.11 m -> 0.32 / 0.13 m. The interrupted second pass had 0.42 / 0.26 m.
- New figure generator: proportioned bodies with leg IK, a pelvis and shoulder twist, sleeves, skirts, hair styles, a briefcase, and hand-holding IK between father and child. Colours and poses were rechecked against the photos above.
- Added the flush plaque (verified wording) and the in-ground uplights.
- The tube itself is the massing, with no hidden duplicate.

## Still uncertain

- Tube radius (+-15 %): it comes from photo ratios, not a drawing.
- The left/right assignment of some walkers' arm swings. Photos show each walker from one side only.
- The exact count and radius of the uplight arc.
- The teen's cap. It appears in 2023 but not in 2008-2017, so it may be a later addition.
- Night: the runtime does not light a standalone hero (`src/render/archLighting.ts` needs a footprint). The uplights do not glow, and the figures are lit only by the general lamp pool.
