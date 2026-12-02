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
| S or Space | brake |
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

On the grid you sit in a buggy, held until GO. The buggy keys above drive it; the pushers push on the hills.
E doesn't get out during a race: R and Leave does (that is a DNF once the race is running).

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
