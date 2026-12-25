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
| `src/npc/index.ts` | loads the chunk after the loader finishes, density per quality and hour, `cmusim.npc` | nav |
| `src/npc/cars/index.ts` | `makeCars: MakePart`: traffic simulation, vehicle models, lights, collision | cars |
| `src/npc/people/sim.ts` | `PeopleSim`: fills `PeopleState` (behaviours, avoidance, crossing) | behaviour |
| `src/npc/people/render.ts` | `PeopleRenderer`: draws `PeopleState` (models, clips, looks, props) | people-art |
| `src/npc/people/index.ts` | `makePeople: MakePart`: sim + renderer | behaviour |

## Budgets (Ryzen 4750U integrated GPU, 1080p, a busy street in view)
- All NPCs together: at most 1.0 ms CPU and 2.0 ms GPU per frame at medium, 1.5 ms / 3 ms at high; at most 40 draw calls;
  no allocation per frame; nothing on the critical load path (own chunks, fetched after the first frame).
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

## Switches
`?npc=off`, `?npc=<density 0..2>`; off under `?bench` and `?cinematic` unless `?npc=` is given.
