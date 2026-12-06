# Cinematic: the launch video

CMU Sim has a cinematic mode that flies a scripted camera through the campus and renders the launch video frame
by frame. Three things are involved:

| Piece | What it is |
|---|---|
| `scripts/cinematic/shots.json` | The shot list: camera keyframes, time of day, weather, actors, captions, and the cuts (16:9 main, 9:16 vertical). |
| `src/cinematic/` | The runtime, a lazy chunk loaded only with `?cinematic`. It covers preview and scrubbing, the deterministic renderer, depth of field, the overlay (letterbox, captions, title card) and actor placeholders. |
| `scripts/cinematic/capture.mjs`, `encode.mjs` | Render frames to PNG, then encode them with ffmpeg. |

Every frame is a function of its time and nothing else. Frame *i* is rendered at *t = i / fps*. The camera,
the sun, the weather, the actors, the wind gusts, the cloud drift and the shader clocks are all set from *t*
before the frame renders, so a frame comes out the same whether it is rendered first, last or on its own.

## Preview

Open the app with `?cinematic`. The integrator's hookup is in "Hookup" below. Useful parameters:

```
/?cinematic                         plays the main cut from the start, looping
/?cinematic&shot=3                  starts at shot 3 (1-based), or &shot=cut-golden
/?cinematic&cut=vertical            the 9:16 cut, framed in the window
/?cinematic&shot=5&t=2.5&paused     a specific moment, paused
/?cinematic&quality=ultra           what the render uses (slow on the laptop; the preview keeps whatever quality the page loaded with)
/?cinematic&shots=/my-shots.json    a different shot list (served from public/ or any URL)
```

Add `&season=autumn&date=2026-10-17&live=0` to match the render. The capture script sets these from
`shots.json` (`defaults.season`, `defaults.date`). The season of the trees is fixed when the page loads.

Keys while previewing:

| Key | Action |
|---|---|
| Space | play / pause |
| ← / → | one frame back / forward (pauses) |
| Shift + ← / → | one second |
| PgUp / PgDn, `[` / `]` | previous / next shot |
| 1–9 | jump to shot N |
| Home / End | start / last frame of the current shot |
| X | letterbox on / off |
| O | guides: thirds, 90 % title-safe, and the 9:16 crop of the vertical cut |
| C | free camera: fly with the normal controls (click to lock the mouse) |
| K | print a keyframe for the current camera to the console (and the clipboard) |
| H | hide the scrub bar |

The scrub bar at the bottom shows the shots as blocks sized by duration. Click or drag to scrub. Shots that still
use stand-ins for features in flight (buggy, Fence) are hatched. Hover a block to see what it is waiting for.
Exit by reloading without `?cinematic`. Playback runs in real time while the GPU keeps up. A frame never
advances more than 0.1 s, so a slow preview plays in slow motion instead of skipping, and the render is unaffected.

## Editing shots

`scripts/cinematic/shots.json` is bundled into the chunk, so the dev server hot-reloads it when you save.
After editing, run `node scripts/cinematic/test.mjs`. It validates the file against the real map data
(places, buildings, map bounds) and checks that every frame is deterministic and free of jumps.

### Points

All positions use the sim's local frame: x east, y north, in metres (see `ARCHITECTURE.md`).

| Form | Meaning |
|---|---|
| `[x, y, alt]` | `alt` metres above the terrain at (x, y). This is the usual form. |
| `{"x":…, "y":…, "z":…}` | absolute local height (the `z` of `public/data/*.json`) |
| `"place:the-cut"` | a `public/data/places.json` viewpoint at eye height. `{"ref": "place:fence", "offset": [dx, dy, dz], "alt": 3}` adjusts it. |
| `"model:node/1704446281"` | the centre of a hero's bounding box (here Walking to the Sky), with an optional `offset` |

The fastest way to author a shot is to press C in the preview, fly to the spot and press K. That prints
`{ "t": …, "pos": [x, y, alt], "look": [x, y, alt], "fov": … }`, ready to paste.

### A shot

```jsonc
{
  "id": "cut-golden",                  // unique; used by cuts, ?shot= and --shot
  "title": "The Cut at golden hour",
  "duration": 9,                       // seconds
  "date": "2026-10-17",                // optional, defaults.date otherwise
  "time": { "start": "sunset-25", "end": "sunset+6" },   // or one time; HH:MM[:SS], sunrise±min, sunset±min
  "weather": "clear",                  // clear | partly_cloudy | overcast | fog | drizzle | rain | thunderstorm | sleet | snow | blizzard
  "season": "autumn",                  // optional: ground/grass phenology for this shot only
  "camera": {
    "interp": "catmull",               // catmull (centripetal, default) | bezier (keys may add "in"/"out" handles) | linear
    "timing": "keys",                  // keys: each key at its "t" | constant: even speed along the whole path
    "ease": "inOutSine",               // easing of the shot's time: linear, in/out/inOut Sine|Quad|Cubic, inOutQuint, smooth, smoother
    "keys": [
      { "t": 0, "pos": [236, -110, 1.4], "look": [219, -92, 17], "fov": 46, "roll": 0, "ease": "outQuad" },
      { "t": 9, "pos": [236, -78, 6.5], "heading": 190, "pitch": -5, "fov": 40 }
    ],
    "shake": { "amp": 0.025, "freq": 1.3 },   // deterministic handheld wobble (m)
    "clearance": 0.6                   // never below terrain + this
  },
  "track": { "actor": "buggy-a", "weight": 0.85, "lead": 0.25, "offset": [0, 0, 0.3] },  // aim at an actor
  "dof": { "focus": "look", "aperture": 0.4, "maxBlur": 6 },   // focus: "look" | "actor:<id>" | metres; or false
  "bloom": { "strength": 0.5, "threshold": 0.9, "radius": 0.4 },
  "exposure": 1.05,                    // multiplier on the sky-driven exposure
  "grade": { "saturation": 0.05, "contrast": 0.02, "vignette": 0.05 },   // added to the pipeline grade
  "fade": { "in": 1.5, "out": 0 },     // from / to black, seconds
  "caption": { "text": "Walking to the Sky", "sub": "Jonathan Borofsky, 2006", "at": [0.8, 5.2] },
  "actors": [ … ],
  "placeholder": "what the final capture still needs"
}
```

Key times may be left out, in which case the keys are spread evenly over the shot. `vertical fov` is in
degrees. `roll` is in degrees, and a positive roll tilts the horizon clockwise. A title shot has
`"kind": "title"` and `"card": {"text": "CMU SIM", "sub": "…", "background": "scene" | "black", "type": 0.11, "at": 0, "dim": 0.9, "delay": 0.9}`,
where `type` is seconds per typed character, `at` is how long the scene plays clean before the card starts
(seconds into the cut entry), `dim` is how dark the background gets over a `"scene"` (0..1), and `delay` is the
time from the card's start to its first letter (default 0.3 s on black, 0.9 s over a scene). `credit` adds a small,
low-contrast line at the bottom centre (a music credit) that fades in with the card. The card is
drawn in the loading screen's terminal style: VT323, red phosphor and scanlines.

### Actors

```jsonc
{ "id": "buggy-a", "kind": "buggy", "path": [[-115, -551], [-124, -534], …], "speed": 13, "offset": 75, "start": 0, "color": "#c41230" }
{ "id": "painter", "kind": "avatar", "path": [[171.6, -304.5], [178.0, -306.2]], "speed": 0.95, "face": 195, "anim": "paint" }
{ "id": "fence", "kind": "fence", "path": [[171.1, -306.8], [176.9, -308.3]], "speed": 0.8, "paint": { "rail": "#c41230", "post": "#f4f1ea" }, "lead": 0.35 }
{ "id": "swinger", "kind": "swinger", "path": [[x, y, alt], …], "speed": 15, "webs": [{ "u": [0.07, 0.24], "anchor": [209, -122, 12.7] }] }
{ "id": "painter", "kind": "sprayer", "at": [172.874, -307.306], "heading": 15.2, "color": "#c41230", "amp": 0.5, "phase": 0.2, "prepaint": [[-8.25, -1.95]] }
```

With the real Fence (`cmusim.fence`), `fence` paints its atlas: the actor follows the painter's path at the painter's
speed, and every stroke up to the painter's position along the Fence (+ `lead` m) is on (`src/cinematic/fence.ts`).
Without a path, `progress: [from, to]` (0..1 along the Fence) runs over the shot. `swinger` is the avatar with the
swing's web from the hand to `anchor` (`[x, y, alt]`) between the fractions `u` of the path; clip `swing` while
attached, `fall` in between. Avatars take `costume` (`s<skin>h<hair>`, src/avatar) and an empty `name` (no tag).

`sprayer` is a student spray-painting the real Fence: standing at `at`, facing it (`heading`), can in hand, playing the
avatar's `spray` clip pinned to shot time (`Avatar.pose`). One loop of the clip (1.6 s) is two passes: to the
student's right along the upper rail, back along the lower one, `amp` m either side of `at` projected onto the
Fence; `phase` (s) shifts it. A spray cone and droplets run from the nozzle to where the aim lands, and the paint
goes on there as short strokes through the atlas's splat pass, so a second pass builds the first up. `prepaint`
ranges (along-Fence metres, 0 = the middle) are coated before the shot. Sprayers in one shot share the replay;
after the shot the Fence gets its finished coat back.

Actors move along a smooth, constant-speed curve through `path`, given as local `[x, y]` on the terrain.
`offset` sets the metres along the path at the start of the shot, and `start` is a delay in seconds.
A standing actor uses `at: [x, y]` and `heading` instead of a path. `face` fixes the facing while moving.

Each kind has a placeholder until the real feature registers itself:

| Kind | Placeholder | Replaced by |
|---|---|---|
| `buggy` | a glossy torpedo on three wheels, a few cm off the road | the D2 buggy: `cmusim.cinematic.registerActor('buggy', factory)` |
| `fence` | a thick slab with layers of old paint, gaining a red coat and white lettering as `progress` runs | the D2 Fence: `registerActor('fence', factory)` |
| `avatar` / `person` | a capsule figure in a red hoodie and jeans | `src/avatar/index.ts` (D1), picked up automatically when the file exists |

A factory is `(actor, {scene, shot, ground}) => {object, update(pose, localTime, dt), dispose()}`, where
`pose = {pos: [x, y, z] (three.js world), heading (compass °), speed, travelled, moving}`. Shots that use a
placeholder say so in `"placeholder"`, and the capture prints it.

### Cuts

`cuts.main` is the 16:9 film (`size`, `letterbox` aspect or `false`, and the shot order). `cuts.vertical` is
the 9:16 version, and `cuts.launch30` the 30-second cut (below). `"labels": false` on a cut leaves out the shots'
lower-third captions; title cards still draw. Each entry is a shot id, or
`{ "id", "trim": [start, end], "fov" | "fovScale" }`. A trim keeps the shot's own clock, actors and camera, so a
trimmed entry shows exactly those frames of the full shot. The cut's
`fovScale` (1.45 by default) widens the vertical field of view so the narrow frame still shows the subject.
Check the framing in the main cut's preview with O (the blue box is the 9:16 crop), or preview the cut
itself with `&cut=vertical`.

### The current story (main cut, 71 s at 30 fps)

Every shot uses the real features: the D1 avatar (students walking, a painter, a swinger), the D2 buggies, the real
Fence and the swing's web, the hero buildings, the banners and the string-lit trees of the Cut. Morning first, then
the golden hour into sunset and dusk (2026-10-17, autumn).

1. **dawn-aerial** (7 s, sunrise): high over Forbes Ave from the north-west, fading in from black.
2. **mall-hamerschlag** (6 s): a dolly west down the Mall to Hamerschlag Hall in low morning light; students cross the Mall.
3. **hunt-banners** (5 s): the cardinal banners on the disc-top lamps of the CFA lawn, sliding towards Hunt Library.
4. **swing-cut** (6.5 s, golden hour): a student web-swings down the Cut from tree crown to tree crown (`swinger`).
5. **buggies-schenley** (6 s): two buggies on the freeroll down Schenley Drive, chased by a low drone (`data/race/course.json`).
6. **buggies-chute** (5.5 s): the pair, single file, down the last of Schenley Drive into the Chute, seen from above the
   hay bales. It ends at the apex: past it the race layout (course line, bales, barriers) runs over the grass beside
   Frew Street, not on the road mesh, so a buggy there looks off-road.
7. **fence-paint** (7 s): a student walks along the Fence spraying a fresh cardinal coat over the old blue and green.
8. **cut-golden** (8 s, sunset): Walking to the Sky against the low sun, then down the Cut as its string lights come on.
9. **tepper-sunset** (7 s): a crane up off the Tepper Quad as the sun sets behind the Tepper Building.
10. **dusk-aerial** (7 s): a wide aerial at dusk, the whole campus lit.
11. **title**: "CMU SIM" typed onto the dusk aerial in the terminal style, then a fade out.

The swing, buggy and walker paths were generated from the data (pendulum arcs on the Cut's honey locusts, the
Sweepstakes course polyline with a lateral offset per buggy); they are plain `path` arrays in `shots.json`. Swing
bottoms sit 12.5 m off the trunks so the flights between webs clear the next crowns.

The launch video rendered from this list on 2026-12-02 (main cut, 1920×1080, 71 s, `ultra`, ssaa 1.5) is
`scripts/cinematic/out/main/cmusim-launch.master.mp4` and `.web.mp4` in the worktree it was rendered in (git-ignored).

### The 30-second cut (`cuts.launch30`, 30.0 s, to music)

The short cut for sharing, edited to AC/DC, "It's a Long Way to the Top (If You Wanna Rock 'N' Roll)", 2:10-2:40
(`cuts.launch30.music`; the audio is muxed at encode time with `encode.mjs --audio`, it is not in the repo). The
section runs at 136 BPM: a beat every 0.441 s, bars of 1.765 s, downbeats at 0.82, 2.56, 4.32, 6.09, 7.86, 9.60,
11.36, 13.14, 14.92, 16.65, 18.39, 20.12, 21.91, 23.65, 25.34 s (librosa beat tracking; the snare lands on the odd
beats, so bars start on the even ones). Every cut is on a whole frame (trims are written to 7 decimals, 77 / 30 s,
and `buildCut` snaps lengths within 1/1000 of a frame). No lower-third captions (`"labels": false`).

| Cut time (s) | Entry | |
|---|---|---|
| 0.000-2.567 | **title-open** 0-2.567 | "CMU SIM" alone, centred, typed in within 0.5 s over a bright mid-morning aerial (09:40, partly cloudy) rising north from over Schenley Park along the line of the Cut; the music credit small at the bottom (`card.credit`) |
| 2.567-6.533 | **swing-cut** 0.2-4.167 | the web swing; the second web sticks on the downbeat at 4.32 |
| 6.533-9.600 | **buggies-schenley** 0-3.067 | cut on the biggest hit of the section (6.52) |
| 9.600-13.133 | **buggies-chute** 1.967-5.5 | down into the Chute, ending at the apex |
| 13.133-16.633 | **fence-spray** | two students spraying the Fence (`sprayer`) |
| 16.633-19.233 | **cut-golden** 0-2.6 | Walking to the Sky against the sunset sky (cut on the beat at 19.25) |
| 19.233-21.900 | **cut-lights** 0.5-3.167 | the Cut's string lights switching on |
| 21.900-30.000 | **dusk-title** 0-8.1 | the dusk aerial; "CMU SIM" types on the downbeat at 25.33 as the band drops out, fade out over the last 0.8 s |

v3 also cut two guitar runs (11.33-13.13 s and 20.13-21.90 s) on every note onset to a different hero building: the
`ma-*` and `mb-*` shots, still in the list (each a hero's manifest viewpoint facing away from the low WSW sun, the
camera at 1.1 m tilted 4° up with a small push in). v4 dropped them and gave the time to the Chute, Walking to the Sky
and the string lights. Title cards are centred in the frame (the word, with its sub-line as part of the block when
there is one).

v3 was rendered with `node scripts/cinematic/capture.mjs --serve preview --port 4173 --gpu --cut launch30 --jpeg 95`
(`ultra`, ssaa 1.5, about 10 minutes on the 4750U), then `node scripts/cinematic/encode.mjs scripts/cinematic/out/launch30
--share 25 --audio <the song> --audio-from 130`. v4 was not rendered: it was assembled from frames of earlier captures
with `scripts/cinematic/assemble.mjs` (below). The string lights no longer flare from the air: their minimum
brightness for sub-pixel bulbs fades out between 150 and 300 m (`src/landscape/trees.ts`), which fixed the white
starbursts on the Cut in the dusk aerial.

### The showcase cut (`cuts.showcase30`, 30.0 s, no text)

A tour of the sim's details rather than a launch: no captions, no title card, letterboxed 2:1, rendered on the
`cinema` tier (now the default `quality` in shots.json; volumetric clouds, the reflection probe, coated glass, 8
sub-frames a frame). Each building is shot in its best light, in a different weather:

| Entry | |
|---|---|
| **sc-wtts** | Walking to the Sky at sunset: a helical climb around the leaning tube from the lawn to the top figure against the clouds; opens the cut (fade in 0.6 s) |
| **sc-phipps** | Phipps Conservatory just after sunset: a match cut on the sky, then a crane down between the stairs to the lit dome |
| **sc-cfa** | the CFA frieze in snow, a vertigo dolly zoom (26 m to 11 m, fov 26 to 57) |
| **sc-mellon** | the Mellon Institute in low June sun, gliding along the outside of the colonnade |
| **sc-cmp-hamerschlag / hunt / tepper** | side-by-sides against Google Street View (below): Hamerschlag overcast, Hunt in afternoon sun, Tepper at 09:45 for the morning glint off its curtain wall |
| **sc-wx-clear / rain / fog** | one continuous orbit around the quad path crossing while the live weather goes clear, rain, fog |
| **sc-buggies-schenley**, **sc-buggies-chute** | the buggy race: a low chase beside a buggy on Schenley Drive, then a whip pan at the Chute apex |
| **sc-end** | from low over the Cut, rising and pulling back to the lit campus at dusk, fading out |

The comparison shots are static cameras at the Street View pano's position, heading and pitch (pitch = the URL's
`t` − 90), with a vertical fov of 80 to match the URL's `80y`. Open a pano with
`https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=<lat>,<lon>&heading=<h>&pitch=<p>&fov=80`, read the
resolved `@lat,lon,…,80y,<h>h,<t>t`, and convert with `cd pipeline && uv run python landscape_context.py geo ll2xy`.
Pano positions can be a few metres off (Tepper's camera is offset to put the street tree in the same place).

Render, composite, encode:

```
node scripts/cinematic/capture.mjs --serve preview --port 4173 --gpu --cut showcase30 --jpeg 95 --out scripts/cinematic/out/showcase30-cinema
node scripts/cinematic/sidebyside.mjs scripts/cinematic/out/showcase30-cinema <out dir> <street view dir>
node scripts/cinematic/encode.mjs <out dir> --share 25
```

The capture takes about 65 minutes on the 4750U (run it in chunks with `--from/--to --resume`). `sidebyside.mjs`
puts the Street View screenshot (1920×1080 PNGs named `hamerschlag.png`, `hunt.png`, `tepper.png`, kept outside the
repo) on the left and the sim on the right, both the centre half of the frame with the same slow 4% push, and keeps
Google's "Google Maps" logo from the screenshot on the Street View half.

## Render

Headless runs (SwiftShader) are for checking logic and framing only.

```
node scripts/cinematic/test.mjs                                           # logic, determinism, shots.json validation
node scripts/cinematic/capture.mjs --port 5189 --test --encode            # 3 s headless clip, 480×270, low quality
node scripts/cinematic/capture.mjs --port 5189 --stills "cut-golden@0.3,tepper-sunset@0.8" --scale 0.5 --quality high
```

The final render must run in the real Chrome on the real GPU while holding the exclusive render lock, on a
production build:

```
npm run build
node scripts/cinematic/capture.mjs --serve preview --port 4173 --gpu --encode                    # main cut, 1920×1080
node scripts/cinematic/capture.mjs --serve preview --port 4173 --gpu --cut vertical --encode     # 1080×1920
```

- `--gpu` launches the installed Google Chrome (headed, with a temporary profile and no sign-in) through
  Playwright. It takes the exclusive lock (`scripts/render-lock.mjs --gpu`) and refreshes it every minute.
- Quality and supersampling come from `shots.json` (`ultra`, `ssaa 1.5`). Each frame renders at
  ssaa × 1920×1080 and is downsampled in the page. Larger values multiply the GPU memory needed (GTAO, MSAA 4×).
  Measured on the 4750U (2026-12-02, main cut, 2130 frames): `ultra`, `ssaa 1.5` (2880×1620), `--jpeg 95` runs at
  about 0.5 s a frame, about 20 minutes in all; `ssaa 1` is about 0.22 s a frame. The first frame of each shot
  takes 15-20 s (actors, programs, streamed heroes). PNG frames are about 3 MB each (6 GB for the cut); JPEG 95 is
  enough for the CRF 14 master.
- An outer process can hold the lock and pass its owner in `RENDER_LOCK_OWNER`
  (`node scripts/render-lock.mjs acquire cinematic --gpu` … `release cinematic`); the capture keeps refreshing it
  while it runs and leaves the release to the owner.
- Frames are reused by default. Every rendered frame is also kept in a frame cache
  (`scripts/cinematic/out/cache/<shot id>-<key>/<k>.jpg`, `k` = the shot-local frame), and a capture takes a frame from
  it instead of rendering whenever the key matches. The key hashes the shot's JSON, the render settings (quality, ssaa,
  scale, size, fps, letterbox, labels when the shot has a caption, date, season, image type), the entry's trim and
  length when the shot has a fade or a title card (both are timed from the entry), and the content: the git trees of
  `src/`, `public/` and `index.html` plus their uncommitted changes and untracked files. A re-cut that moves or trims
  shots, or another cut sharing them, renders only the frames it has never rendered. Only frames on the shot's own
  frame grid are cached (a trim starting half a frame in, like 0.75 s at 30 fps, is rendered). `--fresh` renders every
  frame; `--cache <dir>` puts the cache elsewhere.
- `node scripts/cinematic/assemble.mjs <edit.json> [--out <dir>] [--encode -- <encode.mjs options>]` builds a cut from
  frames that exist without rendering anything: `edit.json` lists named frame folders (`sources`) and entries
  `{ "shot", "src", "from", "count" }` (frame ranges), laid end to end as hard links (copies across volumes); a missing
  frame is an error. The result's `capture.json` records where every entry came from.
- `--resume` skips frames already on disk, and `--from N --to M` renders a range. A long render can be split
  across several runs. Frames go to `scripts/cinematic/out/<cut>/` (git-ignored).
- Hero buildings stream at full detail around the camera. Before each frame the page waits until no stream-in
  is pending (`HeroManager.whenIdle()`), and after every cut it renders one throw-away frame.

### The cinema tier

`quality: "cinema"` (in `shots.json` `defaults.quality`, `--quality cinema`, or `/?cinematic&quality=cinema`) is a
render tier for the video only (`src/render/cinema.ts`, its own chunk; the game's `low`…`ultra` never load it). Content
is ultra's; on top of it:

- **Sky**: volumetric clouds (`src/atmosphere/cinemaClouds.ts`): cumulus with flat bases and domed, billowed tops
  (each cloud's height follows its distance in from the footprint's edge, so small ones are low mounds and big ones
  towers, never slabs or spires),
  lit by a light march with multiple scattering (dark bases, silver linings), true parallax as the camera moves, the
  same footprints as the clouds' ground shadows; softer, streaked cirrus.
- **Reflections**: a probe at the camera, rendered every frame from the real scene (sky, clouds, sun disc, buildings,
  trees, street) and prefiltered like the environment, is what glass, windows, metals, puddles and wet paving reflect,
  with Fresnel. Glazing is coated architectural glass (F0 0.35, roughness 0.02) over a dark interior, so by day the
  reflection dominates, and each ~1.5 m pane is slightly tilted and bowed (~0.3°), so the reflection breaks from pane
  to pane like a real curtain wall. Metals (by material name, or on hero buildings any part modelled with metalness
  ≥ 0.15 that isn't rough, e.g. Hunt's aluminium fins) become satin-polished metal (metalness 1, roughness 0.1-0.2).
  The sun glints: on glass and smooth metal its energy spread over a ~0.6° lobe (panel waviness), on vertical metal a
  vertical streak (brushed along the height) wherever the reflection's azimuth meets the sun's; both are shadowed and
  bright enough to bloom. There is no screen-space reflection: the probe is seen from the camera, so a reflection of
  something close to the glass is slightly displaced (parallax), which a moving shot doesn't show.
- **Surfaces**: faint weathering on facades and paving (broad mottle, rain streaks, roughness variation).
- **Shadows and AO**: 4096² cascades and 32 GTAO samples.
- **Sub-frames**: each captured frame is 8 renders averaged, each with a sub-pixel jitter and the sun moved across
  its 0.53° disc: antialiasing on top of the supersampling, penumbrae that are sharp at contact and widen with
  distance, and the clouds' sampling grain averaged away. Everything is recomputed inside the frame, so a frame is still
  a pure function of t.

The preview (`?cinematic&quality=cinema`) shows the sky, reflections and surfaces but renders one sub-frame.

`encode.mjs` writes these files (encode a folder again with `node scripts/cinematic/encode.mjs <frames dir> [--webm]`):

| File | Settings |
|---|---|
| `cmusim-<cut>.master.mp4` | H.264 High, CRF 14, preset slow, BT.709 tagged, yuv420p: the archive/upload master |
| `cmusim-<cut>.web.mp4` | H.264 High, CRF 23, capped at 6 Mbit/s, ≤ 1080 px on the short side, `+faststart` for the site |
| `cmusim-<cut>.webm` | VP9, with `--webm` |
| `cmusim-<cut>.share.mp4` | with `--share <MB>`: H.264, two passes at the bitrate that fits under that size (audio included) |

`--audio <file> --audio-from <s>` puts music under every output: AAC 192 kbit/s stereo (Opus in the webm), exactly the
video's length from that point in the file, faded in over 0.1 s and out over 0.8 s (`--audio-fade-in`, `--audio-fade-out`).

ffmpeg comes from `$FFMPEG`, then `ffmpeg` on the PATH (this machine has `C:\ffmpeg\bin\ffmpeg.exe`, 2022
gyan.dev full build with libx264 and libvpx), then the `ffmpeg-static` package if installed. On a machine
without it, run `winget install Gyan.FFmpeg` or `choco install ffmpeg`, or add `ffmpeg-static` as a devDependency.

## Hookup (src/main.ts, integrator)

One line after `window.cmusim = api` (next to the feedback import):

```ts
if (params.has('cinematic')) void import('./cinematic').then((m) => m.installCinematic(api));
```

The chunk replaces the render loop with its own, which has the same steps in the same order. Systems that
D1/D2 add to `src/main.ts`'s loop (the avatar, remote players, the minimap) should also go into
`api.frameHooks` (an array of `(dt) => void`), which the cinematic calls every frame. Without that they freeze
in cinematic mode. In dev without the hookup, `capture.mjs` loads `/src/cinematic/index.ts` straight from
the dev server.

## How determinism is kept, and where it can break

- `Atmosphere`: `simMs` (the sun), `elapsed` (gusts) and `skyClock` are written from *t*, and the cloud drift
  offset is set as a function of *t*. Weather snaps with `setMode(mode, true)` at each cut, and live weather is
  turned off.
- `RenderPipeline`: `time` is written from *t*. During captures the sky environment map skips its real-time
  throttle, so it is current every frame.
- The env uniforms (`syncEnvUniforms(t)`) drive wind sway, water and the other shader clocks.
- These are private fields, written duck-typed. If one is renamed, frames still render but are less
  reproducible. `Atmosphere.setSimTime(ms)` is used if it is ever added.
- `low`/`medium` bake the cloud panorama progressively, and `high` does too above 80 m, so cloud detail there
  depends on history. `ultra` and `cinema` march clouds live and are exact. `cinema`'s sub-frames, its shadow-only
  pre-pass and its reflection probe are all redone inside each frame (the probe's cube is drawn without the previous
  probe), so nothing carries over between frames. The capture also seeds
  `Math.random`, which covers rain and snow particles.
