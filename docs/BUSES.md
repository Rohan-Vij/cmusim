# Buses

17 real Pittsburgh Regional Transit routes run through the map: 61A-D, 71A-D, 28X, 54, 58, 67, 69, 75, 81, 93, P3, all with the
standard 12 m bus in a plain livery. `data/bus_routes.json` holds the study: streets, stops, headways, hours, sources, and what is
assumed. It names streets, map edges and stop numbers, never lanes, so `npc_nav.json` can be rebuilt without touching it.

## How it runs
- `Timetable`: the departures of a New York service day are a pure function of the date, so all players see about the same buses.
  A trip's time is when it enters the map. `BusClock` follows the scene's clock and runs on by itself when that stands still.
- `BusPlan`: finds each route on the lanes: which turn, which lane for the next stop, when to change. Bus lanes are preferred.
- `BusService`: lets a bus in at the map's edge when it is due; one that finds no room for four minutes is dropped. On load and
  after a race the buses under way are placed about where they would be, out of sight. The simulation drives them like all traffic.
- A long bus swings out at tight corners (`Track.swing`), and cars beside it wait. `node scripts/bus-corners.mjs` finds the line
  that keeps the wheels off the kerbs of `streets.json`; run it after a change to the network, the kerbs or the routes.
- With the routes loaded there are no random buses. Without `bus_routes.json` they come back.

## Assumed
One weekday headway per route is published; the busier peaks and quieter evenings are ours (`shape`). So are the return ways of the
28X and the 58, the streets of the 69 (an older listing) and the Sunday headways (from the number of trips).

## At a stop
- The bus pulls over to the kerb: `bays` in `public/data/bus_routes.json` holds the metres to the right per route and stop, written
  by `bus-corners.mjs`, which keeps the wheels off the kerb and the body off poles and parked cars. The tail follows (`Buses.bay`).
- Bus bays: 4407 (Morewood westbound) and 7117 (in front of the Cohon Center); no other route stop has one (satellite and Street
  View, December 2026). Their outline is `streets.bays` in `data/landscape/forbes_corridor.json`: part of the carriageway, so kerb,
  step and walk follow. A stop with 2.9 m or more to the kerb (these two and 2638, a wide kerb lane) is listed as
  `[metres over, over how many m in, out, metres over and m in for a second bus behind the first]`. A bus that is clear of the lane
  leaves its queue (`Car.bayed`, `Track.bayed`), the traffic drives past, and `Traffic.merge` lets it out through a gap; after 3 s
  somebody gives way. A bus coming out indicates left until it is in the lane.
- `at` in `data/bus_routes.json` corrects where a stop is, 2 m behind the front bumper's place.
- People wait in a loose line from where the front door stops. `route_stops()` in `pipeline/npc_spots.py` puts that line at every
  route stop with room for it; 1165 and 7653, at the map's edge, have none.
  Stops without a route draw hardly anybody; at the others most people wait in the rush hours. Whoever finds a player in the doorway
  goes round them, and turns back when the doors shut.
- They get on at the front door one after the other; those getting off use the rear door (`DOORS` in `places.ts`). Near the camera
  the doors stay open until 4 s after the last passenger, 40 s at most; elsewhere they go by the clock.
- The bus leans 0.03 rad to the kerb while its doors are open.

## Not served
- 2571: at the edge of the map.
- Left out: 83, 82, 64, and the CMU and Pitt shuttles.

After a changed kerb or bay: `build_ground`, `build_landscape`, `build_bridges`, `patch_terrain.py <window>` (only there; the rest of the
terrain keeps its bytes), `build_npc_nav`. After a new network: the clearance table first (`npc-fit.mjs --write`), then `bus-corners.mjs`, then the tests. They print the stops
driven past, by route.

## Tests
- `node --test src/npc/cars/tests/buses.test.mjs`: routes and a rush hour (a minute; `QUICK=1`: a quarter of it).
- `bays.test.mjs`: the bus bays in rush hour. `node src/npc/cars/tests/bays.mjs [--drive]` prints every stop's share in the lane.
- `stops.test.mjs`: the way in to the kerb, and people at a busy stop. `signs.test.mjs`: the signs stand outside both bus models.
- `node src/npc/cars/tests/stops.mjs [stops] [minutes] [none|front|door] [--list]` measures stops: gap and angle to the kerb,
  braking, doors, people. `front` and `door` put the player in the bus's way or in its doorway.
