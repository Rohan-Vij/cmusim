# CMU Sim controls

Click the page to enter (it captures the mouse); Esc releases it. Keys only move the player while the mouse is
captured. The loading screen prints a short version of this list. Every key does one thing: where the same key is
used twice, the two uses never apply at the same time (for example C crouches on foot and switches the camera in a
buggy).

## Touch screens (phones and tablets)

Phones and tablets get on-screen controls instead (any device whose main pointer is a finger; `?touch` turns them on
anywhere, `?touch=off` leaves them out). Tap the loading screen to enter: there is no mouse to capture. The keyboard
strip at the bottom is hidden; a keyboard still works alongside the controls. The controls hide while a panel (the race
lobby, the full map, the tag box) is open, and come back when it closes. Switching to another app pauses (tap to resume).

| Control | Does |
|---|---|
| Left thumb, anywhere on the left part of the screen | thumbstick: it centres under the thumb. Walk / fly / steer the web; hold it past the ring for half a second to run (the ring turns yellow) |
| Right side, drag | look (Menu > LOOK: slow, normal, fast) |
| Right side, two fingers | pinch: third-person camera zoom |
| Minimap (top left) | tap: full map; drag to pan, pinch to zoom, tap a building; close at the top right (always on screen) or the system back gesture |
| Weather button (top left) | the weather and time panel |
| Menu (top right) | MAP (M), VIEW first / third person (V), WEATHER (T), RACE lobby (R), RACE CAR (B), SPRAY CAN (P), CAR VIEW (C, in the car), TAG (G, where the tag tool is), WARDROBE (I), WATCH (N: sit and watch), RUN lock, LOOK speed, GRAPHICS (tap to cycle Auto / Low / Medium / High / Ultra; it applies once you stop tapping, see Graphics quality below), SOUND on / off (U; the volume is in the weather panel), FULL SCREEN (where the browser allows it) |

The buttons in the bottom-right corner change with what you are doing; each shows the key it stands for.

| Mode | Buttons |
|---|---|
| On foot | JUMP (Space), SWING (hold: web swing; drag on it to aim; let go to release), ZIP (right mouse), FLY (F), GET IN (E: shows beside a buggy; JOIN at the racing club's booth), CAN (P: shows beside the Fence) |
| Flying | UP (Space), DOWN (C), LAND (F), FAST (Shift, a toggle) |
| On a web | BOOST (Space), SWING (keep holding), ZIP |
| In the race car | the stick only steers; DRIVE (W), BRAKE (S: brake, then back up once stopped; DRIVE while rolling backwards stops it and pulls forward), DRIFT (Space: the handbrake), GET OUT (E; in a street race RESET, back on the road); Menu > CAR VIEW (C) switches the camera, CAR LIGHTS (H) the headlights |
| Racing | the stick steers (the buggy holds its line while a pusher has it); PUSH (W): tap on each beat while a pusher has the bar, and it pulses green in a hand-off zone's green, where the green beat hands off; with no pusher, hold it to push yourself along under 15 mph. BRAKE (Space), REVERSE (S: brake, then back up once stopped). Menu > LOBBY to leave. The beat meter and the hand-off prompt sit above the buttons in portrait and between the thumbs in landscape |
| Spray can | SPRAY (hold to spray at the ring; drag on it to aim, at half the look speed), COLOUR (shows the paint colour; opens the tray), JUMP, DONE (P: put the can away) |

Painting by touch (the spray can out, at the Fence):

| Touch | Does |
|---|---|
| A finger on the Fence (right of the thumbstick's side) | sprays exactly where it touches, and follows the finger as it moves; the camera stays still. Lift to stop |
| SPRAY, held | sprays where the ring is (the centre of the view, or where the third-person aim lands); dragging the thumb on it aims |
| COLOUR | opens the tray: 8 colours, the custom colour (the system colour picker) and the 4 nozzles. A colour closes it; a tap beside it closes it too |
| The ring | where the paint lands, in the paint colour and the nozzle's size (filled while spraying); dashed with "aim at the Fence, within reach" when the aim isn't on paintable Fence |
| Right side, drag off the Fence | look, as on foot |

There is no undo (nor on the desktop).

## Moving

| Key | On foot | Notes |
|---|---|---|
| W A S D (or arrows) | walk | |
| Shift | run | |
| Space | jump | buffered, with a little coyote time |
| C / Ctrl | crouch | fly: down |
| F | fly on / off | Space up, C down while flying; leaving flight slows you to a run and you steer freely until you land; no effect in a buggy or on a web |
| Mouse | look | |
| V | first / third person | remembered between visits |
| I | wardrobe: your character's look | body (skin tone, height, build, shape, age), face, hair, top (with patterns), bottoms (a kilt in four tartans, Carnegie first), shoes, headwear (beanie, cap, a Sikh pagh in the Patiala Shahi style, with a fifty in any of nine colours, or a dumalla, hijab, a raised hood), glasses, bags, scarf, gloves, headphones, lanyard; a turning preview (drag it; BODY / FACE), RANDOM, UNDO (Ctrl+Z) and RESET. Changes show at once, are remembered and other players see them. I, Esc or the X close it; the loading screen's `> look [ wardrobe ]` line opens it too |
| Wheel | third-person camera zoom | |

## Web swing

| Key | Does |
|---|---|
| Hold left mouse | fire a web at what the crosshair points at (a wall, roof edge or tall tree crown in reach and above you); pointing at the sky or something out of reach picks the best anchor ahead instead. Keep holding to chain webs; release to let go with your momentum. On the ground it hops first. Nothing in reach: nothing happens |
| Right mouse | web zip: pull straight to the aimed point, perching on a roof edge when there is one |
| Space on the rope | jump boost (biggest at the bottom of the arc) |
| Space on a wall | push off (hitting a wall in the air sticks to it briefly) |
| W / A / S / D | W pumps and shortens the rope a little, A / D carve the swing left / right, S brakes |

Landing hands you back to walking. Not while flying, with the spray can out or with the race lobby open.

## Buggies

| Key | Does |
|---|---|
| B | put Carnegie Mellon Racing's electric race car in front of you (on a road, path or plaza; it lines up with the road). Buggies are for the race (R) |
| Backspace (phone: Menu > CLEAR CARS) | clear every empty car. They also go by themselves: 45 s after you leave one more than 40 m behind, 3 minutes when you stay nearer (never within 6 m), and the oldest when a fourth would stand about. Tyre marks fade after a minute. A race's own cars stay |
| E | get in (within about 2 m) / get out. E on a tipped buggy stands it back up first |
| W | drive: the race car pulls to about 70 mph and rides up curbs. Its wing flaps move by themselves: flat on a straight (less drag), closed in corners (more grip), up as an air brake. Rolling backwards in free play, W brakes the roll and pulls forward |
| S | brake; once stopped, hold to back up (up to 3 m/s; in a race too) |
| Space | the race car's handbrake: locks the rear wheels and swings the tail round; a buggy's brake |
| A / D | steer |
| C | chase camera / driver's eye. The race car always starts in the driver's eye, which has a rear-view mirror at the top; the chase camera has none. The buggies start behind |
| Grip | the race car's tyres can only do so much at once. Turn too hard for your speed and the front runs wide; brake or lift in a bend and the tail comes loose. Rain, snow, grass and gravel have less grip |
| H | the race car's headlights on / off; until you press it they come on by themselves at dusk and in rain or snow |
| Mouse | swing the chase camera around (it settles back behind) |

## The Fence (on the Cut)

| Key | Does |
|---|---|
| P | take out / put away the spray can |
| Hold left mouse | spray where the crosshair points (within reach of the Fence) |
| 1 to 8 | palette colours |
| 9 | the custom colour (the picker in the panel works while the mouse is released) |
| [ and ] | nozzle size (4 sizes) |

The can is in your avatar's right hand (first person: at the lower right of the view) and the spray flies from its
nozzle to where you aim; the aim itself is the crosshair. Other players spraying hold a can and spray in their colour.
Paint is shared through the multiplayer server and kept there; offline it stays on your screen.

## The Carnegie Mellon Racing booth (on the Cut)

A table under a black and red canopy on the lawn south of Walking to the Sky, by the walk that crosses the Cut.

| Key | Does |
|---|---|
| E | near the table or the sign: open the club's panel (a car within reach comes first: E gets in) |
| in the panel | the "Open the join page" link opens https://www.carnegiemellonracing.org/join-us in a new tab, only when you press it. Tab and Enter work. B ("Drive the car") puts a race car on the walk before the table and turns you to it; Esc, E, the X or a click beside the panel close it |

The address is the "Join us" page in the menu of the club's own site. The QR code on the sign holds the same address.

## Race mode (the Sweepstakes course in Schenley Park)

| Key | Does |
|---|---|
| R | open / close the race lobby (solo time trial, create, join, start, leave, leaderboard). The lobby frees the mouse |
| Esc | close the lobby |
| CMR street race (lobby tab) | one 2.5 mile lap for the race car through Oakland and campus, in real traffic: Forbes, Morewood, Fifth, Bigelow, Schenley Dr, Tech St, Margaret Morrison. You drive as usual; pass each lit gate in order. On the screen: the leaderboard with the gaps to the leader (left), your time and last splits (right), the next turn under the mirror. Red arrows lie on the road (every 20 m on a straight, every 5 m into a turn) and amber arrows hang over each turn, above the traffic. E puts you back on the road at a standstill, R > Leave ends it. The traffic is each player's own, so racers do not meet the same cars |
| W | while a pusher has the bar: tap on each beat of their stride (the beat meter at the bottom shows the beats coming); the green beat in a hand-off zone hands the buggy to the next pusher. With no pusher on: hold to push yourself along, under 15 mph |

On the grid you sit in a buggy, held until GO. A/D steer, Space brakes, S brakes then backs up once stopped; the pushers push on the hills.
E doesn't get out during a race: R and Leave does (that is a DNF once the race is running).

W is one thing at a time. While a pusher has the bar it is the stride key; with no pusher (after a stop, or wherever
you've come to a halt off the hills) it is your own shove, as strong as backing up and gone at 15 mph. The small W
by the mph lights while the shove works.

While a pusher has the bar the buggy holds its line through the bends, so your hands are free for the beat. Steer
and it goes where you steer (the harder you steer, the less it helps), and it then holds the line you steered to. The
help eases out when the pusher lets go: the free roll and the Chute are all yours.

The pushes are yours to time. Every third footfall of your pusher is a beat, about 0.5 a second as Hill 1 pushes off
and up to 1 a second as the buggy picks up speed. One tap within 150 ms of a beat is on the beat (within 70 ms:
PERFECT), at most 30 % of the gap between beats either side, and pushes harder, up to 110 % of the usual push on a
steady run of them. A missed beat, a tap off the beat or two taps on one beat (mashing) all ease the push down toward
60 %. Your pusher drives harder on a streak and stumbles through a run of misses.

The hand-off is a beat too. Each hand-off zone (Hill 1 -> 2, 3 -> 4, 4 -> 5) lies between two white lines across the
road, 45 ft apart, and its green is the middle two thirds. The first beat that lands with the buggy in the green is
drawn green and tall on the beat meter: tap it on the beat and the next pusher, running alongside, takes the bar
(PERFECT, within 70 ms: a short boost; otherwise a good one). An off-beat tap is just a stride, and the next green
beat can still make it. From 45 m out the prompt over the meter shows the zone (its first sixth, the green, the last
sixth) with your marker sliding along it and a W badge whose ring closes as the green comes; the first hand-off of
each run also gets a "HAND-OFF COMING" callout. Leave the green without an on-beat tap and the old pusher carries on,
tired at 70 %, to the end of the next hill, while the new one drops away. Your hand-offs show under the splits. Add
`?race-auto` to the URL to push the way the bots do: the default push and automatic hand-offs.

What the race shows you (solo time trials and multiplayer races alike):

- **Callouts**: a big banner for a couple of seconds at each phase of the course: START (Hill 1, after the GO),
  HILL 2 (the hand-off at the top of Tech St), FREE ROLL (the pusher lets go: Schenley Drive), CHUTE AHEAD (the
  flagger, 80 m out), THE CHUTE (the turn-in, hard right onto Frew), ROLLOUT (Window 0 at Porter Hall), HILL 3
  (pushers on), HILL 4, HILL 5, FINAL PUSH (the last 60 m), then FINISH with your time, or DNF / DSQ with the reason.
  Each fires once per run.
- **HUD**: position, time, the current phase (red while pushed, amber while rolling), the next checkpoint and how
  far it is, speed; splits on the right.
- **On the road**: red chevrons standing on the racing line every 5 m for the next 120 m, fading past 60 m (amber
  through hard bends), and the next checkpoint lit up with two posts, a bar and a floating arrow.
- **Warnings**: WRONG WAY when you travel (or point, nearly stopped) back down the course; the pushers won't push you
  that way. OFF COURSE when you're more than 5 m off the road, with the side the line is on.
- **Maps**: the course on the minimap and the full map (M) with START, FINISH and the next checkpoint; outside a race
  the full map shows it as a faint dashed line.

## Map and world

| Key | Does |
|---|---|
| M | full campus map (Esc or M closes it) |
| = / - | minimap zoom |
| T | weather and time panel, with the graphics quality picker and the sound volume at the bottom |
| N | sit and watch: a slow camera tour of campus now (see below) |
| U | sound off / on (see Sound below) |

## Graphics quality

The weather and time panel (T) has a Graphics row: **Auto**, **Low**, **Med**, **High**, **Ultra** (Ultra is for powerful
GPUs). On a touch screen it is Menu > GRAPHICS. The choice applies at once, without reloading. The new preset's shaders
compile first, while the old preset keeps running. When that takes longer than a moment (some 10 seconds on a slow
machine, the first time a preset is used) the button pulses and the panel says "Preparing High…"; another choice in the
meantime replaces it. The choice is remembered between visits.

- **Auto** (the default) starts at low on phones, tablets and older integrated GPUs (Intel UHD / HD Graphics), at medium on faster
  integrated ones (Radeon, Iris, Apple M) and at high on other GPUs. The first time
  you stand still after everything has loaded it times a few frames, and moves one step up if the next preset should run
  smoothly (or down if this one doesn't), with a note that offers UNDO. The new preset swaps in while you stand still. The
  result is remembered for the device until the game is updated. Auto never picks ultra. The button shows what Auto picked, e.g. "Auto (low)".
- In Auto, if the game runs under about 24 fps for 5 seconds, it drops one step (ultra, high, medium, low; never below
  low, at most one step every 30 seconds) and says so in a small note at the top of the screen: UNDO goes back up and
  KEEP stays down, and both make that a fixed choice. Ignore the note and Auto stays on. The first 10 seconds after
  loading, a quality change, a teleport or switching tabs don't count, nor does the time while a panel is open. A
  level lowered this way lasts until the tab is closed.
- A preset you pick stays fixed: no automatic changes.
- `?quality=low|medium|high|ultra` in the URL overrides the saved choice on every load (the picker still works).
- Developers: `?slowframes=50` adds 50 ms to every frame (a slow GPU, to watch the step-down);
  `?autostep=on|off` forces the step-down on (it is off under `?bench`, `?stress`, `?cinematic` and automated browsers)
  or off. `cmusim.graphics.debug()` in the console shows the measured fps and the grace left.

## Sound

Sound starts with the click (or tap) that enters. U turns it off and on; the weather and time panel (T) has the volume
slider, a mute button and the sound credits. Both are remembered between visits; while muted no sound is loaded at all.
It is silent on the pause screen and in a hidden tab.

You hear your steps (concrete, asphalt, brick, grass, gravel, wood, snow, wet ground; walking, running, crouching, landing), other
people's steps near you, cars, buses and the train going by, the murmur where people gather, birds and insects by season and
hour, wind, leaves, rain and thunder, buggy wheels, the web, the spray can, the fountains and the boiler plant's steam. The rush of air
while flying settles after half a minute.

## Sit and watch

Leave the game alone for a minute (no key, mouse, wheel or touch) while you are walking or standing in the world and
the camera slips away from you and tours the campus: slow aerial drifts, gentle orbits round the Cathedral of Learning,
Hunt, Hamerschlag, the College of Fine Arts, Gates, Tepper and more, street-level moves along Forbes, Craig, the Cut
and Schenley Drive, and low shots across the lawns, each 11 to 14 s, shuffled, with a dip to black between them and the
place's name in the lower left. Your time of day and weather stay as they are. N (or Menu > WATCH on a touch screen)
starts it at once.

Any input brings you straight back: a key, a click, the wheel, moving the mouse, a tap. That first input only returns
you (it doesn't jump, walk, turn, click or fire), and you are back exactly as you were: the same view, first or third
person, the mouse still captured. Your character stands where you left it the whole time, and other players see you
standing there. Esc releases the mouse as usual (the pause screen).

It doesn't start with a panel or menu open (wardrobe, map, weather, race lobby, name, tags), on the pause screen,
during a race, in a buggy, on a web, flying or with the spray can out. The pause screen's `> idle [ sit and watch: on ]`
line turns the automatic start off and on (remembered); N still works. `?idle=<seconds>` changes the delay for testing
(`?idle=5`), `?idle=0` turns the automatic start off.

## Tools

| Key | Does |
|---|---|
| G or middle-click | tag what is under the crosshair (feedback tool) |
| L | list tags |
| ` (backquote) | height-source debug view (was B before the buggies) |

## Cinematic preview (`?cinematic` only)

Space play / pause, arrows step a frame (Shift: 1 s), PgUp / PgDn or [ ] change shot, 1 to 9 jump to a shot,
Home / End, X letterbox, O guides with the 9:16 crop, C free camera, K print the camera as a keyframe, H hide the
scrub bar. See `docs/CINEMATIC.md`. These keys only work in that mode.
