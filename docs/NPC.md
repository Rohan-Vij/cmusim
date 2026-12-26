# NPCs: people and traffic

People walk, sit, talk, study, eat, jog, wait for the bus and cross at the lights; cars, buses and delivery vans drive the
streets, obey signals and stop for pedestrians. Everything is decoration around the player: no NPC is networked, and the
signals follow the shared wall clock so all players see the same lights.

## Modules
| Path | What | Owner package |
|---|---|---|
| `src/npc/types.ts` | the contracts between the parts | shared (change it only by adding) |
| `pipeline/build_npc_nav.py` → `public/data/npc_nav.json` | lanes, turns, junctions, walking graph, activity spots | nav |
| `src/npc/nav.ts`, `src/npc/signals.ts` | runtime graph queries and routing; signal phases | nav |
| `src/npc/lamps.ts`, `src/npc/density.ts` | working signal lamps; densities per preset and traffic by hour | nav |
| `src/npc/index.ts` | prepares both parts while the shaders compile and shows them soon after the loader, density per quality and hour, `cmusim.npc` | nav |
| `src/npc/slice.ts` | the preparing work in slices, one at a time: 8 ms while loading, 3 ms once somebody plays | nav |
| `src/npc/cars/index.ts` | `makeCars: MakePart`: traffic simulation, vehicle models, lights, collision | cars |
| `src/npc/people/sim.ts` | `PeopleSim`: fills `PeopleState` (behaviours, avoidance, crossing) | behaviour |
| `src/npc/people/render.ts` | `PeopleRenderer`: draws `PeopleState` (models, clips, looks, props) | people-art |
| `src/npc/people/index.ts` | `makePeople: MakePart`: sim + renderer | behaviour |

## Budgets (Ryzen 4750U integrated GPU, 1080p, a busy street in view)
- All NPCs together: at most 1.0 ms CPU and 2.0 ms GPU per frame at medium, 1.5 ms / 3 ms at high; at most 40 draw calls;
  no allocation per frame; nothing the loading screen waits for (own chunks; their data is fetched and prepared in slices while the driver compiles
  the scene, their programs compile after the first frames). Both parts are to be seen within 3 s of the loader's end.
- At flying height (over ~40 m) people fade to a cheap level and then to nothing by distance; cars stay visible as cheap
  boxes far out, so streets look alive from the air. Flying costs at most 0.5 ms more than without NPCs.
- Shader programs compile in the background (`pipeline.compileLate`) before a part is added to the scene.

## People: motion and bodies
The motion is Microsoft Rocketbox's (MIT; notice in `public/licenses/rocketbox.txt`): `python scripts/fetch_rocketbox.py`, then
`blender -b --factory-startup --python blender/npc_people/build_people.py -- <raw dir>` retargets it
(`blender/npc_people/retarget.py`) and `node blender/npc_people/pack_people.mjs <raw dir> public/models/characters/npc_people.bin`
packs it with the bodies. There is no other motion: what Rocketbox has no clip for is not in `SUPPORTED_ACTIVITIES`
(`src/npc/people/render.ts`).
- Another Rocketbox clip: a line in `CLIPS` of `retarget.py`, then use the name in `src/npc/people/motion.ts`.
- A clip or body from elsewhere: an action or mesh in a .blend file on our skeleton; `blender/npc_people/library.py` documents
  bones, names, loop, speed, contacts, colour slots. The renderer needs no change to replace one.

## People and vehicles: who goes

A vehicle is its box plus a margin to a person (`Body.box`), never a row of circles. On a crosswalk with somebody on it or
coming to it the vehicle waits; elsewhere, or when it cannot stop, the person does. Round a standing vehicle people take the
nearer end when there is a gap, else they wait and say so (`Body.yields`); after 3 s of waiting they always do. A vehicle does
not stop for those, and they step back from the side of one that waits for them (its tail swings out when it turns). After 8 s
of a waiting vehicle the people at the kerb hold back. So no two can wait for each other for good:
`passengers.test.mjs` runs a crowd at four times the density for it.

Among vehicles: who has stood at a junction for 40 s is let in by crossing traffic that can stop for them (most left turns have no
room to wait inside the junction), the longer wait first. A delivery van moves on when the queue behind it reaches the last
junction. A grant to cross lapses when somebody without one changes lanes to in front. Nobody stands for more than 90 s at everyday
density (`sim.test.mjs`).

## Seen from the air

With the camera over 40 m above the ground, or for anybody beyond 120 m, `PeopleSim` moves people along their line every frame and
decides for them about 7 times a second, without avoidance, walls or new floor rays; over ~245 m they stand still, unseen. The
0.4 m between people is made good by the usual pushing apart when the camera comes down, never by a jump. Vehicles that far away
decide 5 times a second, do not look for people and are drawn on straight for up to 1.5 m between two placements. With nobody
within 60 m the renderer updates every 2nd or 3rd frame. Both simulations together: about 0.25 ms a frame in flight
(`flight.test.mjs` checks that nobody in reach goes missing).

## Switches
`?npc=off`, `?npc=<density 0..2>`; off under `?bench` and `?cinematic` unless `?npc=` is given.

## Navigation data
- Ids are array indices and change with every build of the file: never store one elsewhere.
- Lanes end at the stop line before a junction or crosswalk; a turn carries a car over it. A crosswalk between junctions is a
  junction of its own (two arms). `yieldTo` lists the turns that go first; `bus` lanes and turns are for buses only.
- `edgeIn` / `edgeOut` are the map edge, or the closed end of a dead-end street (appear or vanish there only out of sight).
- One spot per seat (`at` the middle of the seat, `heading` where the sitter looks, `z` the seat's height); seats of one bench
  or table share `ref`. A door's heading points out of the building.
- `ground(x, y, near)`: pass the walker's present height, or a path under a bridge gives the deck.
- `ground` does not know the floors of building models (arcades, slabs): `floor(x, y, top, reach)` casts a ray for those (15-30 us);
  people go through `Floors` (`src/npc/people/floor.ts`), which remembers them.
- People: every step goes through `PeopleSim.limit`, which keeps any two `APART` (0.4 m) or more between centres.

## Rebuilding
`uv run python build_npc_nav.py` in `pipeline/` (about 3 min) after a change to streets, landscape, buildings, parked cars or
bridges; `--plan out.png x y half` draws a place. The audit it prints lists what still fails: turns under 4 m radius at a few
skewed corners, 38 walks within 0.25 m of an obstacle where there is no other way, and Forbes Avenue under the solid way/535897023 at the map's west edge.
`node --test src/npc/tests/nav.test.mjs` checks the shipped file and the runtime queries.

The buses run to a timetable on their real routes: docs/BUSES.md. After a rebuild also `node scripts/bus-corners.mjs`.

After a rebuild that changes lanes or turns, or a change to buildings, walls or trees along a street: `npm run build`, then
`node scripts/npc-fit.mjs --write` (about 3 min; what each vehicle type fits through, `src/npc/cars/clearance.ts`), build again and `--check`.

## Night
Never empty: `FEW` (`src/npc/people/demand.ts`) and `FEW_CARS` (`src/npc/density.ts`) are the least people and traffic at any
hour, in any break and weather, about the same on every preset; `?npc=0` still empties the streets. After dark the 50 m cells
with lamps draw more people and the unlit ones fewer (`PeopleSim.glow`). At half past two on the night after Christmas that is some
8 people within 70 m on Forbes, Craig, Fifth or the Cut and a car every 20 s or so (`src/npc/tests/night.test.mjs`).

## A person stays who they are
Body, hair, clothes and colours hang on the seed (`PeopleState.look`, whose low bits say runner or dog walker:
`src/npc/people/seed.ts`) and on the weather somebody came out in, never on what they are doing. The activity only changes what
is carried (bag, cup, phone, umbrella), by a 0.35 s dither. After the weather has really turned (rain, snow, over 3 degrees)
people already outdoors change only where nobody sees it. `src/npc/people/tests/identity.test.mjs` walks up to people and compares.
