# CMU Sim controls

Click the page to enter (it captures the mouse); Esc releases it. Keys only move the player while the mouse is
captured. The loading screen prints a short version of this list. Every key does one thing: where the same key is
used twice, the two uses never apply at the same time (for example C crouches on foot and switches the camera in a
buggy).

## Moving

| Key | On foot | Notes |
|---|---|---|
| W A S D (or arrows) | walk | |
| Shift | run | |
| Space | jump | buffered, with a little coyote time |
| C / Ctrl | crouch | fly: down |
| F | fly on / off | Space up, C down while flying; no effect in a buggy or on a web |
| Mouse | look | |
| V | first / third person | remembered between visits |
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
| B | spawn a buggy in front of you (on a road, path or plaza; it lines up with the road) |
| E | get in (within about 2 m) / get out. E on a tipped buggy stands it back up first |
| W | push (only at walking pace: buggies roll on gravity) |
| S | brake; once stopped, hold to back up (up to 3 m/s; not in a race) |
| Space | brake |
| A / D | steer |
| C | chase camera / driver's eye |
| Mouse | swing the chase camera around (it settles back behind) |

## The Fence (on the Cut)

| Key | Does |
|---|---|
| P | take out / put away the spray can |
| Hold left mouse | spray where the crosshair points (within reach of the Fence) |
| 1 to 8 | palette colours |
| 9 | the custom colour (the picker in the panel works while the mouse is released) |
| [ and ] | nozzle size (4 sizes) |

Paint is shared through the multiplayer server and kept there; offline it stays on your screen.

## Race mode (the Sweepstakes course in Schenley Park)

| Key | Does |
|---|---|
| R | open / close the race lobby (solo time trial, create, join, start, leave, leaderboard). The lobby frees the mouse |
| Esc | close the lobby |
| W | while a pusher has the bar: tap on each beat of their stride (the beat meter at the bottom shows the beats coming) |
| F | in a hand-off zone (Hill 1 -> 2, 3 -> 4, 4 -> 5), when the marker is in the green: hand the buggy to the next pusher running alongside |

On the grid you sit in a buggy, held until GO. A/D steer, S or Space brake; the pushers push on the hills.
E doesn't get out during a race: R and Leave does (that is a DNF once the race is running).

The pushes are yours to time. W is the stride key: the middle finger taps it while the ring and index fingers stay
on A and D, and it is the push key outside races. Every third footfall of your pusher is a beat, about
0.5 a second as Hill 1 pushes off and up to 1 a second as the buggy picks up speed. One tap within 150 ms of a beat
is on the beat (within 70 ms: PERFECT), at most 30 % of the gap between beats either side, and pushes harder, up to
110 % of the usual push on a steady run of them. A missed beat, a tap off the beat or two taps on one beat (mashing)
all ease the push down toward 60 %. The hand-off prompt has no instruction text: the bar's colours and the F badge's
closing ring show when to press. Your pusher drives harder on a streak and stumbles
through a run of misses.

F is the hand-off key: next to D under the index finger, clear of Space (brake) and E (get out, refused in a race).
Each hand-off zone lies between two white lines across the road, 45 ft apart. The
prompt over the beat meter is a quick-time prompt: from 45 m out it shows a bar with the zone's red, amber and green
parts and your marker sliding toward them, plus an F badge whose ring closes onto it at the zone's centre. The first
hand-off of each run also gets a "HAND-OFF COMING" callout. Pressing F before the zone does nothing except a "TOO SOON"
nudge. Press F while the marker is in the green (the middle third; the badge pulses green and says NOW) for a
PERFECT hand-off, which gives a short boost. Elsewhere in the middle two thirds is a good one. In the first or last
sixth the new pusher fumbles the bar and you lose the push for half a second. Leave the zone without pressing and
the old pusher carries on, tired at 70 %, to the end of the next hill, while the new one drops away. Your hand-offs
show under the splits. Add `?race-auto` to the URL to push the way the bots do: the default push and automatic
hand-offs.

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
| T | weather and time panel |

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
