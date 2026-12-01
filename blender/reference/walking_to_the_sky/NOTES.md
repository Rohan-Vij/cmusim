# Walking to the Sky (Jonathan Borofsky, 2006)

A stainless-steel tube on the Cut, just south-east of Warner Hall, with seven figures walking up it and three on
the lawn looking up. It is a standalone hero: `data/heroes/walking_to_the_sky.json` (`osm: node/1704446281`,
`standalone {x, y}`), so `pipeline/build_buildings.py` emits a model-only entry and the hero manager loads the glb.

## Rebuild

```
"<blender.exe>" -b --factory-startup --python blender/reference/walking_to_the_sky/src/build.py
node scripts/hero.mjs export walking_to_the_sky
node scripts/hero.mjs pack walking_to_the_sky
node scripts/hero.mjs manifest walking_to_the_sky
cd pipeline && CMUSIM_RAW=<main>/data/raw uv run python ../blender/reference/walking_to_the_sky/src/measure_lidar.py
cd pipeline && uv run python build_buildings.py
```

## Measurements (2024 USGS lidar, `src/measure_lidar.py` -> `hero/verify.json`)

| | lidar | model | published |
|---|---|---|---|
| base | OSM node 221.59, -95.46; a 2 m return 0.4 m off the axis | 221.6, -95.5, ground z 16.29 | in front of Warner Hall |
| tip | 4 returns at 225.5, -102.3, z 45.65 (29.4 m above ground), 0.1-0.3 m off the axis | 225.52, -102.33, 45.65 | |
| length / angle | free line fit 74.3 deg, bearing 150.8 | 30.40 m, 75.0 deg, bearing 150.1 | 100 ft, 75 deg |
| walkers | 7 clusters, tops at 6.1, 12.3, 14.9, 18.3, 20.9, 23.6, 27.2 m above ground | head tops within 0.07 m of each | 7 on the pole |
| onlookers | nothing kept below 1.5 m | 3 on the lawn west / north of the base | 3 on the ground |

Tube: 0.6 m across at the base tapering to 0.22 m (Street View proportions against the figures), 24 sides,
sunk 0.8 m below the lawn.

## Figures (stylized; clothing from Street View 2013 / 2017)

Bottom to top: white shirt and green trousers (reaching up); grey sweater, crouched; a girl in red (0.74 scale);
khaki; blue shirt; white blouse and dark skirt (arms out for balance); dark suit (reaching up). The onlookers: green
shirt and jeans next to the tube, yellow shirt shading the eyes, charcoal coat pointing up. Each walker stands on
the tube's top line with the feet a stride apart along it. The onlookers' positions are approximate (Street View).

## Budgets (`hero/stats.json`, `hero/pack.json`)

6,602 visual triangles (19 materials, merged to 1-2 draws at runtime), shadow proxy 1,050 (from
`WALKING_TO_THE_SKY_MASSING`: a 10-sided tube and 4-sided stand-ins inside each figure), collider 1,614 (tube and
onlookers; the walkers are `_DETAIL`, out of reach). A collision walk into the tube stops at x 221.08.
