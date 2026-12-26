# Bounced light

Walls, roofs and lawns take sky light away from the places near them and throw some light back in their own colour. Before this,
every surface got the ambient light of open country. A grid baked offline now says how much sky each place sees and what
its surroundings return; the live sun, clouds, night and snow are multiplied in at run time.

## Choice

The sun follows the clock and the weather is live, so a plain lightmap can't be used. Numbers for the 1600 x 1060 m campus
("est." = worked out on paper, the rest measured):

| | Download | GPU memory | Reads per pixel | Bake | Quality at walking height | Leaks |
|---|---|---|---|---|---|---|
| Full 3D probe grid, 3 m, absolute heights (33 layers, est.) | 8+ MB | 25+ MB | 2 | 20+ min | good, most probes in the air or underground | low |
| One 2D layer near the ground (est.) | 0.5 MB | 1.5 MB | 2 | 1–2 min | good on the ground, wrong up the walls and on decks | high at walls and roofs |
| Values per vertex of the hero meshes (est.) | 5+ MB, all models exported again | 10+ MB | 0 | 10+ min | needs dense vertices; nothing for the ground, procedural buildings, people | none |
| **Six layers that follow the ground (chosen)** | **1.89 MB** | **6.4 MB** | **2 on walls and paving (1 far away and on medium), 0 elsewhere** | **4 min 40 s** | good; layers are close together near the ground | low (below) |

The chosen grid is the 3D grid with its probes only where people look: 0.6, 2.1, 4.7, 9.2, 17 and 31 m above a smoothed
ground height. It fades out between 30 and 45 m, above which today's light stays.

## What is stored

`public/data/bounce.bin` (`src/render/bounceGrid.ts` is the format; deflate-compressed, unpacked in a worker):

- **vis**, every 3 m: sky seen by a surface facing up, the mean of upright ones, and the lean toward x and z.
- **lit**, every 6 m: light returned per unit of sky light, its red and blue shares, and the light returned for the sun. The sun's part
  was traced for 21 places of the sun (three seasons, seven times of day) and is stored as a mean and 6 principal parts.
- **base**: the ground height the layers stand on (slice 0 of the vis texture).

Rays that end within 1.5–3 m on a building count a fifth, because the screen-space AO already darkens there.

## At run time

`src/render/bounce.ts` loads the file after the first frames, uploads a slice per frame and fades the effect in over 2.5 s. When
the sun has moved 1.2 degrees (about 5 minutes) the sun's part is blended again, 450 probes
or 32 rows of upload a frame, over about 650 frames. Weather needs no
texture work: `bounceLight()` turns `env` into three colours. `CM_BOUNCE` (`src/render/bounceChunk.ts`) then:

1. looks the grid up 1.25 m in front of the surface, so a wall never reads the probes behind it;
2. scales the sky's share of the ambient light by (sky seen here / sky seen in the open);
3. adds what the surroundings return, in their colour;
4. dims the sheen of rough surfaces the same way.

Where that happens depends on the surface, for speed (measured per kind on the integrated GPU):

- **Terrain and grass**: per vertex (the terrain has one every 1 to 4 m). Two reads, and no texture unit of the fragment shader.
  Fades out from 150 to 230 m (medium: 110 to 170 m); tufts that don't stand read nothing.
- **People, vehicles, small lit things**: per vertex, three reads.
- **Walls, roofs, paving, furniture**: per pixel, two reads (sky seen; light returned), the height over the ground comes from the vertices.
  Walls and people fade back to the open light from 55 to 85 m (medium: 22 to 38 m) and read nothing beyond. The
  second read costs most (0.2 of the 0.6 ms at the Mall), so from 14 to 26 m it gives way to the campus mean of the returned light, worked
  out during the sun's blend. Medium has only that mean. Deep
  shade gets a smaller share of it (0.4 where no sky is seen, all of it from a quarter of the sky on), as in the baked grid.
  Paving fades with the terrain it lies on, on medium with the walls.
- **Crowns, plants, trunks, glass**: not at all. Crowns stand clear of walls and have shade of their own, and their vertices cost more
  than everything else together. Glass is nearly all reflection.

Low doesn't compile any of it or load the file. Cinema applies it at once instead of over several frames.

The old ambient level was tuned with no occlusion, so the full amount would darken the campus by a quarter. `DEPTH`, `LIFT` and the
gains in `src/render/bounceLight.ts` hold the mean near where it was; change the look there, no bake needed.

## Baking

    npm run bake:bounce                                        # whole campus, no GPU, two low-priority threads
    npm run check:bounce                                       # exit 1 when the file is older than its inputs
    node scripts/bounce-bake.mjs --area 60,-120,150 --out f    # 150 m around a point, about a minute
    node scripts/bounce-check.mjs --area 60,-120,150 --worst   # against traced light: errors, leaks, change of the mean

Bake again after a change to a hero model, `buildings.json`, the terrain, ground colours, landscape walls, trees or bridges. A stale
file does no harm except near what changed.

## Accuracy

Random places seen from eye height, `bounce-check` against 200 rays each (Forbes and the Tepper Quad, Purnell and the Cut, the Mall):

- Sky seen: rms error 0.03–0.04 on the ground, 0.06 on walls, 0.01 on ceilings.
- Leaks (truly dark, but at least 0.2 too bright in the grid): 5 of 136 dark ground places, 48 of 581 on walls, 0 of 186 on ceilings.
- Sky seen from the ground: about 0.9 in the middle of the Tepper Quad lawn and the Cut, 0.1–0.25 in the Purnell arcade, 0–0.05 deep in the Gates undercroft.

## Limits

- Plants in a dark passage stay as bright as in the open.
- Trees don't take sky away (the canopy shade does that); their crowns let 45 % of the sun through in the bake, all year.
- Lamps and lit windows don't bounce.
- Details under about 3 m (thin walls, benches, vehicles) are the AO's job.
- Colours are baked: autumn leaves and the winter lawn don't change the tint, snow does.
