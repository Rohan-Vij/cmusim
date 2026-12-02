# CMU buggies: research notes and dimensions

What the five variants in `src/vehicles/variants.json` are based on. The glbs are built from that file by
`blender/vehicles/build_buggies.py` (headless Blender), and the runtime physics reads the same numbers.

## What a buggy is (sources)

- **Unpowered, pushed and gravity-rolled.** The buggy is pushed up Hills 1 and 2 of Tech Street, rolls freely
  down and around Schenley Drive (the freeroll), takes a hard right onto Frew Street (the Chute), then is pushed
  up Hills 3 to 5. The course is about 0.84 miles. Five pushers per team. Internal propulsion and energy storage
  (flywheels and the like) are banned.
  Sources: [cmubuggy.org/reference](https://cmubuggy.org/reference),
  [CMU Sweepstakes rules](https://www.andrew.cmu.edu/user/buggy/Chairmen/Rules.html),
  [CMU News, 2019](https://www.cmu.edu/news/stories/archives/2019/april/spring-carnival-buggy.html).
- **Speed.** Up to about 35 to 40 mph (15.6 to 17.9 m/s) on the freeroll. Dampeners slow new drivers' early rolls.
  Sources: [cmubuggy.org/reference](https://cmubuggy.org/reference),
  [MCS news, 2025 (Apex driver)](https://www.cmu.edu/mcs/news-events/2025/0402-go-inside-buggy-with-apex-driver-maggie-blair),
  [CMU News, 2026 (Balsa)](https://www.cmu.edu/news/stories/archives/2026/april/knock-on-wood-a-different-spin-on-carnegie-mellons-buggy-race).
- **Driver.** Lies prone, face forward, low to the ground. Drivers are small (often under 5 ft 3 in), harnessed at three
  or more points, and see out through a small clear polycarbonate windscreen. Rules on helmet cut-outs: up to 1.5 in
  high x 5 in wide at the front.
  Sources: [CMU Today, 2005](https://www.cmu.edu/cmtoday/issues/april-2005-issue/feature-stories/going-buggy/index.html),
  [Sweepstakes rules 6.2 to 6.12](https://www.andrew.cmu.edu/user/buggy/Chairmen/Rules.html).
- **Wheels.** Three, the norm today. Typical buggy wheels are about 6 in (15 cm) in diameter. Two layouts:
  standard (forward) trike, with 1 front and 2 rear wheels and the front wheel inside the driver's compartment;
  and reverse trike, with 2 front and 1 rear wheels, usually with wagon or Ackermann steering. No suspension:
  the ride is bumpy, "just an inch off the ground".
  Sources: [Buggy Designs (cmubuggy.org)](https://cmubuggy.org/news/?p=7958),
  [CMU News, 2026](https://www.cmu.edu/news/stories/archives/2026/april/knock-on-wood-a-different-spin-on-carnegie-mellons-buggy-race),
  [cmubuggy.org/reference](https://cmubuggy.org/reference).
- **Shell.** A composite shell: fibreglass, carbon fibre or Kevlar and epoxy, wet-laid over a mould. Nose and
  tail have a minimum radius of curvature, and flat tails sit at 45 to 90 degrees to the ground. There is a pushbar
  with a handle (about 8 in x 1 in recommended). The rules allow up to 15 ft long and 6 ft wide (pushbar included),
  but real buggies are far smaller than that.
  Sources: [Sweepstakes rules 6.6, 6.9](https://www.andrew.cmu.edu/user/buggy/Chairmen/Rules.html),
  [cmubuggy.org composites guide](https://cmubuggy.org/files/composites/composites-101-2025.pdf).
- **Brakes.** Brakes must self-release. The capability test is to stop from 15 mph within a speed-table distance of
  35 to 62 ft, staying within 15 degrees of the centre line. The buggy must also stay laterally stable: no tipping or
  lifting a wheel in corners.
  Source: [Sweepstakes rules 6.1, 6.7](https://www.andrew.cmu.edu/user/buggy/Chairmen/Rules.html).

No source online gives exact shell dimensions or weights per buggy. The numbers below are estimates that fit
the facts above: a prone driver up to about 1.6 m tall, 15 cm wheels, about 2.5 cm of belly clearance, and the
task brief (2.5 to 3.2 m long, 0.6 to 0.9 m wide, top 0.6 to 0.8 m). The shells are lower than that top range
because only the driver's raised head sets the height. Imagery was used as reference only. Nothing from it is in
the repo, and no team logos or liveries were copied: the colours and stripes are generic.

## Variants

| id | layout | L x W x H (m) | belly | wheels (diameter) | wheelbase / track | mass with driver | Cd | tip limit |
|---|---|---|---|---|---|---|---|---|
| comet | reverse (2F 1R) | 2.90 x 0.64 x 0.60 | 3.5 cm | 15.2 cm | 1.95 / 0.46 | 84 kg | 0.18 | 0.78 g |
| kestrel | forward (1F 2R) | 3.10 x 0.66 x 0.64 | 3.0 cm | 15.2 cm | 2.10 / 0.36 | 90 kg | 0.20 | 0.67 g |
| viper | reverse | 2.70 x 0.60 x 0.56 | 3.0 cm | 14.0 cm | 1.80 / 0.42 | 78 kg | 0.17 | 0.77 g |
| nova | forward | 3.00 x 0.74 x 0.70 | 4.0 cm | 16.0 cm | 1.95 / 0.42 | 97 kg | 0.22 | 0.71 g |
| frost | reverse | 2.80 x 0.62 x 0.58 | 3.5 cm | 15.2 cm | 1.90 / 0.44 | 83 kg | 0.18 | 0.75 g |

The test `every variant` in `src/vehicles/tests/buggy.test.mjs` checks every tip limit against the 0.5 to 1 g band.
Liveries: comet is cobalt with a white centre stripe and a yellow nose; kestrel is crimson with a gold side flash;
viper is lime with black chevrons; nova is purple over orange (two-tone); frost is white with teal and navy
pinstripes. Every variant also has blank race roundels on its flanks.

## Physics constants (src/vehicles/specs.ts, physics.ts)

- Rolling resistance Crr 0.009 (small hard wheels on asphalt). Drag is ½ρ·Cd·A·v², with A the largest shell
  section (Cd·A 0.05 to 0.09 m²). So a buggy released from rest on an 8 % grade gains speed in a way that matches the
  freeroll, and once on the flat it coasts about 100 m from 5 m/s.
- Brake 4.5 m/s². That stops a buggy from 15 mph in about 5 m, well inside the rules' 62 ft. The parking brake
  holds a parked buggy, and a buggy that nobody drives sleeps (no physics cost).
- Steering lock is 0.26 rad at rest. It fades with speed (0.26 / (1 + (v/9)²)) because buggy drivers make small
  steering inputs. Tyre grip is μ 0.85.
- Tipping limit: g · d / h, where d is the distance from the centre of mass to the line through the outer wheels
  and h is the height of the centre of mass. Past it for 0.18 s, the buggy rolls onto its outside and slides to a
  stop (μ 0.45). Space or E stands it back up.
- Push: 1.6 m/s² from rest, fading out by 4 m/s and on grades above 10 %. Pushers start real races. The push is
  there so a buggy can get going on flat ground.
- Bottoming out: the shell's belly line (from the same section function as the model) is checked against the
  ground between the wheels. Any penetration lifts the body and scrapes off speed.

## Rebuild

```
"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python blender/vehicles/build_buggies.py
for f in public/models/vehicles/*.glb; do npx gltf-transform meshopt "$f" "$f"; done
```
Each variant is 3,644 triangles: shell, liner and pushbar 3,036; helmet 224; screen 96; three wheels at 96 each.
Each glb is about 29 kB after meshopt.
